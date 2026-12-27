"""T-DX-266 (P-935 A, provisional: ho confirma el tresorer; decisió 120; P-1001: el compte de
trànsit del proveïdor, resposta del propietari del 17/12/2026). Una notificació del proveïdor «a
revisar» sense intent es pot lligar a un càrrec (només amb M14 i les guardes del pagament a mà:
càrrec pendent, import igual) com un cobrament del proveïdor, amb l'ingrés al seu trànsit que la
liquidació passa al banc, o descartar amb un motiu, que queda al registre.
Lligar-la va darrere de l'interruptor `payments.unmatched_notification_actions_enabled`, apagat
(D2, irreversible: diners). Tancar-la amb una nota no mou diners i no el demana (P-378 B, decisió
131). Només dades inventades."""

from datetime import timedelta

import pytest
from django.db import connection
from django.db.utils import DatabaseError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.core import business_settings, charges, permissions
from apps.core.models import AppendOnlyError, AuditEntry, Charge, Payment, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments import payment_admin_views, privacy, reviews, settlements
from apps.payments.models import ProviderEvent, ProviderEventDecision, Receipt
from apps.payments.providers import fake
from apps.payments.tests.test_payments_list import (  # noqa: F401 (fixture)
    MANAGEMENT_ROLES,
    SYSTEM,
    URL,
    R,
    fee,
    html,
    in_progress,
    person,
)
from apps.treasury.balances import balances
from apps.treasury.models import Movement, TreasuryAccount
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_settlements import confirm
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
SWITCH = reviews.EVENT_ACTIONS
REASON = "Comprovat al proveïdor: cobrament de la quota (motiu inventat)"
D = ProviderEventDecision.Outcome


@pytest.fixture
def switch_on():
    Setting.objects.filter(key=SWITCH).update(initial_value=True)


