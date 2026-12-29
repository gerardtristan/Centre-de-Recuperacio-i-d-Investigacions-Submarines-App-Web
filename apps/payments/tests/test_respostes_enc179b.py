# ruff: noqa: F811
"""ENC-179 (b; decisió 137): el rebut des de l'administració (P-1294 B), el concepte del carnet
físic sense P4 (P-1295 B), i MAN-75, MAN-76 i MAN-80. Només dades inventades."""

import re
from datetime import timedelta
from html import unescape

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.core import charges, guest_links
from apps.core.models import (
    AuditEntry,
    Charge,
    GuestLink,
    OutgoingEmail,
    Payment,
    RolePermission,
)
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.invoicing.models import Invoice
from apps.members import fees
from apps.members import settings as values
from apps.members.models import FeeReminder
from apps.members.tests.test_roster import make_member
from apps.payments import attempts, resend
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.models import Receipt, ReceiptCancellation
from apps.payments.tests.test_payments_list import MANAGEMENT_ROLES, SYSTEM, WITH_B6, R, in_progress
from apps.payments.tests.test_processing import (  # noqa: F401 (fixtures)
    account,
    attempt,
    clean_orders,
    fee,
    member,
    notify,
    run_queue,
    transit,
)
from apps.payments.tests.test_receipts import receipt_page
from apps.payments.tests.test_under_review_enc102 import review
from apps.treasury import reconciliation, services
from apps.treasury.models import StatementLineState, TreasuryAccount
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
S, C = Attempt.Status, Charge.Status
MEMBER = 9730154  # cap altra xifra de les pantalles no hi pot coincidir
NUMBER = f"{MEMBER}-2"
EMAIL = "carnet.prova@example.org"
REASON = "Efectiu a la seu (inventat)"
LIST = reverse("administration:payments_list")
IN_BANK = "El banc ja porta una transferència d'aquest càrrec"


@pytest.fixture
def treasurer(make_admin):
    return make_admin(R.TREASURER)


@pytest.fixture
def without_p4(make_admin):
    """L'administrador, que té B5, B6, B7, M14 i T4, sense P4."""
    RolePermission.objects.filter(
        role__code=R.ADMINISTRATOR, permission_code="members.list"
    ).delete()
    return make_admin(R.ADMINISTRATOR)


def shown(by, url, **search):
    client = client_for(by)
    response = client.post(url, search) if search else client.get(url)
    assert response.status_code == 200
    return unescape(main_of(response.content.decode()))


# --- P-1294 (B): «Veure el rebut» -----------------------------------------------------------------


def receipt_url(attempt):
    return reverse("administration:payments_receipt", args=[attempt.pk])


@pytest.fixture
def paid(attempt, transit):
    notify(attempt)
    run_queue()
    attempt.refresh_from_db()
    return attempt


def paper(html):
    return re.search(r'<section class="targeta rebut-paper".*?</section>', html, re.DOTALL)[0]


@pytest.mark.parametrize("cancelled", [False, True])
def test_the_administration_sees_the_document_of_the_payer(paid, account, treasurer, cancelled):
    if cancelled:
        ReceiptCancellation.objects.create(receipt=paid.receipt, note="Duplicat (inventat)")
    ours = client_for(treasurer).get(receipt_url(paid)).content.decode()
    assert paper(ours) == paper(receipt_page(account, paid).content.decode())
    assert paid.receipt.number in ours and ("es-anullat" in ours) == cancelled
    assert f'href="{reverse("administration:payments_detail", args=[paid.pk])}"' in ours


def test_without_p4_the_note_of_a_cancellation_is_not_shown(make_admin, paid, treasurer):
    ReceiptCancellation.objects.create(receipt=paid.receipt, note="Ho demana en Pol (inventat)")
    without = make_admin(R.ADMINISTRATOR, without=["members.list"])
    ours = client_for(without).get(receipt_url(paid)).content.decode()
    assert "Rebut anul·lat el" in ours and "Pol" not in paper(ours)
    assert "Pol" in paper(client_for(treasurer).get(receipt_url(paid)).content.decode())


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_only_with_b6(make_admin, paid, role):
    status = client_for(make_admin(role)).get(receipt_url(paid)).status_code
    assert status == (200 if role in WITH_B6 else 404)


