"""Inscripció de convidats i presencial de qui no és soci, i l'edat amb la data de naixement
(T-M02-14 i T-M02-63; RN-M02-11 i 35; CA-M02-10 i 11; decisions 021 i 115, P-458). Només dades
inventades.
"""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.utils import timezone

from apps.activities import enrolment, guests
from apps.activities.models import Enrolment
from apps.core import audit, events
from apps.core.models import (
    AuditEntry,
    Charge,
    Consent,
    Event,
    GuestLink,
    LegalText,
    OutgoingEmail,
    Person,
    Role,
)
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments import checkout
from apps.payments.models import PaymentAttempt
from apps.payments.providers import fake
from apps.payments.tests.test_processing import notify, run_queue

from .helpers import AFTER_DEADLINE, BEFORE_DEADLINE, POLICY_PUBLISHED, a_member, an_open_outing

pytestmark = pytest.mark.django_db

S = Enrolment.Status
NOW = BEFORE_DEADLINE
EMAIL = "convidada@example.org"


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture(autouse=True)
def texts():
    """El text vigent que demana el formulari (el publica l'administrador amb M12)."""
    if not LegalText.objects.filter(kind="privacy").exists():
        LegalText.objects.create(
            kind="privacy", version=1, content="Política inventada.", published_at=POLICY_PUBLISHED
        )


def data(**fields):
    return {
        "first_name": "Mar",
        "last_name": "Convidada",
        "contact_email": EMAIL,
        "accept_privacy": True,
        "privacy_signed_on": datetime.date(2026, 12, 1),  # només compta al taulell (ENC-144)
        "birth_date": datetime.date(1990, 5, 1),
        **fields,
    }


def test_ca_m02_11_a_guest_pays_the_non_member_price_with_a_guest_link(manager):
    outing = an_open_outing(manager, open_to_non_members=True)

    row = guests.enrol_guest(outing, data(), now=NOW)

    assert (row.status, row.channel, row.created_by) == (S.PENDING_PAYMENT, "guest", None)
    assert (row.price_kind, row.charge.amount_cents) == ("non_member", 6000)
    person = row.person
    assert (person.origin, person.contact_email) == (Person.Origin.GUEST, EMAIL)
    link = GuestLink.objects.get(charge=row.charge)
    assert link.person == person and link.is_live()
    mail = OutgoingEmail.objects.filter(template="enllac-convidat").get()
    assert mail.to_address == EMAIL and outing.title not in mail.body_text  # sense l'activitat
    consent = Consent.objects.get(person=person, legal_text__kind="privacy")
    assert consent.channel == Consent.Channel.WEB
    entry = AuditEntry.objects.get(action=enrolment.CREATED)
    assert entry.actor_kind == AuditEntry.ActorKind.ANONYMOUS


def test_ca_m02_11_the_guest_link_pays_only_its_charge_and_confirms_the_enrolment(manager):
    fake.reset()
    outing = an_open_outing(manager, open_to_non_members=True)
    row = guests.enrol_guest(outing, data(), now=NOW)
    other = guests.enrol_guest(outing, data(contact_email="altra@example.org"), now=NOW)
    link = GuestLink.objects.get(charge=row.charge)

    with pytest.raises(checkout.NotOwnCharge):  # no obre el càrrec d'una altra persona
        checkout.start_payment(other.charge, "card", link)
    start = checkout.start_payment(row.charge, "card", link)
    attempt = PaymentAttempt.objects.get(pk=start.attempt_id)
    notify(attempt, event_id=f"ev-{attempt.pk}")
    run_queue()
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=row.charge_id):
        events.deliver(event.pk)

    row.refresh_from_db()
    assert row.status == S.CONFIRMED
    fake.reset()


def test_ca_m02_10_an_activity_only_for_members_rejects_a_guest_and_says_how(manager):
    outing = an_open_outing(manager, open_to_non_members=False)
    with pytest.raises(enrolment.NonMembersNotAllowed, match="fer soci"):
        guests.enrol_guest(outing, data(), now=NOW)
    assert not Person.objects.filter(contact_email=EMAIL).exists()


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"first_name": ""}, "nom"),
        ({"contact_email": ""}, "correu"),
        ({"accept_privacy": False}, "privacitat"),
        ({"birth_date": datetime.date(2099, 1, 1)}, ""),
    ],
)
def test_minimum_data_and_privacy_are_required(manager, fields, message):
    outing = an_open_outing(manager, open_to_non_members=True)
    with pytest.raises(ValidationError, match=message or None):
        guests.enrol_guest(outing, data(**fields), now=NOW)
    assert not Enrolment.objects.exists() and not Person.objects.filter(origin="guest").exists()


