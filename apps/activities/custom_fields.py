"""Dades pròpies (ENC-164, decisió 134; RN-M02-71): els camps que el club afegeix, sense programar
res, als resultats de medi ambient o a la fitxa de les activitats.

- **Definir-les** (`create`, `update` i `catalogue.set_active`): AC6. Cada canvi queda al registre
  amb el valor anterior. No s'esborren: es desactiven.
- **Amb algun valor desat**, no canvien de tipus de dada, d'unitat ni de lloc (P-1343): una suma no
  barreja mai unitats i ningú no passa a veure el que no podia. Tampoc no perden cap opció triada.
- Són internes: no surten a la web, ni als correus, ni al dashboard.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from apps.core import audit

from . import catalogue, permissions
from .models import CustomField, OutingType

K = CustomField.Kind
RESULTS, ACTIVITY = CustomField.Place.RESULTS, CustomField.Place.ACTIVITY
LISTS = (K.CHOICE, K.CHOICES)
FIELDS = ("name", "help_text", "kind", "unit", "options", "shown_in", "required", "order")
FIXED = ("kind", "unit", "shown_in")  # amb valors, no canvien


def _clean(data: dict) -> dict:
    data["name"] = catalogue._name(data["name"])
    for name in ("help_text", "unit", "options"):
        data[name] = (data.get(name) or "").strip()
    lines = (" ".join(line.split()) for line in data["options"].splitlines())
    data["options"] = "\n".join(dict.fromkeys(line for line in lines if line))
    if data["kind"] not in K.values or data["shown_in"] not in CustomField.Place.values:
        raise ValidationError(_("Tria el tipus de dada i on surt."))
    if data["unit"] and data["kind"] != K.NUMBER:
        raise ValidationError(_("Només un nombre porta unitat."))
    if bool(data["options"]) != (data["kind"] in LISTS):
        raise ValidationError(_("Escriu les opcions, una per línia, només si és una llista."))
    if data.get("required") and data["shown_in"] != RESULTS:  # P-1344
        raise ValidationError(_("Només pot ser obligatori un camp dels resultats."))
    return data


def create(*, by, outing_types=(), subtypes=(), request=None, **data) -> CustomField:
    permissions.require(by, permissions.CATALOGUE)
    with transaction.atomic():
        field = catalogue._create_named(CustomField, by=by, request=request, **_clean(data))
        field.outing_types.set(outing_types)
        field.subtypes.set(subtypes)
    return field


@transaction.atomic
def update(field, *, by, outing_types, subtypes, request=None, **data) -> list[str]:
    """Torna el que ha canviat. Canviar el nom no toca cap valor."""
    permissions.require(by, permissions.CATALOGUE)
    # Primer els tipus i després el camp, com qui desa una activitat: així no es bloquegen.
    list(
        OutingType.objects.select_for_update()
        .filter(pk__in=[t.pk for t in outing_types])
        .order_by("pk")
    )
    locked = CustomField.objects.select_for_update().get(pk=field.pk)
    data = _clean(data)
    if CustomField.objects.filter(name=data["name"]).exclude(pk=locked.pk).exists():
        raise ValidationError(_("Ja n'hi ha un amb aquest nom."))
    if locked.values.exists() and any(data[n] != getattr(locked, n) for n in FIXED):
        raise ValidationError(
            _(
                "Aquest camp ja té valors: no se'n pot canviar el tipus de dada, la unitat ni on "
                "surt. Desactiva'l i crea'n un de nou."
            )
        )
    if locked.kind in LISTS:
        gone = set(locked.options.splitlines()) - set(data["options"].splitlines())
        chosen = locked.values.values_list("text", flat=True) if gone else ()
        if used := sorted(gone & {line for text in chosen for line in text.splitlines()}):
            raise ValidationError(
                _("Hi ha activitats amb aquesta opció, que no es pot treure: %(names)s.")
                % {"names": ", ".join(used)}
            )
    changes = {n: (getattr(locked, n), data[n]) for n in FIELDS if getattr(locked, n) != data[n]}
    for name in changes:
        setattr(locked, name, data[name])
    locked.save(update_fields=FIELDS)
    for name, chosen in (("outing_types", outing_types), ("subtypes", subtypes)):
        rows = getattr(locked, name)
        old, new = sorted(row.pk for row in rows.all()), sorted(row.pk for row in chosen)
        if old != new:
            rows.set(chosen)
            changes[name] = (old, new)
    audit.record_changes(
        catalogue.ENTRY_UPDATED, actor=by, target=locked, changes=changes, request=request
    )
    return sorted(changes)