def test_only_to_look_at(paid, account, treasurer):
    client, before = client_for(treasurer), AuditEntry.objects.count()
    assert client.get(receipt_url(paid)).status_code == 200
    assert AuditEntry.objects.count() == before  # com la fitxa: una lectura no hi queda
    assert client.post(receipt_url(paid)).status_code == 405
    personal = client_for(account, area=AREA_PERSONAL).get(receipt_url(paid))
    assert personal.status_code == 302


def test_the_button_only_with_a_receipt(paid, fee, treasurer, make_person):
    other = in_progress(charges.create_charge(
        make_person("Núria", "Coll"), kind="card", amount_cents=1500, concept="Un altre (prova)",
        origin="proves", department=fee.charge.department, by=SYSTEM,
    ))  # fmt: skip
    for each, there in ((paid, True), (other, False)):
        page = shown(treasurer, reverse("administration:payments_detail", args=[each.pk]))
        assert (f'href="{receipt_url(each)}">Veure el rebut</a>' in page) == there
    assert client_for(treasurer).get(receipt_url(other)).status_code == 404


# --- P-1295 (B): el concepte del carnet físic sense P4 --------------------------------------------


@pytest.fixture
def card(fee):
    """El càrrec d'un carnet físic d'un soci, com el fa `physical_cards.order`."""
    return charges.create_charge(
        make_member(MEMBER, "Núria", "Coll", contact_email=EMAIL).person,
        kind="card", amount_cents=1500,
        concept=f"Carnet físic {NUMBER}", origin="members.card",
        department=fee.charge.department, by=SYSTEM,
    )  # fmt: skip


def by_hand(payable, by):
    cash = TreasuryAccount.objects.get(name="Caixa")
    return services.record_manual_payment(payable, account=cash, reason=REASON, by=by)


def of_a_paid_card(card, by):
    by_hand(card, by)
    done, payment = Attempt.objects.get(charge=card), Payment.objects.get()
    return [
        LIST,
        reverse("administration:payments_detail", args=[done.pk]),
        receipt_url(done),
        reverse("administration:payments_refund", args=[payment.pk]),
        reverse("administration:payments_manual_revert", args=[payment.pk]),
    ]


def of_a_card_to_review(card, by):
    attempt = review(card)
    return [
        LIST,
        reverse("administration:payments_detail", args=[attempt.pk]),
        reverse("administration:payments_review_close", args=[attempt.pk]),
        reverse("administration:guest_links"),
    ]


def of_a_pending_card(card, by):
    guest_links.create(card.person, card, by=SYSTEM)
    (line,) = lines(by, (card.amount_cents, f"TRANSF {ref(card)}"))
    (other,) = lines(by, (card.amount_cents + 100, "TRANSF SENSE REFERENCIA"))
    match = reverse("administration:treasury_match_line", args=[other.pk])
    return [
        reverse("administration:payments_resend"),
        reverse("administration:treasury_reconciliation"),
        f"{match}?cerca={ref(card)}",
    ]


@pytest.mark.parametrize("case", [of_a_paid_card, of_a_card_to_review, of_a_pending_card])
def test_without_p4_the_number_is_nowhere(card, treasurer, without_p4, case, monkeypatch):
    monkeypatch.setattr("apps.payments.manual_corrections.enabled", lambda: True)
    for url in case(card, treasurer):
        page = shown(without_p4, url)
        assert "Carnet físic" in page and str(MEMBER) not in page, url
        if url != reverse("administration:guest_links"):  # M5, que el tresorer no té
            assert f"Carnet físic {NUMBER}" in shown(treasurer, url), url
    assert Charge.objects.get(pk=card.pk).concept == f"Carnet físic {NUMBER}"


def test_the_manual_payment_only_says_who_pays(card, without_p4):
    """La pantalla ja diu el nom i el número de qui paga (P-12); el concepte no el repeteix."""
    page = shown(without_p4, reverse("administration:treasury_manual_payment", args=[card.pk]))
    assert "<dd>Carnet físic</dd>" in page and NUMBER not in page


def test_nor_in_the_refunds(card, treasurer, without_p4, monkeypatch):
    """Un càrrec que ja no s'ha de pagar surt a «Devolucions» i a la seva decisió."""
    monkeypatch.setattr("apps.payments.refunds.charges_to_void", Charge.objects.filter)
    decision = reverse("administration:payments_refund_decision", args=["carrec", card.pk])
    refunds = reverse("administration:payments_refunds")
    for url in (refunds, decision):
        assert str(MEMBER) not in shown(without_p4, url) and NUMBER in shown(treasurer, url)
    for text, there in ((NUMBER, False), ("Carnet físic", True)):
        assert (decision in shown(without_p4, refunds, q=text)) == there
        assert decision in shown(treasurer, refunds, q=text)