@pytest.fixture
def event():
    return ProviderEvent.objects.create(
        provider_code="fake", payload_hash="6" * 64, event_type="paid", order_id="ORD-PROVA-266",
        amount_cents=9000, currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip


@pytest.fixture
def charge(person):  # noqa: F811
    return fee(person)  # 90,00 €, pendent


@pytest.fixture
def transit():
    return TreasuryAccount.objects.get(kind="transit", provider_code="fake")


def url(event):
    return reverse("administration:payments_event_review", args=[event.pk])


def link(account, event, charge, reason=REASON, method="card"):
    data = {"accio": "lliga", "lliga-charge": charge.pk, "lliga-reason": reason}
    if method is not None:
        data["lliga-method"] = method
    return client_for(account).post(url(event), data)


def discard(account, event, reason=REASON):
    return client_for(account).post(url(event), {"accio": "descarta", "descarta-reason": reason})


# Apagat: es tanca amb una nota (P-378 B), però no es lliga.


def test_the_switch_is_off_and_editable_by_the_treasurer_and_the_administrator(make_admin):  # noqa: F811
    setting = Setting.objects.get(key=SWITCH)
    assert (setting.module, setting.value_type, setting.initial_value) == (
        "payments", "boolean", False,
    )  # fmt: skip
    perm = permissions.CATALOG[business_settings.permission_code(SWITCH)]
    assert perm.ref == "AJ5b-16" and perm.touches_money
    assert business_settings.can_edit(make_admin(R.TREASURER), setting)
    assert business_settings.can_edit(make_admin(R.ADMINISTRATOR), setting)
    assert not business_settings.can_edit(make_admin(R.SECRETARY), setting)


def test_off_it_is_closed_with_a_note_but_never_linked(make_admin, event, charge):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    page = html(client_for(treasurer))
    assert url(event) in page and "Després, tanca-la amb una nota." in page
    text = main_of(client_for(treasurer).get(url(event)).content.decode())
    assert ">Tanca-la</button>" in text and "Lliga-la" not in text and "tresorer" not in text
    assert link(treasurer, event, charge).status_code == 404
    with pytest.raises(Http404):
        reviews.link_event(event, charge, reason=REASON, method="card", by=treasurer)
    assert not ProviderEventDecision.objects.exists() and reviews.open_events().exists()

    assert discard(treasurer, event).status_code == 302
    assert not Payment.objects.exists() and not Movement.objects.exists()
    charge.refresh_from_db()
    assert charge.status == Charge.Status.PENDING


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_closing_needs_b6_with_edit(make_admin, event, role):  # noqa: F811
    account = make_admin(role)
    allowed = role in (R.TREASURER, R.ADMINISTRATOR)
    assert discard(account, event).status_code == (302 if allowed else 404)
    assert ProviderEventDecision.objects.exists() is allowed
    if not allowed:
        with pytest.raises(Http404):
            reviews.discard_event(event, reason=REASON, by=account)


def test_a_closed_one_is_under_closed_with_the_note(make_admin, event):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    reviews.discard_event(event, reason=REASON, by=treasurer)
    page = html(client_for(treasurer))
    closed = page.split('id="notificacions-tancades"')[1].split("</table>")[0]
    assert "1 notificació del proveïdor tancada" in closed and event.order_id in closed
    assert "Tancada, sense moure diners" in closed and REASON in closed
    assert str(treasurer.person) in closed and 'id="notificacions-sense-intent"' not in page


def test_the_note_is_hidden_without_names_nor_edit(make_admin, event, monkeypatch):  # noqa: F811
    """La nota és text lliure: com la dels intents, només amb P4 o B6 amb edició."""
    treasurer = make_admin(R.TREASURER)
    reviews.discard_event(event, reason=REASON, by=treasurer)
    monkeypatch.setattr(payment_admin_views, "has_perm", lambda *args, **kwargs: False)
    page = html(client_for(treasurer))
    assert event.order_id in page and REASON not in page


# Encès.


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_the_page_needs_b6_with_edit(make_admin, switch_on, event, role):  # noqa: F811
    response = client_for(make_admin(role)).get(url(event))
    assert response.status_code == (200 if role in (R.TREASURER, R.ADMINISTRATOR) else 404)


def test_the_review_page_marks_the_payments_list_in_the_menu(make_admin, switch_on, event):  # noqa: F811
    response = client_for(make_admin(R.TREASURER)).get(url(event))
    parent = reverse("administration:payments_list")
    assert f'<a href="{parent}" aria-current="page">' in response.content.decode()


def test_on_the_list_offers_review(make_admin, switch_on, event):  # noqa: F811
    page = html(client_for(make_admin(R.TREASURER)))
    assert f'href="{url(event)}"' in page
    assert "Lliga-la al càrrec que s'ha cobrat o tanca-la amb una nota." in page


def test_the_treasurer_links_it_as_a_provider_payment_into_the_transit(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    transit,
):
    treasurer = make_admin(R.TREASURER)
    text = main_of(client_for(treasurer).get(url(event)).content.decode())
    assert ">Lliga-la a un càrrec</button>" in text and ">Tanca-la</button>" in text
    # P-1001: el diner va sempre al trànsit del proveïdor; no es tria cap compte.
    assert 'name="lliga-account"' not in text and "Compte on han entrat" not in text
    response = link(treasurer, event, charge)
    assert response.status_code == 302
    payment = Payment.objects.get()
    assert (payment.charge, payment.method) == (charge, "card")
    assert payment.origin == Payment.Origin.TREASURER_DECISION
    assert payment.provider_reference == event.order_id
    income = Movement.objects.get(payment=payment, kind=Movement.Kind.INCOME)
    assert (income.account, income.amount_cents) == (transit, 9000)
    assert Receipt.objects.filter(attempt__charge=charge, attempt__status="paid").count() == 1
    charge.refresh_from_db()
    assert charge.status == Charge.Status.PAID
    decision = ProviderEventDecision.objects.get()
    assert (decision.event, decision.outcome, decision.payment) == (event, D.LINKED, payment)
    assert decision.decided_by == treasurer
    entry = AuditEntry.objects.get(action=reviews.EVENT_LINKED)
    assert entry.reason == REASON and entry.actor_account == treasurer
    assert entry.details == {
        "event": event.pk, "charge": charge.pk, "payment": payment.pk, "method": "card",
    }  # fmt: skip
    assert not reviews.open_events().exists()
    assert url(event) not in html(client_for(treasurer))
    # Una segona vegada (doble clic): ja no és oberta, cap pagament més.
    assert link(treasurer, event, charge).status_code == 404
    with pytest.raises(reviews.NotClosable):
        reviews.link_event(event, charge, reason=REASON, method="card", by=treasurer)
    assert Payment.objects.count() == 1


@pytest.mark.parametrize("in_statement", [False, True])
def test_an_announced_transfer_is_left_unless_the_statement_brings_it(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    in_statement,
):
    """ENC-118 (P-1266 A, decisió 133): la mateixa guarda que el pagament a mà."""
    treasurer = make_admin(R.TREASURER)
    waiting = in_progress(charge, "transfer")
    if in_statement:
        lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)}"))
        with pytest.raises(reviews.PaidRefused, match="El banc ja porta una transferència"):
            reviews.link_event(event, charge, reason=REASON, method="card", by=treasurer)
    else:
        reviews.link_event(event, charge, reason=REASON, method="card", by=treasurer)
    waiting.refresh_from_db()
    assert waiting.status == ("in_progress" if in_statement else "abandoned")
    assert Payment.objects.count() == (0 if in_statement else 1)
    assert reviews.open_events().exists() is in_statement


