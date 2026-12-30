"""Les dreceres de la pàgina d'inici de l'administració (ENC-154, decisió 134).

Cada compte només veu i toca les seves. Es desen el nom que hi posa la persona, el camí amb els
filtres (`internal_address`), la icona i l'ordre. Una drecera a una pantalla que el compte ara no
pot obrir no surt i no es diu; si recupera el permís, torna a sortir al mateix lloc."""

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.http import Http404
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import business_settings
from apps.core.permissions import request_permissions

from . import internal_address
from .models import Account, Shortcut

MAX = "accounts.max_shortcuts"  # VC-92
# `folder` i `download` les dibuixa `core/_icona_viva.html`; la resta, del joc (`core/icones.py`).
ICONS = {
    "list": gettext_lazy("Llista"),
    "id-card": gettext_lazy("Persona"),
    "users": gettext_lazy("Grup de persones"),
    "calendar-days": gettext_lazy("Calendari"),
    "graduation-cap": gettext_lazy("Curs"),
    "qr-code": gettext_lazy("Codi QR"),
    "sliders-horizontal": gettext_lazy("Material"),
    "coins": gettext_lazy("Diners"),
    "credit-card": gettext_lazy("Targeta"),
    "receipt": gettext_lazy("Rebut"),
    "globe": gettext_lazy("Web"),
    "shield-check": gettext_lazy("Seguretat"),
    "settings": gettext_lazy("Ajustos"),
    "layout-dashboard": gettext_lazy("Dashboard"),
    "folder": gettext_lazy("Carpeta"),
    "download": gettext_lazy("Descàrrega"),
}
DEFAULT_ICON = "list"


class ShortcutForm(forms.Form):
    name = forms.CharField(
        max_length=Shortcut._meta.get_field("name").max_length,
        error_messages={
            "required": gettext_lazy("Posa un nom a la drecera. No hi posis dades de ningú."),
            "max_length": gettext_lazy(
                "El nom de la drecera pot tenir %(limit_value)d caràcters com a màxim."
            ),
        },
    )
    url = forms.CharField(
        max_length=internal_address.MAX_LENGTH,
        error_messages={
            "required": gettext_lazy("Enganxa l'adreça de la pantalla."),
            "max_length": gettext_lazy("Aquesta adreça és massa llarga."),
        },
    )
    icon = forms.CharField(required=False)

    def __init__(self, request):
        super().__init__(request.POST)
        self.request = request
        self.page_icon = ""

    def clean_url(self):
        address = internal_address.clean(self.request, self.cleaned_data["url"])
        pages = internal_address.openable(
            [address] if address else [], self.request.user, request_permissions(self.request)
        )
        if address not in pages:  # el mateix missatge si no existeix i si no té permís
            raise ValidationError(
                _(
                    "Aquesta adreça no pot ser una drecera. Hi van les pantalles del menú de "
                    "l'administració i les fitxes que pots obrir."
                )
            )
        self.page_icon = pages[address].icon
        return address

    def clean(self):
        data = super().clean()
        if data.get("icon") not in ICONS:  # «Fes-ne una drecera» no n'envia cap: la de la pantalla
            data["icon"] = self.page_icon if self.page_icon in ICONS else DEFAULT_ICON
        return data


def _lock(account) -> None:
    Account.objects.select_for_update().get(pk=account.pk)


@transaction.atomic
def add(account, *, name, url, icon) -> Shortcut:
    """Al final de la llista. El compte es bloqueja: dues peticions alhora no passen del màxim."""
    _lock(account)
    own = Shortcut.objects.filter(account=account)
    limit = business_settings.get(MAX)
    if own.count() >= limit:
        raise ValidationError(
            _("Ja en tens %(max)s, el màxim. Treu-ne una per afegir-ne una altra.") % {"max": limit}
        )
    last = own.aggregate(last=Max("position"))["last"] or 0
    return Shortcut.objects.create(
        account=account, name=name, path=url, icon=icon, position=last + 1
    )


def visible(account, permissions) -> list[Shortcut]:
    own = list(account.shortcuts.all())
    pages = internal_address.openable([s.path for s in own], account, permissions) if own else {}
    return [shortcut for shortcut in own if shortcut.path in pages]


@transaction.atomic
def reorder(account, pks) -> None:
    """Posa les dreceres en l'ordre de `pks`, als llocs que ja ocupaven: una que ara no surt es
    queda on era."""
    _lock(account)
    own = {shortcut.pk: shortcut for shortcut in account.shortcuts.all()}
    if not own.keys() >= set(pks):
        raise Http404
    chosen = [own[pk] for pk in dict.fromkeys(pks)]
    places = sorted(shortcut.position for shortcut in chosen)
    for shortcut, place in zip(chosen, places, strict=True):
        shortcut.position = place
    Shortcut.objects.bulk_update(chosen, ["position"])


def move(account, permissions, pk, step) -> None:
    """Un lloc amunt (-1) o avall (1), entre les que surten. Als extrems no fa res."""
    pks = [shortcut.pk for shortcut in visible(account, permissions)]
    if pk not in pks:
        raise Http404
    here = pks.index(pk)
    there = here + step
    if 0 <= there < len(pks):
        pks[here], pks[there] = pks[there], pks[here]
        reorder(account, pks)


def home_context(request) -> dict:
    """El que dibuixa `core/_dreceres.html`. `shortcut_count` compta també les que ara no surten,
    perquè també compten per al màxim."""
    return {
        "shortcuts": [
            {
                "id": s.pk,
                "name": s.name,
                "url": s.path,
                "icon": s.icon if s.icon in ICONS else DEFAULT_ICON,
            }
            for s in visible(request.user, request_permissions(request))
        ],
        "shortcut_count": request.user.shortcuts.count(),
        "shortcuts_max": business_settings.get(MAX),
        "shortcut_icons": list(ICONS.items()),
    }