def test_nor_in_the_invoices(card, treasurer, without_p4, monkeypatch):
    """Una factura que no s'emetrà i una devolució sense factura, amb la facturació encesa."""
    monkeypatch.setattr("apps.invoicing.services.enabled_kinds", lambda on=None: {"altres"})
    by_hand(card, treasurer)
    services.record_refund(Payment.objects.get(), 500, reason="Prova", by=SYSTEM)
    monkeypatch.setattr("apps.invoicing.services.enabled_kinds", lambda on=None: {"card"})
    Invoice.objects.create(
        series="F", status="abandoned", charge=card, base_cents=1500, tax_cents=0, total_cents=1500
    )
    for name in ("invoice_failed", "invoice_rectifications"):
        url = reverse(f"administration:{name}")
        page = shown(without_p4, url)
        assert "Carnet físic" in page and str(MEMBER) not in page, url
        assert f"Carnet físic {NUMBER}" in shown(treasurer, url), url


def test_the_search_does_not_let_deduce_it(card, treasurer, without_p4):
    detail = reverse("administration:payments_detail", args=[in_progress(card).pk])
    for text, there in ((NUMBER, False), (str(MEMBER), False), ("Carnet físic", True)):
        assert (detail in shown(without_p4, LIST, q=text)) == there, text
        assert detail in shown(treasurer, LIST, q=text), text


def test_nor_the_search_of_the_statement(card, treasurer, without_p4):
    lines(treasurer, (card.amount_cents, f"TRANSF {ref(card)}"))
    url = reverse("administration:treasury_reconciliation")
    reconciliation.refresh()
    assert ref(card) not in shown(without_p4, url, q=NUMBER)
    assert ref(card) in shown(without_p4, url, q="Carnet físic")
    assert ref(card) in shown(treasurer, url, q=NUMBER)


def test_nor_the_order_of_the_list(card, treasurer, without_p4, make_person):
    """Ordenar per concepte diria quin dels dos números és més petit."""
    lower = charges.create_charge(
        make_person("Pol", "Prova"), kind="card", amount_cents=1500, origin="members.card",
        concept="Carnet físic 1000-1", department=card.department, by=SYSTEM,
    )  # fmt: skip
    first, last = (
        reverse("administration:payments_detail", args=[in_progress(c).pk]) for c in (card, lower)
    )

    def order(by):
        page = shown(by, f"{LIST}?ordre=concepte")
        return page.index(first) < page.index(last)

    assert not order(treasurer) and order(without_p4)


# --- MAN-75: el recordatori d'una quota amb un pagament «a revisar» -------------------------------


def test_no_reminder_until_the_review_is_over(monkeypatch):
    monkeypatch.setattr(values, "fee_reminder_offsets", lambda: [0])
    today = fees.local_today()
    who = make_member(1954, contact_email=EMAIL)
    due = fees.issue_annual_fee(who, period=today.year, due_on=today, by=SYSTEM)
    attempt = review(due.charge)
    OutgoingEmail.objects.all().delete()

    assert fees.send_due_reminders(today) == 0
    assert not FeeReminder.objects.exists() and not OutgoingEmail.objects.exists()

    attempts.transition(attempt, S.FAILED, by=SYSTEM, reason="No s'ha cobrat (inventat)")
    assert fees.send_due_reminders(today + timedelta(days=1)) == 1
    assert OutgoingEmail.objects.get().template == fees.REMINDER_TEMPLATE


# --- MAN-76: un pagament a mà mira sempre l'extracte ----------------------------------------------


@pytest.mark.parametrize("announced", ["never", "expired"])
def test_not_by_hand_if_the_statement_already_proposes_it(card, treasurer, announced):
    if announced == "expired":
        attempts.transition(in_progress(card, "transfer"), S.EXPIRED, by=SYSTEM)
    (line,) = lines(treasurer, (card.amount_cents, f"TRANSF {ref(card)}"))
    assert not StatementLineState.objects.exists()  # el servei posa l'extracte al dia
    with pytest.raises(ValidationError, match=IN_BANK):
        by_hand(card, treasurer)
    assert not Payment.objects.exists() and not Receipt.objects.exists()

    reconciliation.exclude(line, reason="Es torna a qui la va fer (inventat)", by=treasurer)
    by_hand(card, treasurer)
    assert Charge.objects.get(pk=card.pk).status == C.PAID