def test_a_linked_payment_is_settled_from_the_transit_to_the_bank(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    transit,
):
    """La liquidació del proveïdor el troba per l'ordre i el passa al banc: el trànsit, a zero."""
    treasurer = make_admin(R.TREASURER)
    reviews.link_event(event, charge, reason=REASON, method="card", by=treasurer)
    fake.reset()
    try:
        on = timezone.localdate() - timedelta(days=1)
        fake.FakeProvider().settle(
            [(event.order_id, 9000)], fees_cents=50, settled_on=on, external_id="LIQ-266"
        )
        [settlement] = settlements.import_settlements()
    finally:
        fake.reset()
    assert settlement.status == settlement.Status.RECEIVED
    confirm(settlement, by=treasurer)
    assert balances(timezone.localdate()).get(pk=transit.pk).balance_cents == 0


def test_a_notification_without_any_provider_reference_is_refused(
    make_admin,  # noqa: F811
    switch_on,
    charge,
):
    """Sense ordre ni transacció, la liquidació no el trobaria: el diner es quedaria al trànsit."""
    blind = ProviderEvent.objects.create(
        provider_code="fake", payload_hash="8" * 64, event_type="paid", amount_cents=9000,
        currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    message = "La notificació no porta cap referència del proveïdor: no es pot lligar."
    _refused(make_admin(R.TREASURER), blind, charge, message)


def _refused(treasurer, event, charge, message):
    response = link(treasurer, event, charge)
    assert response.status_code == 200
    assert message in main_of(response.content.decode())
    assert not Payment.objects.exists() and not ProviderEventDecision.objects.exists()


def test_a_different_amount_is_refused(make_admin, switch_on, event, person):  # noqa: F811
    charge = fee(person, amount=8000)
    message = "L&#x27;import notificat no és el del càrrec: no es pot lligar."
    _refused(make_admin(R.TREASURER), event, charge, message)


def test_a_charge_that_is_not_pending_is_refused(make_admin, switch_on, event, charge):  # noqa: F811
    charges.cancel(charge, "Anul·lat (prova)", by=SYSTEM)
    message = "Només es registra a mà el pagament d&#x27;un càrrec pendent."
    _refused(make_admin(R.TREASURER), event, charge, message)


def test_a_notification_that_is_not_a_payment_is_refused(
    make_admin,  # noqa: F811
    switch_on,
    charge,
):
    denied = ProviderEvent.objects.create(
        provider_code="fake", payload_hash="7" * 64, event_type="denied", amount_cents=9000,
        currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    message = "Només es lliga una notificació de pagament cobrat («Pagat»)."
    _refused(make_admin(R.TREASURER), denied, charge, message)


def test_an_unknown_charge_number(make_admin, switch_on, event):  # noqa: F811
    missing = Charge(pk=987654)
    message = "No hi ha cap càrrec amb aquest número."
    _refused(make_admin(R.TREASURER), event, missing, message)


def test_without_m14_the_treasurer_does_it_and_the_server_refuses(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
):
    # B6 amb edició, sense M14 (tret a l'editor).
    admin = make_admin(R.ADMINISTRATOR, without=["core.charges.record_manual"])
    text = main_of(client_for(admin).get(url(event)).content.decode())
    assert "que el teu compte no té" in text and ">Lliga-la a un càrrec</button>" not in text
    assert link(admin, event, charge).status_code == 404
    assert not Payment.objects.exists() and not ProviderEventDecision.objects.exists()
    charge.refresh_from_db()
    assert charge.status == Charge.Status.PENDING


def test_discard_needs_a_reason_and_leaves_a_record(make_admin, switch_on, event, charge):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)  # descartar no mou diners: B6 amb edició n'hi ha prou
    response = discard(admin, event, reason="  ")
    assert response.status_code == 200
    assert "Cal una nota per tancar-la." in main_of(response.content.decode())
    assert not ProviderEventDecision.objects.exists()

    assert discard(admin, event).status_code == 302
    decision = ProviderEventDecision.objects.get()
    assert (decision.outcome, decision.payment, decision.decided_by) == (D.DISCARDED, None, admin)
    entry = AuditEntry.objects.get(action=reviews.EVENT_DISCARDED)
    assert entry.reason == REASON and entry.details == {"event": event.pk}
    assert not reviews.open_events().exists() and not Payment.objects.exists()
    # Una descartada no es lliga després ni es torna a descartar.
    assert link(make_admin(R.TREASURER), event, charge).status_code == 404
    with pytest.raises(reviews.NotClosable):
        reviews.discard_event(event, reason=REASON, by=admin)
    assert ProviderEventDecision.objects.count() == 1


def test_a_decision_is_append_only(make_admin, switch_on, event):  # noqa: F811
    decision = reviews.discard_event(event, reason=REASON, by=make_admin(R.TREASURER))
    with pytest.raises(AppendOnlyError):
        decision.delete()
    with pytest.raises(DatabaseError), connection.cursor() as cursor:
        cursor.execute("UPDATE payments_providereventdecision SET outcome = 'linked'")


def test_rgpd_the_reason_of_a_link_is_among_the_payer_targets(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    person,  # noqa: F811
):
    decision = reviews.link_event(
        event, charge, reason=REASON, method="card", by=make_admin(R.TREASURER)
    )
    targets = privacy.audit_targets(person)
    assert targets[ProviderEventDecision._meta.label_lower] == [decision.pk]


# T-DX-266b (P-1006 B, resposta del propietari del 18/12/2026): el tresorer tria targeta o Bizum.


def test_the_form_asks_card_or_bizum_with_none_chosen(make_admin, switch_on, event):  # noqa: F811
    text = main_of(client_for(make_admin(R.TREASURER)).get(url(event)).content.decode())
    assert text.count('name="lliga-method"') == 2
    assert 'value="card"' in text and 'value="bizum"' in text
    assert "checked" not in text  # cap opció triada: el tresorer l'ha de triar
    for other in ("transfer", "direct_debit", "saved_card", "manual"):
        assert f'value="{other}"' not in text


@pytest.mark.parametrize("method", [None, "", "transfer", "manual", "saved_card", "direct_debit"])
def test_no_method_or_another_one_is_a_form_error_and_nothing_is_written(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    method,
):
    response = link(make_admin(R.TREASURER), event, charge, method=method)
    assert response.status_code == 200
    assert "Tria si s&#x27;ha cobrat amb targeta o amb Bizum." in main_of(response.content.decode())
    assert not Payment.objects.exists() and not ProviderEventDecision.objects.exists()
    assert not Movement.objects.exists() and reviews.open_events().exists()


@pytest.mark.parametrize("method", [None, "", "transfer", "manual", "saved_card", "direct_debit"])
def test_the_service_refuses_any_other_method(make_admin, switch_on, event, charge, method):  # noqa: F811
    with pytest.raises(ValueError, match="targeta o amb Bizum"):
        reviews.link_event(event, charge, reason=REASON, method=method, by=make_admin(R.TREASURER))
    assert not Payment.objects.exists() and not ProviderEventDecision.objects.exists()
    assert not Movement.objects.exists() and reviews.open_events().exists()


def test_the_reason_is_still_required(make_admin, switch_on, event, charge):  # noqa: F811
    response = link(make_admin(R.TREASURER), event, charge, reason=" ", method="bizum")
    assert "Cal un motiu per lligar-la." in main_of(response.content.decode())
    assert not Payment.objects.exists()


def test_a_bizum_is_recorded_as_bizum_into_the_same_transit(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    transit,
):
    """El mètode queda al pagament, a l'intent i al registre; el compte és el mateix trànsit."""
    treasurer = make_admin(R.TREASURER)
    assert link(treasurer, event, charge, method="bizum").status_code == 302
    payment = Payment.objects.get()
    assert payment.method == "bizum"
    attempt = Receipt.objects.get(attempt__charge=charge).attempt
    assert (attempt.method, attempt.status) == ("bizum", "paid")
    income = Movement.objects.get(payment=payment, kind=Movement.Kind.INCOME)
    assert (income.account, income.amount_cents) == (transit, 9000)
    entry = AuditEntry.objects.get(action=reviews.EVENT_LINKED)
    assert entry.details["method"] == "bizum" and entry.reason == REASON
