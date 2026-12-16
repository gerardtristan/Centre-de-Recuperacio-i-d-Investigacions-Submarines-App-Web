"""T-DX-266 (P-935 A, provisional: ho confirma el tresorer; decisió 120). Una notificació del
proveïdor «a revisar» sense intent es pot lligar a un càrrec (només amb M14 i les guardes del
pagament a mà: càrrec pendent, import igual) o descartar amb un motiu, que queda al registre.
Tot darrere de l'interruptor `payments.unmatched_notification_actions_enabled`, apagat (D2,
irreversible: diners). Només dades inventades."""

import pytest
from django.db import connection
from django.db.utils import DatabaseError
from django.http import Http404
from django.urls import reverse

from apps.core import business_settings, charges, permissions
from apps.core.models import AppendOnlyError, AuditEntry, Charge, Payment, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments import privacy, reviews
from apps.payments.models import ProviderEvent, ProviderEventDecision
from apps.payments.tests.test_payments_list import (  # noqa: F401 (fixture)
    MANAGEMENT_ROLES,
    SYSTEM,
    URL,
    R,
    fee,
    html,
    person,
)
from apps.treasury.models import TreasuryAccount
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
def cash():
    return TreasuryAccount.objects.get(name="Caixa")


def url(event):
    return reverse("administration:payments_event_review", args=[event.pk])


def link(account, event, charge, cash, reason=REASON):
    data = {"accio": "lliga", "lliga-charge": charge.pk, "lliga-account": cash.pk}
    return client_for(account).post(url(event), {**data, "lliga-reason": reason})


def discard(account, event, reason=REASON):
    return client_for(account).post(url(event), {"accio": "descarta", "descarta-reason": reason})


# Apagat: exactament com abans.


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


def test_off_the_list_has_no_action_and_the_page_does_not_exist(
    make_admin,  # noqa: F811
    event,
    charge,
    cash,
):
    treasurer = make_admin(R.TREASURER)
    page = html(client_for(treasurer))
    assert url(event) not in page
    assert "Lligar-la a un càrrec o descartar-la des d'aquí encara no és possible." in page
    assert client_for(treasurer).get(url(event)).status_code == 404
    assert link(treasurer, event, charge, cash).status_code == 404
    assert discard(treasurer, event).status_code == 404
    assert not ProviderEventDecision.objects.exists() and not Payment.objects.exists()
    with pytest.raises(Http404):
        reviews.discard_event(event, reason=REASON, by=treasurer)


# Encès.


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_the_page_needs_b6_with_edit(make_admin, switch_on, event, role):  # noqa: F811
    response = client_for(make_admin(role)).get(url(event))
    assert response.status_code == (200 if role in (R.TREASURER, R.ADMINISTRATOR) else 404)


def test_on_the_list_offers_review(make_admin, switch_on, event):  # noqa: F811
    page = html(client_for(make_admin(R.TREASURER)))
    assert f'href="{url(event)}"' in page
    assert "Lliga-la al càrrec que s'ha cobrat o descarta-la amb un motiu." in page


def test_the_treasurer_links_it_with_one_manual_payment(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    cash,
):
    treasurer = make_admin(R.TREASURER)
    text = main_of(client_for(treasurer).get(url(event)).content.decode())
    assert ">Lliga-la a un càrrec</button>" in text and ">Descarta-la</button>" in text
    response = link(treasurer, event, charge, cash)
    assert response.status_code == 302
    payment = Payment.objects.get()
    assert (payment.charge, payment.method, payment.reason) == (charge, "manual", REASON)
    charge.refresh_from_db()
    assert charge.status == Charge.Status.PAID
    decision = ProviderEventDecision.objects.get()
    assert (decision.event, decision.outcome, decision.payment) == (event, D.LINKED, payment)
    assert decision.decided_by == treasurer
    entry = AuditEntry.objects.get(action=reviews.EVENT_LINKED)
    assert entry.reason == REASON and entry.actor_account == treasurer
    assert entry.details == {"event": event.pk, "charge": charge.pk, "payment": payment.pk}
    assert not reviews.open_events().exists()
    assert url(event) not in html(client_for(treasurer))
    # Una segona vegada (doble clic): ja no és oberta, cap pagament més.
    assert link(treasurer, event, charge, cash).status_code == 404
    with pytest.raises(reviews.NotClosable):
        reviews.link_event(event, charge, account=cash, reason=REASON, by=treasurer)
    assert Payment.objects.count() == 1


