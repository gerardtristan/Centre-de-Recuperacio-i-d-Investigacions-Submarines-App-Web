"""Termini de l'excepció de client (T-M07-42; decisió 110, P-710 provisional): en enviar, reben el
butlletí per aquesta base els socis actius i qui ha pagat una activitat, un curs o una llicència
dins `website.client_exception_months` (12 d'inici). Tot continua darrere de
`website.client_exception_enabled`, apagat. Només dades inventades."""

import datetime

import pytest
from django.utils import timezone

from apps.accounts.models import Account
from apps.core import audit, charges, events
from apps.core.models import Charge, Department, Event, Payment, Person, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.models import Member, MembershipType
from apps.payments.expiry import months_after
from apps.website import clients, newsletter
from apps.website.models import ClientObjection

pytestmark = pytest.mark.django_db
SYSTEM = audit.system("proves-t-m07-42")
K = Charge.Kind


@pytest.fixture(autouse=True)
def on():
    Setting.objects.filter(key=clients.SWITCH).update(initial_value=True)


def _person(email):
    return Person.objects.create(
        first_name="Client", last_name="Inventada", origin="web", contact_email=email
    )


def _pay(person, *, months_ago=0, kind=K.ENROLMENT, method=Payment.Method.CARD,
         origin="provider"):  # fmt: skip
    general = Department.objects.get(name=Department.GENERAL)
    charge = charges.create_charge(person, kind=kind, amount_cents=4500, concept="Concepte",
                                   origin="activities", by=SYSTEM, department=general)  # fmt: skip
    paid_at = months_after(timezone.now(), -months_ago)
    charges.record_payment(charge, method=method, origin=origin, by=SYSTEM,
                           paid_at=paid_at)  # fmt: skip
    return Event.objects.get(name=events.CHARGE_PAID, payload__charge=charge.pk)


def _client(email, **pay):
    person = _person(email)
    subscription = clients.on_charge_paid(_pay(person, **pay))
    assert subscription is not None
    return person, subscription


def _member(person, status=Member.Status.ACTIVE, number=1954):
    return Member.objects.create(
        person=person, member_number=number, type=MembershipType.objects.get(code="full"),
        status=status, joined_on=datetime.date(2026, 1, 1),
    )  # fmt: skip


def _months(value):
    Setting.objects.filter(key=clients.MONTHS).update(initial_value=value)


def test_the_term_is_a_setting_of_twelve_months():
    setting = Setting.objects.get(key=clients.MONTHS)
    assert (setting.module, setting.value_type, setting.initial_value) == ("website", "integer", 12)


@pytest.mark.parametrize("kind", [K.ENROLMENT, K.LICENCE])
def test_a_payment_eleven_months_ago_receives_it_and_thirteen_does_not(kind):
    _p, recent = _client("recent@example.org", months_ago=11, kind=kind)
    _client("antic@example.org", months_ago=13, kind=kind)
    assert list(newsletter.recipients()) == [recent]


def test_an_active_member_receives_it_without_a_recent_payment():
    person, subscription = _client("soci@example.org", months_ago=30, kind=K.FEE)
    assert not newsletter.recipients().exists()  # una quota antiga sola no compta
    _member(person)
    assert list(newsletter.recipients()) == [subscription]


@pytest.mark.parametrize("status", [Member.Status.PENDING, Member.Status.UNPAID,
                                    Member.Status.LEFT])  # fmt: skip
def test_a_member_that_is_not_active_needs_a_recent_payment(status):
    person, _subscription = _client("no.actiu@example.org", months_ago=13)
    _member(person, status)
    assert not newsletter.recipients().exists()


def test_a_no_always_wins_even_for_an_active_member_with_a_recent_payment():
    person, _subscription = _client("soci.no@example.org")
    _member(person)
    assert newsletter.recipients().exists()
    # Directament, sense `object_to` (que també dona de baixa): prova la comprovació en enviar.
    ClientObjection.objects.create(email_hash=clients._hash("soci.no@example.org"))
    assert not newsletter.recipients().exists()


