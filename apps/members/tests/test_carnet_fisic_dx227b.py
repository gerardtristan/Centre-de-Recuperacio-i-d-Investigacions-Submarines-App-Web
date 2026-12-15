"""Número de carnet i carnet físic (T-DX-227b; decisió 119, punts 3 a 7).

Tot va darrere de `members.cards.physical_and_number_enabled`, apagat: amb l'interruptor apagat no
canvia res. Encès: el número de carnet «soci-versió»; amb un preu, la tria «També físic» després
del carnet digital, un càrrec «carnet» (mai una quota), la comanda que el pagament marca com a
pagada i la secretaria (P21) com a lliurada. Només dades inventades.
"""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.core import business_settings, charges, events
from apps.core.models import AuditEntry, Charge, Department, Event, Payment, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import cards, physical_cards
from apps.members import settings as values
from apps.members.models import AnnualFee, PhysicalCardOrder
from apps.members.tests.test_cards import SYSTEM, paid_member
from apps.members.tests.test_cards_079 import CARD, RENEW
from apps.members.tests.test_cards_079 import personal_client as client_for
from apps.members.tests.test_roster import admin_client

pytestmark = pytest.mark.django_db
PHYSICAL = "members:card_physical"
ORDERS = "administration:physical_card_orders"
R = Role.Code


@pytest.fixture
def switch_on(make_admin):  # noqa: F811
    business_settings.change(values.PHYSICAL_CARD_ENABLED, True, make_admin(R.ADMINISTRATOR))


@pytest.fixture
def priced(switch_on, make_admin):  # noqa: F811
    business_settings.change(
        values.PHYSICAL_CARD_PRICE,
        1500,
        make_admin(R.TREASURER),
        "Preu inventat",
        effective_from=timezone.localdate(),
    )


def member_with_card():
    member = paid_member()
    cards.issue_card(member, by=SYSTEM)
    client, account = client_for(member)
    return member, client, account


def pay_charge(charge):
    payment = Payment.objects.create(
        charge=charge,
        method=Payment.Method.CARD,
        amount_cents=charge.amount_cents,
        paid_at=timezone.now(),
    )
    charges.mark_paid(charge, payment, origin="provider", by=SYSTEM)
    event = Event.objects.filter(name=events.CHARGE_PAID).latest("pk")
    events.deliver(event.pk)
    events.deliver(event.pk)  # la cua el pot lliurar dues vegades


# --- Interruptor apagat: res no canvia ------------------------------------------------------


def test_switched_off_nothing_changes(make_admin):  # noqa: F811
    member, client, _account = member_with_card()
    assert "Número de carnet" not in client.get(reverse(CARD)).content.decode()
    response = client.post(reverse(RENEW), {"entenc": "1"})
    assert response.url == reverse(CARD)
    assert client.get(reverse(PHYSICAL)).status_code == 404
    secretary = admin_client(make_admin(R.SECRETARY))
    assert secretary.get(reverse(ORDERS)).status_code == 404
    with pytest.raises(ValidationError):
        physical_cards.order(member, by=SYSTEM)


# --- Encès: número de carnet ---------------------------------------------------------------


def test_switched_on_the_card_shows_its_number_and_a_new_card_a_new_number(switch_on):
    member, client, _account = member_with_card()
    assert f"{member.member_number}-1" in client.get(reverse(CARD)).content.decode()
    client.post(reverse(RENEW), {"entenc": "1"})
    assert f"{member.member_number}-2" in client.get(reverse(CARD)).content.decode()


def test_with_price_zero_the_physical_card_is_not_offered(switch_on):
    _member, client, _account = member_with_card()
    assert client.post(reverse(RENEW), {"entenc": "1"}).url == reverse(CARD)
    assert client.get(reverse(PHYSICAL)).status_code == 404


# --- Encès i amb preu: la tria, el càrrec i la comanda ------------------------------------


def test_after_the_digital_card_the_member_chooses_with_price_and_deadline(priced):
    _member, client, _account = member_with_card()
    assert client.post(reverse(RENEW), {"entenc": "1"}).url == reverse(PHYSICAL)
    page = client.get(reverse(PHYSICAL)).content.decode()
    assert "15,00" in page and "30 dies després del pagament" in page
    assert "Només digital" in page and reverse(CARD) in page


def test_the_physical_card_is_a_one_off_card_charge_never_a_fee(priced):
    member, client, account = member_with_card()
    response = client.post(reverse(PHYSICAL))
    order = PhysicalCardOrder.objects.get(card__member=member)
    charge = order.charge
    assert response.url == reverse("payments:charge", args=[charge.pk])
    assert (charge.kind, charge.amount_cents, charge.status) == ("card", 1500, "pending")
    assert charge.department.name == Department.GENERAL and charge.origin == "members.card"
    assert charge.person == member.person and order.delivery_days == 30
    assert not AnnualFee.objects.filter(charge=charge).exists()
    assert AuditEntry.objects.filter(action=physical_cards.ORDERED, actor_account=account).exists()
    # Un sol físic per carnet; un altre, amb un carnet nou.
    assert client.get(reverse(PHYSICAL)).status_code == 404
    assert client.post(reverse(PHYSICAL)).status_code == 404
    assert charge.concept == f"Carnet físic {member.member_number}-1"


