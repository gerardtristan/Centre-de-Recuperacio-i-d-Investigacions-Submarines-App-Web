"""Les pestanyes de l'administració (ENC-155 i ENC-156, decisió 134; P-96).

Les obertes només són al navegador. Les fixades es desen amb el compte: el camí amb els filtres
coneguts (`internal_address`) i l'ordre. El títol, que pot portar un nom, el posa el servidor cada
cop amb el permís del moment, i no es desa enlloc. Una pantalla que ara no es pot obrir no surt i no
es diu; si és fixada i el compte recupera el permís, torna al mateix lloc."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.urls import resolve
from django.utils.translation import gettext as _

from . import internal_address
from .frames import can_be_framed
from .models import Account, PinnedTab

MAX_TABS = 30  # un límit tècnic de la petició: no és cap regla del club


def titles(urls, account, permissions) -> list[dict]:
    pages = internal_address.openable(urls, account, permissions, menu_label=True)
    return [
        {
            "url": url, "title": page.title, "icon": page.icon,
            "side": can_be_framed(resolve(page.url).view_name),  # ENC-175
        }
        for url, page in pages.items()
    ]  # fmt: skip


def pinned(account, permissions) -> list[dict]:
    return titles([tab.path for tab in account.pinned_tabs.all()], account, permissions)


def _lock(account) -> None:
    Account.objects.select_for_update().get(pk=account.pk)


@transaction.atomic
def pin(account, permissions, address) -> None:
    """Al final. Fixar-la dues vegades no en fa dues. El compte es bloqueja: dues peticions alhora
    no passen del màxim."""
    if not address or not titles([address], account, permissions):  # el mateix si no té permís
        raise ValidationError(_("Aquesta pantalla no es pot fixar."))
    _lock(account)
    own = PinnedTab.objects.filter(account=account)
    if own.filter(path=address).exists():
        return
    if own.count() >= MAX_TABS:
        raise ValidationError(
            _("Ja en tens %(max)s de fixades. Deixa'n anar una per fixar-ne una altra.")
            % {"max": MAX_TABS}
        )
    last = own.aggregate(last=Max("position"))["last"] or 0
    PinnedTab.objects.create(account=account, path=address, position=last + 1)


def unpin(account, address) -> None:
    PinnedTab.objects.filter(account=account, path=address).delete()


@transaction.atomic
def reorder(account, addresses) -> None:
    """Als llocs que ja ocupaven: una que ara no surt es queda on era. Una que no és del compte (o
    que ja no és fixada, en una altra finestra) no compta."""
    _lock(account)
    own = {tab.path: tab for tab in account.pinned_tabs.all()}
    chosen = [own[address] for address in dict.fromkeys(addresses) if address in own]
    places = sorted(tab.position for tab in chosen)
    for tab, place in zip(chosen, places, strict=True):
        tab.position = place
    PinnedTab.objects.bulk_update(chosen, ["position"])