def test_nor_if_a_line_with_its_reference_has_another_amount(card, treasurer):
    attempts.transition(in_progress(card, "transfer"), S.EXPIRED, by=SYSTEM)
    (line,) = lines(treasurer, (card.amount_cents + 50, f"TRANSF {ref(card)}"))
    refused_until_excluded(card, line, StatementLineState.ReviewReason.AMOUNT_MISMATCH, treasurer)


def test_nor_with_the_line_of_an_undone_reconciliation(card, treasurer):
    """Casada a mà, sense la referència: només la conciliació desfeta diu que és d'aquest càrrec."""
    (line,) = lines(treasurer, (card.amount_cents, "TRANSF SENSE REFERENCIA"))
    done = reconciliation.match(line, [card.pk], reason="És seva (inventat)", by=treasurer)
    reconciliation.undo(done, reason="Per error (inventat)", by=treasurer)
    refused_until_excluded(card, line, StatementLineState.ReviewReason.UNDONE, treasurer)


def refused_until_excluded(card, line, reason, treasurer):
    """El refús diu la sortida, i la sortida funciona des de la pantalla que diu."""
    before = Payment.objects.count()
    with pytest.raises(ValidationError, match=IN_BANK) as refusal:
        by_hand(card, treasurer)
    assert "exclou-la amb «Exclou la línia»" in refusal.value.messages[0]
    assert StatementLineState.objects.get(statement_line=line).review_reason == reason
    assert Payment.objects.count() == before

    exclude = reverse("administration:treasury_exclude_line", args=[line.pk])
    page = shown(treasurer, reverse("administration:treasury_reconciliation"))
    assert exclude in page and "Exclou la línia" in page
    client_for(treasurer).post(exclude, {"motiu": "Es torna (inventat)", "des_de": "conciliacio"})
    by_hand(Charge.objects.get(pk=card.pk), treasurer)
    assert Charge.objects.get(pk=card.pk).status == C.PAID


def test_cash_with_nothing_in_the_statement_goes_through(card, treasurer):
    by_hand(card, treasurer)
    assert Charge.objects.get(pk=card.pk).status == C.PAID


def test_a_line_of_the_same_amount_does_not_stop_who_announced_nothing(card, treasurer):
    lines(treasurer, (card.amount_cents, "TRANSF D'UNA ALTRA COSA"))
    by_hand(card, treasurer)
    assert Charge.objects.get(pk=card.pk).status == C.PAID


# --- MAN-80: l'enllaç de convidat amb un pagament «a revisar» -------------------------------------


@pytest.fixture
def link(card):
    return guest_links.create(card.person, card, by=SYSTEM)


def only(link):
    return GuestLink.objects.get(replaced_by__isnull=True) == link


def test_the_treasurer_cannot_resend_it(card, link, treasurer):
    attempt, url = review(card), reverse("administration:payments_resend")
    assert card not in resend.resendable() and not resend.can_resend(card)
    response = client_for(treasurer).post(url, {"carrec": card.pk}, follow=True)
    assert str(guest_links.HELD) in unescape(response.content.decode()) and only(link)

    attempts.transition(attempt, S.FAILED, by=SYSTEM, reason="No s'ha cobrat (inventat)")
    assert resend.resend(card, by=treasurer) and not only(link)


def test_nor_from_the_payments_of_people_without_account(card, link, make_admin):
    review(card)
    by, send = (
        make_admin(R.ADMINISTRATOR),
        reverse("administration:guest_link_send", args=[card.pk]),
    )
    page = shown(by, reverse("administration:guest_links"))
    assert send not in page and "Té un pagament a revisar" in page
    assert reverse("administration:guest_link_revoke", args=[card.pk]) in page
    response = client_for(by).post(send, follow=True)
    assert str(guest_links.HELD) in unescape(response.content.decode()) and only(link)


def test_nor_asking_for_a_new_one_which_says_the_same(card, link, client):
    review(card)
    url, sent = reverse("core:guest_link_request"), OutgoingEmail.objects.count()
    pages = [client.post(url, {"email": e}) for e in (EMAIL, "ningu.prova@example.org")]
    assert "enllaç" in main_of(pages[0].content.decode())
    assert main_of(pages[0].content.decode()) == main_of(pages[1].content.decode())
    assert only(link) and OutgoingEmail.objects.count() == sent


def test_a_module_still_can(card, link):
    """El taulell que en canvia el representant (AC5) no perd el que desa."""
    review(card)
    assert guest_links.create(card.person, card, by=SYSTEM) != link
