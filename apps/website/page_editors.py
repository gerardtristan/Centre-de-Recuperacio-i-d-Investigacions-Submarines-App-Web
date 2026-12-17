"""Les pàgines de cada compte amb l'abast «per pàgina» (T-M07-26b-2; addenda 106; 059): només
l'administrador les assigna i les retira (`core.accounts.manage`, protegit i seu), amb nota, i
cada canvi queda al registre d'activitat (amb el número del compte, cap nom). La pantalla, a més,
demana la revisió del resum i un codi TOTP nou (RN-RP-06)."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core import audit
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.permissions import has_perm, scope_for

from . import pages
from .models import Page, PageEditor

MANAGE = "core.accounts.manage"
ASSIGNED = "website.page_editor_assigned"
REMOVED = "website.page_editor_removed"
CODES = (pages.PERMISSION, pages.PUBLISH_PERMISSION)


def candidates() -> list[Account]:
    """Els comptes d'administrador que tenen WP1a o WP1b «per pàgina» (pocs: un per persona)."""
    admins = Account.objects.filter(kind=Account.Kind.ADMIN).exclude(status=Account.Status.DISABLED)
    return [a for a in admins.order_by("login") if SCOPE_OWN_PAGES in
            {scope_for(a, code) for code in CODES}]  # fmt: skip


def editors(page: Page):
    ids = PageEditor.objects.filter(page=page).values("account")
    return Account.objects.filter(pk__in=ids).order_by("login")


def _check(by, note: str) -> str:
    if not has_perm(by, MANAGE):
        raise Http404
    note = (note or "").strip()
    if not note:
        raise ValidationError(_("Escriu la nota del canvi."))
    return note


@transaction.atomic
def assign(page: Page, account: Account, *, by, note: str) -> PageEditor:
    note = _check(by, note)
    if account not in candidates():
        raise ValidationError(_("Aquest compte no pot editar ni publicar pàgines «per pàgina»."))
    editor, created = PageEditor.objects.get_or_create(page=page, account=account)
    if not created:
        raise ValidationError(_("No s'ha desat res: ja la tenia assignada."))
    audit.record(ASSIGNED, actor=by, target=page, field="editor", new=account.pk, reason=note)
    return editor


@transaction.atomic
def remove(page: Page, account: Account, *, by, note: str) -> None:
    note = _check(by, note)
    deleted, _rows = PageEditor.objects.filter(page=page, account=account).delete()
    if not deleted:
        raise ValidationError(_("No s'ha desat res: ja no la tenia assignada."))
    audit.record(REMOVED, actor=by, target=page, field="editor", old=account.pk, reason=note)
