# ruff: noqa: F811
"""La fitxa d'un pagament (ENC-131, decisió 134). Criteris: (1) un pagament a la segona ensenya els
dos intents; (2) un pas sense hora desada no surt; (3) sense P4, cap nom enlloc; (4) mai cap número
de targeta, IBAN ni cos d'una notificació; (5) cap acció nova, i cada botó amb el seu permís. Només
dades inventades."""

import re
from html import unescape
from uuid import uuid4

import pytest
from django.db import connection
from django.urls import resolve, reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities.tests.test_charge_paid import enrolment
from apps.core import charges, guest_links
from apps.core.models import AuditEntry, Payment, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments import (
    attempts,
    checkout,
    manual_corrections,
    payment_detail_views,
    refunds,
    remittances,
    reviews,
)
from apps.payments.models import PaymentAttempt, ProviderEvent
from apps.payments.providers import base
from apps.payments.tests.test_guest_payment import guest_charge
from apps.payments.tests.test_payments_list import (  # noqa: F401 (fixtures)
    MANAGEMENT_ROLES,
    SYSTEM,
    WITH_B6,
    R,
    in_progress,
    person,
    to_review,
)
from apps.payments.tests.test_payments_list import URL as LIST
from apps.payments.tests.test_payments_list import fee as new_fee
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
from apps.payments.tests.test_remittance_settlement import (  # noqa: F401 (fixtures)
    bank_line,
    club,
    iban,
    sent,
    treasurer,
)
from apps.payments.tests.test_remittances import signer, text  # noqa: F401 (fixtures)
from apps.treasury import reconciliation, services, settlements
from apps.treasury.models import TreasuryAccount
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_settlements import confirm as confirm_settlement
from apps.treasury.tests.test_transfers_and_cash_counts import bank  # noqa: F401 (fixture)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
S = PaymentAttempt.Status
P4, REVIEW = "members.list", "payments.view"
NOTE = "Ho ha dit la Núria Coll per telèfon (prova)"


def url(attempt):
    return reverse("administration:payments_detail", args=[attempt.pk])


def open_it(by, attempt):
    response = client_for(by).get(url(attempt))
    assert response.status_code == 200
    return response


def page(by, attempt):
    return unescape(main_of(open_it(by, attempt).content.decode()))


def titles(by, attempt):
    steps = open_it(by, attempt).context["steps"]
    assert all(step["at"] for step in steps)
    return [step["title"] for step in steps]


def pay(attempt, event_id="e-1", status=base.PAID, **overrides):
    notify(attempt, status, event_id=event_id, **overrides)
    run_queue()
    attempt.refresh_from_db()
    return attempt


# Qui l'obre


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_b6_cell_of_each_role(make_admin, to_review, role):
    response = client_for(make_admin(role)).get(url(to_review))
    assert response.status_code == (200 if role in WITH_B6 else 404)


def test_only_get_with_an_admin_session(treasurer, personal_account, to_review):
    assert client_for(treasurer).post(url(to_review)).status_code == 405
    response = client_for(personal_account, area=AREA_PERSONAL).get(url(to_review))
    assert response.status_code == 302
    assert client_for(treasurer).get(url(PaymentAttempt(pk=10**9))).status_code == 404


def test_each_row_of_the_list_opens_it(treasurer, to_review):
    listed = main_of(client_for(treasurer).get(LIST).content.decode())
    assert listed.count(f'href="{url(to_review)}"') == 2  # «A revisar» i «Tots els intents»


# (1) Els altres intents, i el camí sencer d'una targeta


def test_ca1_paid_the_second_time_shows_both_tries(treasurer, attempt, fee, account):
    pay(attempt, status=base.DENIED)
    start = checkout.start_payment(fee.charge, "bizum", account)
    second = pay(PaymentAttempt.objects.get(pk=start.attempt_id), event_id="e-2")

    assert titles(treasurer, second) == [
        "Creat", "Enviat al proveïdor", "Notificació rebuda", "Pagat",
    ]  # fmt: skip
    assert titles(treasurer, attempt)[-1] == "Fallit"
    html = page(treasurer, second)
    assert second.receipt.number in html and second.provider_order_id in html
    assert "Per qui paga, des del seu compte" in html and "Signatura comprovada" in html
    assert f'href="{url(attempt)}"' in html and "✕</span> Fallit" in html
    assert f'href="{url(second)}"' in page(treasurer, attempt)


# (2) Cap pas inventat