def _refused(treasurer, event, charge, cash, message):
    response = link(treasurer, event, charge, cash)
    assert response.status_code == 200
    assert message in main_of(response.content.decode())
    assert not Payment.objects.exists() and not ProviderEventDecision.objects.exists()


def test_a_different_amount_is_refused(make_admin, switch_on, event, person, cash):  # noqa: F811
    charge = fee(person, amount=8000)
    message = "L&#x27;import notificat no és el del càrrec: no es pot lligar."
    _refused(make_admin(R.TREASURER), event, charge, cash, message)


def test_a_charge_that_is_not_pending_is_refused(make_admin, switch_on, event, charge, cash):  # noqa: F811
    charges.cancel(charge, "Anul·lat (prova)", by=SYSTEM)
    message = "Només es registra a mà el pagament d&#x27;un càrrec pendent."
    _refused(make_admin(R.TREASURER), event, charge, cash, message)


def test_a_notification_that_is_not_a_payment_is_refused(
    make_admin,  # noqa: F811
    switch_on,
    charge,
    cash,
):
    denied = ProviderEvent.objects.create(
        provider_code="fake", payload_hash="7" * 64, event_type="denied", amount_cents=9000,
        currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    message = "Només es lliga una notificació de pagament cobrat («Pagat»)."
    _refused(make_admin(R.TREASURER), denied, charge, cash, message)


def test_an_unknown_charge_number(make_admin, switch_on, event, cash):  # noqa: F811
    missing = Charge(pk=987654)
    message = "No hi ha cap càrrec amb aquest número."
    _refused(make_admin(R.TREASURER), event, missing, cash, message)


def test_without_m14_the_treasurer_does_it_and_the_server_refuses(
    make_admin,  # noqa: F811
    switch_on,
    event,
    charge,
    cash,
):
    admin = make_admin(R.ADMINISTRATOR)  # B6 amb edició, sense M14
    text = main_of(client_for(admin).get(url(event)).content.decode())
    assert "Això ho fa el tresorer" in text and ">Lliga-la a un càrrec</button>" not in text
    assert link(admin, event, charge, cash).status_code == 404
    assert not Payment.objects.exists() and not ProviderEventDecision.objects.exists()
    charge.refresh_from_db()
    assert charge.status == Charge.Status.PENDING


def test_discard_needs_a_reason_and_leaves_a_record(make_admin, switch_on, event, charge, cash):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)  # descartar no mou diners: B6 amb edició n'hi ha prou
    response = discard(admin, event, reason="  ")
    assert response.status_code == 200
    assert "Cal un motiu per descartar-la." in main_of(response.content.decode())
    assert not ProviderEventDecision.objects.exists()

    assert discard(admin, event).status_code == 302
    decision = ProviderEventDecision.objects.get()
    assert (decision.outcome, decision.payment, decision.decided_by) == (D.DISCARDED, None, admin)
    entry = AuditEntry.objects.get(action=reviews.EVENT_DISCARDED)
    assert entry.reason == REASON and entry.details == {"event": event.pk}
    assert not reviews.open_events().exists() and not Payment.objects.exists()
    # Una descartada no es lliga després ni es torna a descartar.
    assert link(make_admin(R.TREASURER), event, charge, cash).status_code == 404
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
    cash,
    person,  # noqa: F811
):
    decision = reviews.link_event(
        event, charge, account=cash, reason=REASON, by=make_admin(R.TREASURER)
    )
    targets = privacy.audit_targets(person)
    assert targets[ProviderEventDecision._meta.label_lower] == [decision.pk]