def test_a_closed_activity_rejects_guests(manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    with pytest.raises(enrolment.ActivityNotOpen):
        guests.enrol_guest(outing, data(), now=AFTER_DEADLINE)


def test_the_same_email_as_a_member_creates_a_new_person_and_reveals_nothing(manager):
    """Mai es fusiona amb una persona existent, ni es diu que el correu ja hi era (V-03)."""
    outing = an_open_outing(manager, open_to_non_members=True)
    member = a_member().person
    Person.objects.filter(pk=member.pk).update(contact_email=EMAIL)

    row = guests.enrol_guest(outing, data(), now=NOW)

    assert row.person_id != member.pk and row.price_kind == "non_member"


def test_a_free_or_waitlisted_guest_gets_no_link(manager):
    outing = an_open_outing(
        manager, open_to_non_members=True, max_places=1, price_member_cents=0,
        price_non_member_cents=0, price_override_note="Gratuïta.",
    )  # fmt: skip
    first = guests.enrol_guest(outing, data(), now=NOW)
    second = guests.enrol_guest(outing, data(contact_email="segona@example.org"), now=NOW)
    assert (first.status, second.status) == (S.CONFIRMED, S.WAITLISTED)
    assert not GuestLink.objects.exists()


# --- Presencial (AC5) ----------------------------------------------------------------------------


def test_in_person_the_ac5_account_enrols_and_records_the_consent(make_admin, manager):  # noqa: F811
    outing = an_open_outing(manager, open_to_non_members=True)
    desk = make_admin("treasurer")

    row = guests.enrol_guest(outing, data(), by=desk, now=NOW)

    assert (row.channel, row.created_by) == (Enrolment.Channel.DESK, desk)
    consent = Consent.objects.get(person=row.person, legal_text__kind="privacy")
    assert (consent.channel, consent.recorded_by) == (Consent.Channel.IN_PERSON, desk)
    assert GuestLink.objects.filter(charge=row.charge).exists()


@pytest.mark.parametrize("role", ["secretary", "instructor", "board"])
def test_in_person_without_ac5_is_not_found(make_admin, manager, role):  # noqa: F811
    outing = an_open_outing(manager, open_to_non_members=True)
    with pytest.raises(Http404):
        guests.enrol_guest(outing, data(), by=make_admin(role), now=NOW)
    assert not Person.objects.filter(contact_email=EMAIL).exists()


def test_without_the_published_texts_no_guest_can_enrol(manager, monkeypatch):
    outing = an_open_outing(manager, open_to_non_members=True)
    monkeypatch.setattr(guests, "PRIVACY", "sense_cap_text_publicat")  # els textos no s'esborren
    with pytest.raises(ValidationError, match="Torna-ho a provar"):
        guests.enrol_guest(outing, data(), now=NOW)


def test_the_guest_channel_is_only_for_the_public_form(manager):
    outing = an_open_outing(manager, open_to_non_members=True)
    account = a_member()
    for actor in (account, audit.system("una-altra-peca")):
        with pytest.raises(Http404):
            enrolment.enrol(outing, account.person, channel="guest", actor=actor, now=NOW)
    assert not Charge.objects.filter(origin="activities").exists()


def test_p_457_an_ac5_accepts_a_guest_offer_and_the_guest_gets_the_link(manager):
    from apps.activities import deadlines

    outing = an_open_outing(manager, open_to_non_members=True, max_places=1)
    first = guests.enrol_guest(outing, data(), now=NOW)
    waiting = guests.enrol_guest(outing, data(contact_email="espera@example.org"), now=NOW)
    later = NOW + datetime.timedelta(hours=73)
    deadlines.run_deadlines(now=later)
    first.refresh_from_db()
    waiting.refresh_from_db()
    assert (first.status, waiting.status) == (S.EXPIRED, S.OFFERED)

    accepted = deadlines.accept_offer(waiting, actor=manager, now=later)

    assert accepted.status == S.PENDING_PAYMENT
    assert GuestLink.objects.get(charge=accepted.charge).person == waiting.person


# --- T-M02-63: data de naixement obligatòria i edat mínima (RN-M02-35; P-458, decisió 115) -----

START = datetime.date(2027, 6, 14)  # el dia que comença `an_outing`


@pytest.mark.parametrize("by_desk", [False, True])
def test_t_m02_63_the_birth_date_is_required_without_a_minimum_age_too(
    make_admin,  # noqa: F811
    manager,
    by_desk,
):
    outing = an_open_outing(manager, open_to_non_members=True)
    desk = make_admin("treasurer") if by_desk else None
    with pytest.raises(ValidationError, match="Escriu la data de naixement"):
        guests.enrol_guest(outing, data(birth_date=None), by=desk, now=NOW)
    assert not Enrolment.objects.exists() and not Person.objects.filter(origin="guest").exists()


def test_t_m02_63_without_a_minimum_age_a_guest_enrols_from_14(manager):
    """Al web, des del dia que fa 14 anys (P-1052 B, decisió 128); abans, qualsevol data."""
    outing = an_open_outing(manager, open_to_non_members=True)
    today = timezone.localdate()  # el dia 28 com a molt, per si avui és 29 de febrer
    has_14 = datetime.date(today.year - 14, today.month, min(today.day, 28))
    assert guests.enrol_guest(outing, data(birth_date=has_14)).person.birth_date == has_14
    younger = has_14 + datetime.timedelta(days=4)
    with pytest.raises(enrolment.GuardianNeeded):
        guests.enrol_guest(outing, data(birth_date=younger, contact_email="b@example.org"))


@pytest.mark.parametrize(
    ("born", "accepted"),
    [
        (datetime.date(2009, 6, 14), True),  # fa 18 anys el mateix dia que comença
        (datetime.date(2009, 6, 15), False),  # els fa l'endemà
        (datetime.date(1990, 5, 1), True),
    ],
)
def test_t_m02_63_the_age_counts_on_the_day_the_activity_starts(manager, born, accepted):
    outing = an_open_outing(manager, open_to_non_members=True, min_age=18)
    assert outing.starts_on == START
    if accepted:
        assert guests.enrol_guest(outing, data(birth_date=born), now=NOW).person.birth_date == born
        return
    with pytest.raises(ValidationError) as error:
        guests.enrol_guest(outing, data(birth_date=born), now=NOW)
    message = error.value.messages[0]
    assert "com a mínim 18 anys el dia que comença" in message and "17" not in message
    assert not Enrolment.objects.exists() and not Person.objects.filter(origin="guest").exists()


def test_t_m02_63_no_adult_declaration_is_asked_or_recorded(make_admin, manager):  # noqa: F811
    """Ja no es demana ni es desa «Soc major d'edat»; el que ja s'hi va desar es queda."""
    outing = an_open_outing(manager, open_to_non_members=True)
    old = Person.objects.create(first_name="Antiga", origin="guest")
    adult = LegalText.objects.create(kind=guests.ADULT, version=1, content=guests.ADULT_PROPOSAL)
    Consent.objects.create(
        person=old, legal_text=adult, action=Consent.Action.GRANTED, channel=Consent.Channel.WEB
    )
    for n, by in enumerate((None, make_admin("treasurer"))):
        row = guests.enrol_guest(outing, data(contact_email=f"c{n}@example.org"), by=by, now=NOW)
        kinds = Consent.objects.filter(person=row.person).values_list("legal_text__kind", flat=True)
        assert set(kinds) == {"privacy"}
    assert Consent.objects.filter(legal_text=adult).count() == 1


def test_a_desk_guest_gets_the_guest_link_and_no_link_that_needs_a_session(manager):
    """Revisió de la #596: inscrit al taulell (canal DESK) i sense compte, només l'enllaç segur,
    també en acceptar una plaça oferta."""
    from apps.activities import deadlines, notifications
    from apps.core.models import OutgoingEmail

    outing = an_open_outing(manager, open_to_non_members=True, max_places=1)
    first = guests.enrol_guest(outing, data(), by=manager, now=NOW)
    assert first.channel == "desk"
    assert not OutgoingEmail.objects.filter(template=notifications.PAYMENT).exists()
    waiting = guests.enrol_guest(
        outing, data(contact_email="taulell@example.org"), by=manager, now=NOW
    )
    later = NOW + datetime.timedelta(hours=73)
    deadlines.run_deadlines(now=later)
    waiting.refresh_from_db()
    accepted = deadlines.accept_offer(waiting, actor=manager, now=later)
    assert GuestLink.objects.get(charge=accepted.charge).person == waiting.person
    assert not OutgoingEmail.objects.filter(template=notifications.PAYMENT).exists()