def test_ca2_a_step_without_a_stored_time_is_not_shown(treasurer, person):
    attempt = in_progress(new_fee(person))
    assert titles(treasurer, attempt) == ["Creat", "En curs"]  # cap ordre al proveïdor
    with connection.cursor() as cursor:  # pagat sense que ningú n'hagi desat l'hora
        cursor.execute(
            "UPDATE payments_paymentattempt SET status = 'paid' WHERE id = %s", [attempt.pk]
        )
    assert titles(treasurer, attempt) == ["Creat", "En curs"]


def test_ca2_a_rejected_notification_is_not_a_step(treasurer, attempt):
    ProviderEvent.objects.create(
        provider_code="fake", payload_hash="7" * 64, order_id=attempt.provider_order_id,
        event_type=base.PAID, result=ProviderEvent.Result.REJECTED_SIGNATURE,
    )  # fmt: skip
    ProviderEvent.objects.create(  # d'una altra ordre
        provider_code="fake", payload_hash="8" * 64, order_id="ALTRA", event_type=base.PAID
    )
    assert "Notificació rebuda" not in titles(treasurer, attempt)


def test_a_payment_by_hand_is_created_already_paid(treasurer, fee):
    services.record_manual_payment(
        fee.charge, account=TreasuryAccount.objects.get(name="Caixa"), reason=NOTE, by=treasurer
    )
    attempt = PaymentAttempt.objects.get()
    assert titles(treasurer, attempt) == ["Creat", "Pagat"]
    html = page(treasurer, attempt)
    assert "Pagament registrat a mà" in html and str(treasurer.person) in html
    assert NOTE not in html  # el motiu és text lliure

    Setting.objects.filter(key=manual_corrections.SWITCH).update(initial_value=True)
    manual_corrections.revert(Payment.objects.get(), reason=NOTE, by=treasurer)
    assert titles(treasurer, attempt) == ["Creat", "Pagat", "Cancel·lat"]
    html = page(treasurer, attempt)
    assert "anul·lat el" in html and NOTE not in html


def test_a_reconciled_transfer_and_one_undone(treasurer, person):
    charge = new_fee(person)
    [line] = lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)} QUOTA"))
    reconciliation.refresh()
    first = reconciliation.confirm(line, by=treasurer)
    attempt = PaymentAttempt.objects.get()
    assert titles(treasurer, attempt) == ["Creat", "Pagat", "Conciliat"]
    assert ref(charge) in page(treasurer, attempt)

    reconciliation.undo(first, reason=NOTE, by=treasurer)
    reconciliation.match(line, [charge.pk], reason="Ara sí (prova)", by=treasurer)
    assert titles(treasurer, attempt) == [
        "Creat", "Pagat", "Conciliat", "Cancel·lat", "Conciliació desfeta",
    ]  # fmt: skip
    second = PaymentAttempt.objects.get(status=S.PAID)
    assert titles(treasurer, second) == ["Creat", "Pagat", "Conciliat"]
    assert "En conciliar la transferència" in page(treasurer, second)
    assert NOTE not in page(treasurer, attempt)


def test_an_announced_transfer_waits(treasurer, account, fee, settings):
    settings.CLUB_IBAN_TRANSFERENCIES = iban(999)
    start = checkout.start_payment(fee.charge, "transfer", account)
    attempt = PaymentAttempt.objects.get(pk=start.attempt_id)
    assert titles(treasurer, attempt) == ["Creat", "Esperant la transferència"]


def test_a_card_payment_is_reconciled_with_its_settlement(treasurer, attempt, transit):
    pay(attempt)
    data = settlements.SettlementData(
        "LIQ-131", attempt.created_at.date(), attempt.amount_cents, 10, attempt.amount_cents - 10,
        (settlements.SettlementLine(attempt.provider_order_id, attempt.amount_cents),),
    )  # fmt: skip
    settlement = settlements.record_settlement("fake", data, by=SYSTEM)
    assert titles(treasurer, attempt)[-1] == "Pagat"
    confirm_settlement(settlement, by=treasurer)
    assert titles(treasurer, attempt)[-1] == "Conciliat"


def test_a_direct_debit_says_when_it_went_to_the_bank(treasurer, sent):
    remittances.settle_remittance(sent, bank_line(12500, treasurer), by=treasurer)
    item = sent.items.first()
    assert titles(treasurer, item.attempt) == [
        "Creat", "Posat en una remesa", "Enviat al banc", "Pagat", "Conciliat",
    ]  # fmt: skip
    html = page(treasurer, item.attempt)
    assert item.end_to_end_id in html
    assert iban(1) not in html and "IBAN" not in html
    # `started_by` hi és qui ha fet la remesa, no qui paga.
    assert "En preparar una remesa" in html and "Per qui paga" not in html


