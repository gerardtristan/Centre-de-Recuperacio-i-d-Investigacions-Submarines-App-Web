"""Preu base per sortida del centre de busseig (R18-06; P-1100; RN-M02-61, 39, 40 i 42; RN-AJ-03 i
RN-AJ-04). Tercer nivell del preu estàndard d'una sortida: el 02 el copia a l'activitat només si ni
l'activitat ni el lloc no en tenen (`catalogue.standard_price_on`, que crida `base_price_for_place`
per `extensions.register_base_price_provider`).

- **Permisos:** com els preus estàndard dels llocs: veure demana AC21 i canviar, AC22. Sense, «no
  trobat», també fora d'una vista.
- Un canvi és una fila nova de `CentrePrice` amb `valid_from` no anterior a avui i nota; el vigent
  és el de la `valid_from` més gran que no passa la data. Va al registre (valor anterior i nou) i
  fa un sol avís al tresorer i la junta. Les files velles i les activitats ja creades no es toquen.
- El centre de l'activitat és el centre habitual del seu lloc (RN-M03-24); si es desactiva, el seu
  preu base ja no es proposa (RN-M03-26 a), com la tarifa.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings
from apps.core.charges import euros
from apps.core.permissions import has_perm

from .centres import _cents, _check_version
from .models import CentrePrice, DiveCentre
from .places import usual_centre

VIEW = "activities.places.view"  # AC21
EDIT = "activities.places.manage"  # AC22
CHANGED = "equipment.centre_price_changed"
EDIT_DENIED = "equipment.centre_price_edit_denied"


def can_view(by) -> bool:
    return has_perm(by, VIEW)


def can_edit(by) -> bool:
    return has_perm(by, EDIT, write=True)


def price_on(centre, on) -> CentrePrice | None:
    """El preu base vigent del centre en una data, o `None` si no en té."""
    return (
        CentrePrice.objects.filter(centre=centre, valid_from__lte=on)
        .order_by("-valid_from", "-pk")
        .first()
    )


def base_price_for_place(place, on) -> CentrePrice | None:
    """El que el 02 demana (RN-M02-61, nivell 3): el preu base del centre habitual del lloc."""
    centre = usual_centre(place)
    return price_on(centre, on) if centre is not None and centre.active else None


def _show(price) -> str:
    if price is None:
        return "—"
    return f"{euros(price['price_member_cents'])} / {euros(price['price_non_member_cents'])}"


def rows(*, viewer, today=None) -> list[dict]:
    """Per centre actiu: el preu vigent avui, el canvi previst més proper i l'historial."""
    if not can_view(viewer):
        raise Http404
    today = today or timezone.localdate()
    result = []
    for centre in DiveCentre.objects.filter(active=True):
        history = list(
            centre.base_prices.select_related("changed_by").order_by("-valid_from", "-pk")
        )
        result.append(
            {
                "centre": centre,
                "current": next((p for p in history if p.valid_from <= today), None),
                "upcoming": next((p for p in reversed(history) if p.valid_from > today), None),
                "history": history,
            }
        )
    return result


@transaction.atomic
def set_price(
    centre, *, price_member_cents, price_non_member_cents, valid_from, note, by, today=None,
    request=None,
) -> CentrePrice:  # fmt: skip
    """Una fila nova de preu base, vigent des de `valid_from` (avui o més endavant), amb nota."""
    if not can_edit(by):
        raise Http404
    note = _check_version(valid_from, note, today or timezone.localdate())
    new = {
        "price_member_cents": _cents(price_member_cents),
        "price_non_member_cents": _cents(price_non_member_cents),
    }
    centre = DiveCentre.objects.select_for_update().get(pk=centre.pk)
    if not centre.active:
        raise ValidationError(_("El centre està desactivat."))
    current = price_on(centre, valid_from)
    old = {name: getattr(current, name) for name in new} if current else None
    if new == old:
        raise ValidationError(_("El preu és el mateix que ja hi haurà en aquella data."))
    version = CentrePrice.objects.create(
        centre=centre, valid_from=valid_from, changed_by=by, note=note, **new
    )
    audit.record_changes(
        CHANGED,
        actor=by,
        target=centre,
        changes={name: ((old or {}).get(name), new[name]) for name in new},
        reason=note,
        request=request,
    )
    business_settings.notify_money_change(
        what=_("Preu base per sortida del centre «%(centre)s» (soci / no soci)")
        % {"centre": centre.name},
        previous=_show(old),
        new=_show(new),
        changed_by=by,
        note=note,
        effective_from=valid_from,
    )
    return version
