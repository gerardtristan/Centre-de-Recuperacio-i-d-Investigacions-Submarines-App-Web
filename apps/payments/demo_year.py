"""Els pagaments del conjunt «any» (docs/guies/dades-demo-any.md), pel camí de l'app: un càrrec
amb qualsevol mètode (`pay`), i els mandats i les remeses de les quotes domiciliades (5 i 5.2)."""

import datetime
import re

from apps.accounts.models import Account
from apps.core import audit, charges, consents, demo_year, guest_links
from apps.core.models import Charge, GuestLink, Payment
from apps.members import services as members
from apps.members.demo_year import code_of
from apps.treasury import demo_data as treasury_demo
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount

from . import (
    bank_returns,
    demo_year_cases,
    mandates,
    preferences,
    remittances,
    returns,
    sepa_xml,
    tasks,
)
from .demo_data import _club, _notify, _sign, _start
from .models import DirectDebitItem, FeeMethod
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


# --- Mandats i remeses (5 i 5.2) ------------------------------------------------------------

DAY = datetime.timedelta(days=1)
SIGNED_ON = datetime.date(2024, 9, 5)
NOTICE = 14 * DAY  # el mínim que admet l'app per a l'avís previ (VC-16)
WITH_OLD_MANDATE = "134"


def plan(year):
    """Una remesa cobra tots els rebuts el mateix dia: n'hi ha una per cada dia de cobrament de la
    taula, i no una per mes, perquè les renovacions següents surtin el dia que diu (5.1)."""
    for task in (tasks.safety_net, tasks.expire_mandates, tasks.transfer_reminders_task):
        year.every_week(task)
    demo_year_cases.plan(year)
    # Els rebuts retornats de cada dia, amb el codi; el primer cobrament de cadascú.
    returned, signers, in_file = {}, {}, set()
    readmitted = {code_of(row["Soci"]): row["Readmissió"] for row in demo_year.table("6.4")}
    for row in demo_year.table("5"):
        code, note = row["Núm."], row["Nota"]
        if note.startswith("Anterior"):
            continue
        if row["Mètode"] != "Domiciliació":
            if note.startswith("Mateixa quota"):  # la retornada, que paga amb l'enllaç de l'avís
                year.at(year.day(row["Data"]) - 3 * DAY, "10:00", resolve_return, year, code,
                        returns.ALTERNATIVE)  # fmt: skip
            continue
        day = year.day(row["Data"])
        signers[code] = min(day, signers.get(code, day))
        codes = returned.setdefault(day, {})
        if row["Estat"] == "Retornada":
            codes[code] = re.search(r"Codi (\w{4})", note)[1]
            if "fitxer del banc" in note:
                in_file.add(code)
        if again := re.search(r"reintent també retornat el (\S+);", note):
            retry = year.day(again[1])
            returned[retry] = {code: codes[code]}
            year.at(retry - NOTICE, "08:30", resolve_return, year, code, returns.RETRY)
    for code, first in signers.items():
        # Una baixa revoca el mandat: qui torna en signa un de nou.
        signed_on = readmitted.get(code) or min(SIGNED_ON, first - NOTICE - DAY)
        year.at(signed_on, "11:00", sign, year, code)
    year.at(SIGNED_ON - 3 * DAY, "11:00", sign, year, WITH_OLD_MANDATE)
    year.at(SIGNED_ON - DAY, "11:00", revoke, year, WITH_OLD_MANDATE)
    for day, codes in returned.items():
        year.at(day - NOTICE, "09:00", send_remittance, year, day)
        year.at(day, "10:00", collect_remittance, year, day)
        for code, reason in codes.items():
            register = import_return if code in in_file else register_return
            year.at(day, "17:00", register, year, day, code, reason)


def sign(year, code):
    member, account = year.get("member", code), year.get("account", code)
    _sign(member, account, int(code), consents.current_text("sepa_mandate"))
    preferences.set_preference(member, FeeMethod.DIRECT_DEBIT, by=account)


def revoke(year, code):
    mandates.revoke_mandate(year.get("member", code), by=year.get("account", code))


def send_remittance(year, day):
    treasurer = year.get("admin", "tresorer-demo")
    with _club():
        remittance = remittances.build_remittance(f"{day:%Y-%m}", day, treasurer)
        sepa_xml.remittance_file(remittance, treasurer)
    remittances.mark_remittance_sent(remittance, file_deleted=True, by=treasurer)
    year.put("remittance", day.isoformat(), remittance)


def collect_remittance(year, day):
    """L'abonament del banc, en un extracte d'una sola línia, liquida la remesa."""
    treasurer = year.get("admin", "tresorer-demo")
    remittance = year.get("remittance", day.isoformat())
    text = f"ABONAMENT REMESA SEPA {day:%d/%m/%Y}"
    batch = treasury_demo._import(
        treasury_demo._csv(day, [(0, text, remittance.total_cents)]), treasurer
    )
    remittances.settle_remittance(remittance, treasury_demo._line(batch, text), by=treasurer)


def _item(year, day, code):
    remittance = year.get("remittance", day.isoformat())
    return remittance.items.get(mandate__member__member_number=code)


def register_return(year, day, code, reason):
    returns.register_return(_item(year, day, code), reason, by=year.get("admin", "tresorer-demo"))


def import_return(year, day, code, reason):
    """El mateix, amb el fitxer de retornats del banc (pain.002)."""
    treasurer = year.get("admin", "tresorer-demo")
    data = (
        "<Document><CstmrPmtStsRpt><OrgnlPmtInfAndSts><TxInfAndSts>"
        f"<OrgnlEndToEndId>{_item(year, day, code).end_to_end_id}</OrgnlEndToEndId>"
        f"<TxSts>RJCT</TxSts><StsRsnInf><Rsn><Cd>{reason}</Cd></Rsn></StsRsnInf>"
        "</TxInfAndSts></OrgnlPmtInfAndSts></CstmrPmtStsRpt></Document>"
    )
    bank_returns.confirm(bank_returns.preview(data.encode(), by=treasurer)["token"], by=treasurer)


def resolve_return(year, code, decision):
    """Fins que el tresorer no la resol, la quota retornada no torna a cap remesa."""
    item = DirectDebitItem.objects.filter(mandate__member__member_number=code).latest("pk")
    returns.confirm(item, decision, by=year.get("admin", "tresorer-demo"))