def test_a_linked_notification(treasurer, person):
    Setting.objects.filter(key=reviews.EVENT_ACTIONS).update(initial_value=True)
    event = ProviderEvent.objects.create(
        provider_code="fake", payload_hash="6" * 64, event_type="paid", order_id="ORD-131",
        amount_cents=9000, currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    reviews.link_event(event, new_fee(person), reason=NOTE, method="card", by=treasurer)
    attempt = PaymentAttempt.objects.get()
    assert titles(treasurer, attempt) == ["Notificació rebuda", "Creat", "Pagat"]
    html = page(treasurer, attempt)
    assert "En lligar una notificació a aquest càrrec" in html and NOTE not in html
    assert "Lligada a un càrrec" in html and "A revisar" not in html


def test_a_refund_is_a_step(treasurer, attempt):
    pay(attempt)
    refunds.refund(Payment.objects.get(), 1000, reason=NOTE, key=uuid4(), by=treasurer)
    assert titles(treasurer, attempt)[-1] == "Diners tornats"
    html = page(treasurer, attempt)
    assert charges.euros(1000) in html and NOTE not in html


def test_all_the_money_given_back_never_says_paid(treasurer, attempt, member):
    """Ni a la fitxa del pagament, ni al llistat, ni a la fitxa del soci (la línia plegada i la
    fila, ENC-123); si només se'n torna una part, continua dient «Pagat»."""
    pay(attempt)
    payment, client = Payment.objects.get(), client_for(treasurer)

    def said():
        file = client.get(reverse("administration:member_detail", args=[member.pk]))
        member_page = main_of(file.content.decode()).split('id="pagaments"')[1]
        listed = main_of(client.get(LIST).content.decode()).split("<tbody>")[1]
        head = page(treasurer, attempt).split("</header>")[0]
        texts = (head, listed, *member_page.split("</summary>")[:2])
        return [("Pagat<" in text, "Diners tornats<" in text) for text in texts]

    refunds.refund(payment, 1000, reason=NOTE, key=uuid4(), by=treasurer)
    assert said() == [(True, False)] * 4
    rest = payment.amount_cents - 1000
    refunds.refund(payment, rest, reason=NOTE, key=uuid4(), by=treasurer)
    assert said() == [(False, True)] * 4


def test_a_matched_refund_does_not_reconcile_the_income(treasurer, fee, bank):
    services.record_manual_payment(fee.charge, account=bank, reason="Prova", by=treasurer)
    payment = Payment.objects.get()
    back = services.record_refund(payment, 1000, reason="Prova", by=treasurer)
    out, into = lines(treasurer, (-1000, "DEVOLUCIO"), (payment.amount_cents, "INGRES"))
    reconciliation.refresh()
    reconciliation.match_movements(out, [back.pk], by=treasurer)
    attempt = PaymentAttempt.objects.get()
    assert titles(treasurer, attempt) == ["Creat", "Pagat"]
    income = payment.movements.get(kind="income")
    reconciliation.match_movements(into, [income.pk], by=treasurer)
    assert titles(treasurer, attempt) == ["Creat", "Pagat", "Conciliat"]


def test_p_137_a_transfer_reconciled_with_a_card_in_progress(treasurer, attempt, fee):
    charge = fee.charge
    [line] = lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)} QUOTA"))
    paid = "Aquest càrrec ja és pagat (Transferència,"
    assert paid not in page(treasurer, attempt)
    reconciliation.refresh()
    reconciliation.confirm(line, by=treasurer)
    assert paid in page(treasurer, attempt)  # amb la targeta encara en curs

    pay(attempt, status=base.DENIED)
    transfer = PaymentAttempt.objects.get(method="transfer")
    assert transfer.started_by == attempt.started_by  # copiat; l'obre el sistema
    assert titles(treasurer, transfer) == ["Conciliat", "Creat", "Pagat"]
    html = page(treasurer, transfer)
    assert "Per la plataforma, en acabar l'altre intent" in html and "Per qui paga" not in html
    assert "és l'hora en què ha acabat l'altre intent" in html and transfer.receipt.number in html
    assert paid not in html and paid not in page(treasurer, attempt)