def test_the_department_comes_from_its_setting(priced, make_admin):  # noqa: F811
    other = Department.objects.create(name="Secretaria (prova)")
    business_settings.change(values.PHYSICAL_CARD_DEPARTMENT, other.name, make_admin(R.TREASURER))
    member, client, _account = member_with_card()
    client.post(reverse(PHYSICAL))
    assert PhysicalCardOrder.objects.get(card__member=member).charge.department == other


def test_a_card_charge_cannot_be_paid_by_direct_debit(priced):
    member, client, _account = member_with_card()
    client.post(reverse(PHYSICAL))
    charge = PhysicalCardOrder.objects.get(card__member=member).charge
    with pytest.raises(ValidationError):
        Payment.objects.create(
            charge=charge,
            method=Payment.Method.DIRECT_DEBIT,
            amount_cents=charge.amount_cents,
            paid_at=timezone.now(),
        )


def test_paying_marks_the_order_paid_and_the_secretary_delivers_it(priced, make_admin):  # noqa: F811
    member, client, _account = member_with_card()
    client.post(reverse(PHYSICAL))
    order = PhysicalCardOrder.objects.get(card__member=member)
    secretary_account = make_admin(R.SECRETARY)
    secretary = admin_client(secretary_account)
    assert str(member.person) not in secretary.get(reverse(ORDERS)).content.decode()

    pay_charge(order.charge)
    order.refresh_from_db()
    assert order.paid_at is not None
    assert AuditEntry.objects.filter(action=physical_cards.PAID).count() == 1
    page = secretary.get(reverse(ORDERS)).content.decode()
    assert str(member.person) in page and f"{member.member_number}-1" in page

    done = reverse("administration:physical_card_delivered", args=[order.pk])
    assert secretary.post(done).status_code == 303
    order.refresh_from_db()
    assert order.delivered_at is not None and order.delivered_by == secretary_account
    entry = AuditEntry.objects.get(action=physical_cards.DELIVERED)
    assert entry.actor_account == secretary_account
    assert str(member.person) not in secretary.get(reverse(ORDERS)).content.decode()


def test_an_unpaid_order_cannot_be_delivered(priced, make_admin):  # noqa: F811
    member, client, _account = member_with_card()
    client.post(reverse(PHYSICAL))
    order = PhysicalCardOrder.objects.get(card__member=member)
    secretary = admin_client(make_admin(R.SECRETARY))
    secretary.post(reverse("administration:physical_card_delivered", args=[order.pk]))
    order.refresh_from_db()
    assert order.delivered_at is None


@pytest.mark.parametrize("role", [R.TREASURER, R.ADMINISTRATOR, R.PRESIDENT])
def test_only_p21_sees_and_marks_the_orders(priced, make_admin, role):  # noqa: F811
    member, client, _account = member_with_card()
    client.post(reverse(PHYSICAL))
    order = PhysicalCardOrder.objects.get(card__member=member)
    pay_charge(order.charge)
    other = admin_client(make_admin(role))
    assert other.get(reverse(ORDERS)).status_code in (403, 404)
    other.post(reverse("administration:physical_card_delivered", args=[order.pk]))
    order.refresh_from_db()
    assert order.delivered_at is None


# --- Ajustos: qui els edita ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "value", "allowed", "denied"),
    [
        (values.PHYSICAL_CARD_ENABLED, True, R.ADMINISTRATOR, R.TREASURER),
        (values.PHYSICAL_CARD_PRICE, 900, R.TREASURER, R.SECRETARY),
        (values.PHYSICAL_CARD_DAYS, 20, R.SECRETARY, R.TREASURER),
        (values.PHYSICAL_CARD_DEPARTMENT, "", R.TREASURER, R.SECRETARY),
    ],
)
def test_who_edits_each_setting(make_admin, key, value, allowed, denied):  # noqa: F811
    extra = {"effective_from": timezone.localdate()} if key == values.PHYSICAL_CARD_PRICE else {}
    business_settings.change(key, value, make_admin(allowed), "Prova", **extra)
    with pytest.raises(Http404):
        business_settings.change(key, value, make_admin(denied), "Prova", **extra)


def test_the_settings_start_switched_off_free_and_30_days():
    assert business_settings.get(values.PHYSICAL_CARD_ENABLED) is False
    assert business_settings.get(values.PHYSICAL_CARD_PRICE) == 0
    assert business_settings.get(values.PHYSICAL_CARD_DAYS) == 30
    assert business_settings.get(values.PHYSICAL_CARD_DEPARTMENT) == ""
    assert Charge.Kind.CARD == "card"