def test_a_no_with_another_email_of_the_person_wins_too():
    person, _subscription = _client("contacte.no@example.org")
    account = Account.objects.create_personal(person, "entrada.no@example.org")
    assert newsletter.recipients().exists()
    # Un «no» desat només amb el correu d'entrada (p. ex. abans de tenir el compte).
    ClientObjection.objects.create(email_hash=clients._hash(account.login))
    assert not newsletter.recipients().exists()


def _account(person, email, status):
    account = Account.objects.create_personal(person, email)
    account.status = status
    account.save()
    return account


def test_to_send_only_the_contact_email_and_active_accounts_count():
    for name, status in [("pendent", Account.Status.PENDING), ("actiu", Account.Status.ACTIVE),
                         ("desactivat", Account.Status.DISABLED)]:  # fmt: skip
        person, _subscription = _client(f"contacte.{name}@example.org")
        _account(person, f"entrada.{name}@example.org", status)
    assert clients.current_emails() == {
        "contacte.pendent@example.org", "contacte.actiu@example.org",
        "contacte.desactivat@example.org", "entrada.actiu@example.org",
    }  # fmt: skip


def test_an_unverified_login_email_is_never_subscribed():
    person = _person("")
    account = _account(person, "sense.verificar@example.org", Account.Status.PENDING)
    assert clients.on_charge_paid(_pay(person)) is None
    account.status = Account.Status.ACTIVE  # ha confirmat el correu
    account.save()
    assert clients.on_charge_paid(_pay(person)).email == "sense.verificar@example.org"


def test_the_queries_do_not_grow_with_the_number_of_people(django_assert_max_num_queries):
    def add(n):
        for i in range(n):
            person, _subscription = _client(f"persona-{Person.objects.count()}@example.org")
            _account(person, f"entrada-{person.pk}@example.org", Account.Status.ACTIVE)
            if i % 2:
                _member(person, number=5000 + person.pk)

    add(2)
    with django_assert_max_num_queries(8):
        assert len(clients.current_emails()) == 4
    add(10)
    with django_assert_max_num_queries(8):
        assert len(clients.current_emails()) == 24


def test_a_cancelled_transfer_payment_does_not_count(make_admin):  # noqa: F811
    person = _person("anullat@example.org")
    clients.on_charge_paid(_pay(person, method=Payment.Method.TRANSFER, origin="reconciliation"))
    assert newsletter.recipients().exists()
    charge = Charge.objects.get(person=person)
    charges.revert_paid_transfer(charge, "Error inventat", by=make_admin(Role.Code.TREASURER))
    assert not newsletter.recipients().exists()


def test_changing_the_setting_changes_the_result():
    _p, eleven = _client("onze@example.org", months_ago=11)
    _p, thirteen = _client("tretze@example.org", months_ago=13)
    _months(14)
    assert set(newsletter.recipients()) == {eleven, thirteen}
    _months(10)
    assert not newsletter.recipients().exists()


def test_a_returned_or_refunded_payment_does_not_count():
    person, _subscription = _client("retornat@example.org")
    charge = Charge.objects.get(person=person)
    charges.cancel(charge, "Devolució inventada", by=SYSTEM)
    assert not newsletter.recipients().exists()


def test_consent_subscriptions_do_not_depend_on_the_term():
    from apps.website.models import NewsletterSubscription as Sub

    email = "consentiment@example.org"
    consent = Sub.objects.create(
        email=email, status=Sub.Status.CONFIRMED, basis=Sub.Basis.CONSENT,
        token=f"t-{email}", requested_at=timezone.now(), confirmed_at=timezone.now(),
    )  # fmt: skip
    _client("antic2@example.org", months_ago=13)
    assert list(newsletter.recipients()) == [consent]


def test_switched_off_nobody_of_the_client_basis_receives_it():
    _client("recent2@example.org")
    Setting.objects.filter(key=clients.SWITCH).update(initial_value=False)
    assert not newsletter.recipients().exists()