def test_p_137_undone_with_the_card_in_progress_and_matched_later(treasurer, attempt, fee):
    """L'avís de la primera conciliació ja no hi compta: aquest intent neix en casar-la després."""
    charge = fee.charge
    [line] = lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)} QUOTA"))
    reconciliation.refresh()
    first = reconciliation.confirm(line, by=treasurer)
    reconciliation.undo(first, reason=NOTE, by=treasurer)
    pay(attempt, status=base.DENIED)
    reconciliation.match(line, [charge.pk], reason="Ara sí (prova)", by=treasurer)
    transfer = PaymentAttempt.objects.get(method="transfer")
    html = page(treasurer, transfer)
    assert "En conciliar la transferència" in html and "l'altre intent" not in html
    assert titles(treasurer, transfer) == ["Creat", "Pagat", "Conciliat"]


def test_the_review_reason_in_force(treasurer, attempt):
    pay(attempt, amount_cents=1)
    first = attempt.review_reason
    pay(attempt, event_id="e-2")  # ara, l'import bo
    assert attempt.review_reason != first
    steps = [s for s in open_it(treasurer, attempt).context["steps"] if s["stopped"]]
    [old, new] = steps
    assert (old["title"], old["detail"]) == ("A revisar", first)
    assert (new["title"], new["detail"]) == ("Motiu de la revisió canviat", attempt.review_reason)


# (3) Cap nom sense P4


def reviewed_and_retried(person, treasurer):
    """Un intent «a revisar», tancat com a «fallit» amb un nom a la nota, i un altre després."""
    charge = new_fee(person)
    attempt = in_progress(charge)
    attempt = attempts.transition(attempt, S.TO_REVIEW, by=SYSTEM, reason="No quadra (prova)")
    reviews.close(attempt, outcome=S.FAILED, note=NOTE, by=treasurer)
    in_progress(charge, PaymentAttempt.Method.BIZUM)
    return attempt


def test_ca3_with_p4_the_names_and_the_note(treasurer, member, person):
    attempt = reviewed_and_retried(person, treasurer)
    html = page(treasurer, attempt)
    assert "Núria Coll" in html and "Què i qui" in html and NOTE in html
    assert str(treasurer.person) in html and "Decisió: Fallit" in html and "No quadra" in html
    # Una persona sòcia porta a la seva fitxa.
    of_a_member = in_progress(new_fee(member.person))
    assert reverse("administration:member_detail", args=[member.pk]) in page(treasurer, of_a_member)


def test_ca3_without_p4_no_name_anywhere(make_admin, treasurer, person):
    attempt = reviewed_and_retried(person, treasurer)
    viewer = make_admin(R.ADMINISTRATOR, without=[P4])
    response = open_it(viewer, attempt)
    html = response.content.decode()
    assert "Núria" not in html and "Coll" not in html and NOTE not in html
    assert str(treasurer.person) not in html and "Persona</dt>" not in html
    assert "Revisat" in html and "Decisió: Fallit" in html and "Altres intents" in html
    # Ni a `payer` ni als passos: no és la plantilla qui l'amaga.
    assert response.context["payer"] is None
    assert not any(step["by"] or step["note"] for step in response.context["steps"])


def test_ca3_without_p4_no_name_of_who_records_or_reconciles(make_admin, treasurer, person, fee):
    viewer = make_admin(R.ADMINISTRATOR, without=[P4])
    services.record_manual_payment(
        fee.charge, account=TreasuryAccount.objects.get(name="Caixa"), reason=NOTE, by=treasurer
    )
    charge = new_fee(person)
    [line] = lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)} QUOTA"))
    reconciliation.refresh()
    done = reconciliation.confirm(line, by=treasurer)
    reconciliation.undo(done, reason=NOTE, by=treasurer)
    for each in PaymentAttempt.objects.all():
        html = open_it(viewer, each).content.decode()
        for name in (treasurer.person, person, fee.member.person, "Núria"):
            assert str(name) not in html


def test_ca3_a_reason_written_by_a_person_is_never_shown(make_admin, treasurer, sent):
    remittances.cancel_remittance(sent, reason=NOTE, not_collected=True, by=treasurer)
    attempt = sent.items.first().attempt
    assert AuditEntry.objects.filter(target_id=str(attempt.pk), reason=NOTE).exists()
    for by in (treasurer, make_admin(R.ADMINISTRATOR, without=[P4])):
        html = page(by, attempt)
        assert "Fallit" in html and NOTE not in html and "Núria" not in html


# (4) Ni targeta, ni IBAN, ni el cos d'una notificació


