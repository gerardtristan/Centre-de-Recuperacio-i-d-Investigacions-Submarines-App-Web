"""Un pagament del conjunt «any» (docs/guies/dades-demo-any.md), pel camí de l'app. Les remeses de
domiciliacions no passen per aquí."""

from apps.accounts.models import Account
from apps.core import audit, charges, guest_links
from apps.core.models import Charge, GuestLink, Payment
from apps.members import services as members
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount

from .demo_data import _notify, _start
from .providers import base

CARD, BIZUM, TRANSFER, MANUAL = "card", "bizum", "transfer", "manual"
METHODS = {
    "targeta": CARD, "bizum": BIZUM, "transferència": TRANSFER, "manual": MANUAL,
    "t": CARD, "b": BIZUM, "f": TRANSFER, "m": MANUAL,
}  # fmt: skip


def pay(year, charge, method: str, *, reason="En efectiu a la seu") -> Payment:
    """Paga ara (el dia del fet) un càrrec pendent. `method`: «targeta», «Bizum», «transferència» o
    «manual», o la lletra de l'apartat 10 (T, B, F, M). Targeta i Bizum, amb el proveïdor fals i la
    seva notificació; sense compte personal, amb un enllaç de convidat. La transferència queda
    cobrada al banc, sense línia d'extracte: es casa amb `reconciliation.match_movements`."""
    code = METHODS[method.lower()]
    treasurer = year.get("admin", "tresorer-demo")
    if code == MANUAL:
        cash = TreasuryAccount.objects.get(kind=TreasuryAccount.Kind.CASH)
        treasury.record_manual_payment(charge, account=cash, reason=reason, by=treasurer)
    elif code == TRANSFER:
        payment = charges.record_payment(charge, method=code, origin="reconciliation", by=treasurer)
        treasury.record_income(payment, origin="reconciliation", by=treasurer)
        if hasattr(payment.charge, "annual_fee"):
            members.on_fee_paid(payment.charge.annual_fee.pk)
    else:
        attempt = _start(charge, code, _payer(charge))
        _notify(attempt.provider_order_id, base.PAID)
    paid = Charge.objects.get(pk=charge.pk)
    if paid.status != Charge.Status.PAID:
        raise ValueError(f"El càrrec no ha quedat pagat: {paid.concept} ({paid.status}).")
    return paid.payments.latest("pk")


def _payer(charge):
    """El compte personal de qui paga o, si no en té, l'enllaç de convidat del càrrec."""
    account = Account.objects.filter(
        person=charge.person, kind=Account.Kind.PERSONAL, status=Account.Status.ACTIVE
    ).first()
    if account:
        return account
    link = GuestLink.objects.filter(charge=charge, replaced_by=None).first()
    if link and link.is_live():
        return link
    return guest_links.create(charge.person, charge, by=audit.system("seed_demo_data"))