def test_ca4_nothing_of_the_notification_but_its_type(treasurer, attempt):
    # Un identificador que no pugui sortir dins de «fake-<hexadecimal>», com sí que feia «e-1».
    pay(attempt, event_id="esdeveniment-ca4", amount_cents=1)  # no quadra: «a revisar»
    event = ProviderEvent.objects.get()
    assert event.external_id == "esdeveniment-ca4"
    html = page(treasurer, attempt)
    assert "Notificació rebuda" in html and "A revisar" in html
    assert event.payload_hash not in html and event.external_id not in html
    assert not re.search(r"\b(?:\d[ -]?){13,19}\b|\bES\d{2}[ \d]{20,}", html)


# (5) Les accions que ja hi ha


def actions(by, attempt):
    """Les rutes dels botons de la capçalera, menys el rebut, que només es mira (P-1294)."""
    head = page(by, attempt).split("</header>")[0].split('class="accions"')
    if len(head) == 1:
        return set()
    found = re.findall(r'(?:href|action)="([^"]+)"', head[1])
    return {resolve(path).url_name for path in found} - {"payments_receipt"}


def test_ca5_review_only_with_edit(make_admin, treasurer, to_review, monkeypatch):
    assert actions(treasurer, to_review) == {"payments_review_close"}
    real = payment_detail_views.has_perm
    monkeypatch.setattr(
        payment_detail_views,
        "has_perm",
        lambda account, code, *a, write=False, **k: (
            not (code == REVIEW and write) and real(account, code, *a, write=write, **k)
        ),
    )
    assert actions(treasurer, to_review) == set()


def test_ca5_refund_with_b5_and_never_an_own_charge(make_admin, treasurer, attempt, member):
    assert actions(treasurer, attempt) == set()  # encara no s'ha pagat
    pay(attempt)
    payment = Payment.objects.get()
    assert actions(treasurer, attempt) == {"payments_refund"}
    assert reverse("administration:payments_refund", args=[payment.pk]) in page(treasurer, attempt)
    assert actions(make_admin(R.ADMINISTRATOR, without=[refunds.REFUND]), attempt) == set()
    # P-1274: qui paga no es torna els diners a si mateix.
    own = make_admin(R.TREASURER, person=member.person)
    assert actions(own, attempt) == set()
    assert "Aquest càrrec és teu" in page(own, attempt)
    assert "Aquest càrrec és teu" not in page(treasurer, attempt)
    # Tornat del tot, ja no hi ha res per tornar.
    refunds.refund(payment, payment.amount_cents, reason="Prova", key=uuid4(), by=treasurer)
    assert actions(treasurer, attempt) == set()


def test_ca5_resend_only_what_was_already_sent(make_admin, make_person, treasurer):
    charge = guest_charge(make_person)
    attempt = in_progress(charge)
    attempt = attempts.transition(attempt, S.FAILED, by=SYSTEM)
    assert actions(treasurer, attempt) == set()
    guest_links.create(charge.person, charge, by=SYSTEM)
    assert actions(treasurer, attempt) == {"payments_resend"}
    assert actions(make_admin(R.ADMINISTRATOR, without=["payments.resend"]), attempt) == set()


def test_opening_it_writes_nothing(treasurer, attempt):
    client = client_for(treasurer)
    before = AuditEntry.objects.count()
    assert client.get(url(attempt)).status_code == 200
    assert AuditEntry.objects.count() == before


def test_the_activity_of_the_charge(make_admin, treasurer):
    manager = make_admin(R.ADMINISTRATOR)
    row = enrolment(manager)
    attempt = in_progress(row.charge)
    link = reverse("administration:activity_detail", args=[row.activity_id])
    html = page(manager, attempt)
    assert row.activity.title in html and link in html
    # Sense AC7, el títol sense enllaç.
    assert link not in page(make_admin(R.ADMINISTRATOR, without=["activities.manage"]), attempt)


def test_enc_132_a_decision_is_not_said_to_be_the_treasurers(make_admin, to_review, transit):
    """L'administrador també decideix (RN-RP-23). L'origen «Decisió del tresorer» no surt aquí: es
    diu la decisió i, amb P4, qui l'ha pres."""
    admin = make_admin(R.ADMINISTRATOR)
    reviews.close(to_review, outcome=S.PAID, note=NOTE, by=admin)
    assert to_review.charge.payments.get().origin == Payment.Origin.TREASURER_DECISION
    html = page(admin, to_review)
    assert "Decisió: Pagat" in html and str(admin.person) in html and "tresorer" not in html
