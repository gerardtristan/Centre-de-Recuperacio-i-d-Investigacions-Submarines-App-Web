"""Inscripció d'un convidat i inscripció presencial (T-M02-14 i T-M02-34; RN-M02-11 i RN-M02-35;
CA-M02-10, CA-M02-11 i CA-M02-37; AC2 i AC5), i els correus que hi van (T-M02-21, primera part).
Només dades inventades.
"""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.models import EmailLinkRequest
from apps.activities import enrolment, guests, notifications, waitlist
from apps.activities.models import Enrolment
from apps.core import consents
from apps.core.models import AuditEntry, Charge, Consent, GuestLink, OutgoingEmail, Person
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import (
    BEFORE_DEADLINE,
    a_member,
    a_person,
    a_personal_account,
    an_open_outing,
    at,
    client_for,
    pay,
)

pytestmark = pytest.mark.django_db

S = Enrolment.Status
NOW = BEFORE_DEADLINE
FAR = at(2099, 1, 1, 9)
EMAIL = "convidada.inventada@example.org"
GUEST = {"first_name": "Laia", "last_name": "Convidada Inventada", "email": EMAIL}
FORM = {**GUEST, "is_adult": "on", "accept_privacy": "on"}


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


@pytest.fixture
def texts(make_admin):  # noqa: F811
    publisher = make_admin("administrator")
    return {
        kind: consents.publish_text(kind, f"Text de prova: {kind}.", by=publisher)
        for kind in guests.REQUIRED_TEXTS
    }


def open_to_all(manager, **fields):
    return an_open_outing(manager, open_to_non_members=True, **fields)


def open_now(manager, **fields):
    """Oberta de debò avui (les vistes miren l'hora real)."""
    fields.setdefault("open_to_non_members", True)
    return an_open_outing(
        manager,
        starts_on=datetime.date(2099, 2, 1),
        ends_on=datetime.date(2099, 2, 1),
        registration_closes_at=FAR,
        **fields,
    )


def enrol_guest(activity, **overrides):
    data = {**GUEST, "accepts_privacy": True, "is_adult": True, "now": NOW, **overrides}
    return guests.enrol_guest(activity, **data)


def mails(template=None):
    rows = OutgoingEmail.objects.order_by("pk")
    return rows.filter(template=template) if template else rows


# --- CA-M02-11 i CA-M02-37: el convidat ----------------------------------------------------------


def test_ca_m02_11_a_guest_enrols_at_the_non_member_price_and_gets_the_link(manager, texts):
    outing = open_to_all(manager)

    row = enrol_guest(outing)

    person = row.person
    assert (person.first_name, person.contact_email, person.origin) == ("Laia", EMAIL, "guest")
    assert person.birth_date is None and not person.accounts.exists()
    assert (row.channel, row.status) == (Enrolment.Channel.GUEST, S.PENDING_PAYMENT)
    assert (row.price_kind, row.price_cents) == (Enrolment.PriceKind.NON_MEMBER, 6000)
    assert row.created_by is None
    link = GuestLink.objects.get()
    assert (link.person, link.charge) == (person, row.charge)
    assert [m.to_address for m in mails("enllac-convidat")] == [EMAIL]
    assert [m.to_address for m in mails(notifications.ENROLLED_PENDING)] == [EMAIL]
    created = AuditEntry.objects.get(action=enrolment.CREATED)
    assert created.actor_kind == "system" and created.actor_account is None


def test_ca_m02_37_the_adult_declaration_is_mandatory_and_stored_as_a_consent(manager, texts):
    outing = open_to_all(manager)

    with pytest.raises(ValidationError, match="menors"):
        enrol_guest(outing, is_adult=False)
    with pytest.raises(ValidationError, match="privacitat"):
        enrol_guest(outing, accepts_privacy=False)
    assert not Person.objects.filter(contact_email=EMAIL).exists()
    assert not Enrolment.objects.exists()

    row = enrol_guest(outing)

    granted = {
        c.legal_text.kind: c for c in Consent.objects.filter(person=row.person, action="granted")
    }
    assert set(granted) == {"privacy", "adult_declaration"}
    declaration = granted["adult_declaration"]
    assert declaration.legal_text == texts["adult_declaration"]  # la versió del text
    assert declaration.channel == Consent.Channel.WEB
    assert row.person.birth_date is None  # cap data de naixement


def test_without_the_legal_texts_guests_cannot_enrol(manager):
    outing = open_to_all(manager)
    assert guests.current_texts() is None
    with pytest.raises(guests.Unavailable):
        enrol_guest(outing)
    assert not Enrolment.objects.exists()


def test_ca_m02_10_a_guest_cannot_enrol_in_a_members_only_activity(manager, texts):
    outing = an_open_outing(manager, open_to_non_members=False)
    with pytest.raises(enrolment.NonMembersNotAllowed, match="fer soci"):
        enrol_guest(outing)
    assert not Enrolment.objects.exists()


def test_an_address_with_a_personal_account_gets_no_enrolment_only_a_mail(manager, texts):
    outing = open_to_all(manager)
    account = a_member()

    assert enrol_guest(outing, email=account.login.upper()) is None

    assert not Enrolment.objects.exists()
    sent = mails(notifications.HAS_ACCOUNT).get()
    assert sent.to_address == account.login
    assert str(outing.pk) in sent.body_text and "entra amb el teu compte" in sent.body_text


def test_the_same_address_cannot_enrol_twice_and_nothing_tells(manager, texts):
    outing = open_to_all(manager)
    first = enrol_guest(outing)
    before = mails().count()

    assert enrol_guest(outing, first_name="Una altra") is None

    assert Enrolment.objects.count() == 1 and mails().count() == before
    assert Person.objects.filter(contact_email=EMAIL).count() == 1
    first.refresh_from_db()
    assert first.status == S.PENDING_PAYMENT


def test_a_guest_waiting_or_in_a_free_activity_gets_a_mail_but_no_link(manager, texts):
    full = open_to_all(manager, max_places=1)
    member = a_member()
    enrolment.enrol(full, member.person, channel="account", actor=member, now=NOW)
    free = open_to_all(manager, price_member_cents=0, price_non_member_cents=0)

    waiting = enrol_guest(full)
    confirmed = enrol_guest(free, email="una.altra@example.org")

    assert (waiting.status, waiting.waitlist_position) == (S.WAITLISTED, 1)
    assert confirmed.status == S.CONFIRMED and confirmed.charge is None
    assert not GuestLink.objects.exists()
    assert mails(notifications.ENROLLED_WAITING).get().to_address == EMAIL
    assert mails(notifications.CONFIRMED).get().to_address == "una.altra@example.org"
    # Un convidat no té «Les meves activitats»: el correu no hi enllaça.
    assert "/socis/activitats/" not in mails(notifications.ENROLLED_WAITING).get().body_text


def test_the_guest_channel_is_only_for_the_guest_service(manager, texts):
    outing = open_to_all(manager)
    person = a_person()
    for actor in (None, manager, a_personal_account()):
        with pytest.raises(Http404):
            enrolment.enrol(outing, person, channel="guest", actor=actor, now=NOW)
    assert not Enrolment.objects.exists()


# --- Correus del 02 (T-M02-21, primera part) -----------------------------------------------------


def test_each_step_writes_to_the_person_with_only_the_own_data(manager):
    outing = an_open_outing(manager, max_places=1, title="Sortida inventada de correus")
    first, second = a_member("Primera"), a_member("Segona")
    one = enrolment.enrol(outing, first.person, channel="account", actor=first, now=NOW)
    two = enrolment.enrol(outing, second.person, channel="account", actor=second, now=NOW)

    pending = mails(notifications.ENROLLED_PENDING).get()
    waiting = mails(notifications.ENROLLED_WAITING).get()
    assert pending.to_address == first.login and "45,00" in pending.body_text
    assert reverse("activities:my_detail", args=[one.pk]) in pending.body_text
    assert waiting.to_address == second.login and "posició a la llista: 1" in waiting.body_text
    for sent in (pending, waiting):
        assert "Sortida inventada de correus" in sent.subject
        assert "Primera" not in sent.body_text and "Segona" not in sent.body_text

    waitlist.run_deadlines(one.payment_due_at)
    expired = mails(notifications.EXPIRED).get()
    offered = mails(notifications.OFFERED).get()
    assert expired.to_address == first.login and "no s'ha pagat" in expired.body_text
    assert offered.to_address == second.login
    assert reverse("activities:my_detail", args=[two.pk]) in offered.body_text

    two.refresh_from_db()
    accepted = waitlist.accept_offer(two, actor=second, now=one.payment_due_at)
    assert mails(notifications.ENROLLED_PENDING).count() == 2
    pay(accepted.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": accepted.charge_id})
    waitlist.activity_charges.on_charge_paid({"charge_id": accepted.charge_id})  # repetit
    confirmed = mails(notifications.CONFIRMED).get()  # un sol correu
    assert confirmed.to_address == second.login


def test_someone_without_any_address_gets_no_mail_and_nothing_fails(manager, texts):
    outing = open_to_all(manager)
    person = a_person("Sense correu")
    assert notifications.address_for(person) == ""

    row = guests.enrol_desk(outing, by=manager, person=person, is_adult=True, now=NOW)

    assert row.status == S.PENDING_PAYMENT
    assert not mails().exists() and not GuestLink.objects.exists()


# --- Presencial (AC5) ----------------------------------------------------------------------------


def test_desk_enrols_a_member_at_the_member_price_without_asking_the_age(manager):
    outing = an_open_outing(manager, open_to_non_members=False)
    account = a_member()

    assert guests.find_people(account.login) == [account.person]
    row = guests.enrol_desk(outing, by=manager, person=account.person, now=NOW)

    assert (row.channel, row.created_by) == (Enrolment.Channel.DESK, manager)
    assert row.price_kind == Enrolment.PriceKind.MEMBER
    assert not Consent.objects.filter(person=account.person).exists()
    assert not GuestLink.objects.exists()  # té compte: ho veu a «Les meves activitats»
    assert AuditEntry.objects.get(action="activities.enrolment.desk").details == {
        "new_person": False
    }


def test_desk_creates_a_new_person_with_the_declarations(manager, texts):
    outing = open_to_all(manager)

    with pytest.raises(ValidationError, match="menors"):
        guests.enrol_desk(outing, by=manager, **GUEST, accepts_privacy=True, now=NOW)
    with pytest.raises(ValidationError, match="privacitat"):
        guests.enrol_desk(outing, by=manager, **GUEST, is_adult=True, now=NOW)
    with pytest.raises(ValidationError, match="nom"):
        guests.enrol_desk(
            outing, by=manager, email=EMAIL, accepts_privacy=True, is_adult=True, now=NOW
        )
    assert not Person.objects.filter(contact_email=EMAIL).exists()

    row = guests.enrol_desk(
        outing, by=manager, **GUEST, accepts_privacy=True, is_adult=True, now=NOW
    )

    person = row.person
    assert (person.origin, person.contact_email) == ("in_person", EMAIL)
    assert row.price_kind == Enrolment.PriceKind.NON_MEMBER
    consents_given = Consent.objects.filter(person=person)
    assert {c.legal_text.kind for c in consents_given} == {"privacy", "adult_declaration"}
    assert all(
        (c.channel, c.recorded_by) == (Consent.Channel.IN_PERSON, manager) for c in consents_given
    )
    assert GuestLink.objects.get().charge == row.charge  # sense compte: enllaç per pagar


def test_desk_asks_whether_an_existing_non_member_is_an_adult(manager, texts):
    outing = open_to_all(manager)
    person = a_person("Coneguda")

    with pytest.raises(ValidationError, match="menors"):
        guests.enrol_desk(outing, by=manager, person=person, now=NOW)
    row = guests.enrol_desk(outing, by=manager, person=person, is_adult=True, now=NOW)

    kinds = {c.legal_text.kind for c in Consent.objects.filter(person=person)}
    assert row.status == S.PENDING_PAYMENT and kinds == {"adult_declaration"}


@pytest.mark.parametrize("role", ["secretary", "instructor", "board", "equipment_manager"])
def test_ac5_is_checked_before_anything_is_created(make_admin, manager, texts, role):  # noqa: F811
    outing = open_to_all(manager)
    with pytest.raises(Http404):
        guests.enrol_desk(
            outing, by=make_admin(role), **GUEST, accepts_privacy=True, is_adult=True, now=NOW
        )
    assert not Person.objects.filter(contact_email=EMAIL).exists()


# --- Pantalles -----------------------------------------------------------------------------------


def page(response):
    return main_of(response.content.decode())


def test_the_public_form_enrols_a_guest_and_answers_the_same_whatever_happens(
    manager, texts, client
):
    outing = open_now(manager)
    url = reverse("activities:enrol", args=[outing.pk])

    shown = page(client.get(url))
    assert "Inscripció sense compte" in shown and "60,00" in shown
    assert "Soc major d&#x27;edat" in shown  # l'etiqueta del camp surt escapada
    assert "birth" not in shown and "naixement" not in shown.lower()

    response = client.post(url, FORM)
    assert response.status_code == 303 and response["Location"] == url
    neutral = page(client.get(url))
    assert "Hem rebut la teva petició" in neutral
    assert Enrolment.objects.get().person.contact_email == EMAIL

    # La mateixa adreça una altra vegada, i l'adreça d'un compte: la mateixa resposta, cap canvi.
    account = a_member()
    for email in (EMAIL, account.login):
        again = client.post(url, {**FORM, "email": email})
        assert again.status_code == 303
        assert page(client.get(url)) == neutral
    assert Enrolment.objects.count() == 1


def test_ca_m02_37_the_form_rejects_a_missing_adult_declaration(manager, texts, client):
    outing = open_now(manager)
    url = reverse("activities:enrol", args=[outing.pk])

    response = client.post(url, {**GUEST, "accept_privacy": "on"})
    assert response.status_code == 200
    assert "de moment el club no admet" in page(response).lower()
    response = client.post(url, {**GUEST, "is_adult": "on"})
    assert response.status_code == 200 and "política de privacitat" in page(response)

    assert not Enrolment.objects.exists()
    assert not Person.objects.filter(contact_email=EMAIL).exists()


def test_ca_m02_10_the_public_form_is_not_offered_for_members_only(manager, texts, client):
    outing = open_now(manager, open_to_non_members=False)
    url = reverse("activities:enrol", args=[outing.pk])

    shown = page(client.get(url))
    assert "només per a socis" in shown and reverse("members:join") in shown
    assert "<form" not in shown
    assert client.post(url, FORM).status_code == 200
    assert not Enrolment.objects.exists()


def test_without_the_texts_the_public_form_is_unavailable(manager, client):
    outing = open_now(manager)
    response = client.get(reverse("activities:enrol", args=[outing.pk]))
    assert response.status_code == 503 and "<form" not in page(response)


def test_the_public_form_is_rate_limited_by_origin(manager, texts, client):
    outing = open_now(manager)
    url = reverse("activities:enrol", args=[outing.pk])
    for n in range(10):
        assert client.post(url, {**FORM, "email": f"persona{n}@example.org"}).status_code == 303
    assert EmailLinkRequest.objects.filter(purpose="enrol").count() == 10

    response = client.post(url, {**FORM, "email": "onzena@example.org"})

    assert response.status_code == 429
    assert Enrolment.objects.count() == 10
    assert not Person.objects.filter(contact_email="onzena@example.org").exists()


def test_an_admin_session_is_treated_as_a_visitor_on_the_public_form(manager, texts):
    outing = open_now(manager)
    shown = page(client_for(manager).get(reverse("activities:enrol", args=[outing.pk])))
    assert "Inscripció sense compte" in shown


def test_the_desk_screen_finds_the_person_and_enrols(manager, texts):
    outing = open_now(manager)
    account = a_member("Sòcia")
    client = client_for(manager)
    url = reverse("administration:activity_enrol", args=[outing.pk])

    assert "Busca la persona" in page(client.get(url))
    found = page(client.post(url, {"pas": "cerca", "email": account.login}))
    assert "Sòcia Prova" in found and "soci del club" in found
    assert account.login not in found.replace(f'value="{account.login}"', "")

    response = client.post(
        url, {"pas": "inscriu", "email": account.login, "person": str(account.person.pk)}
    )
    assert response.status_code == 303
    row = Enrolment.objects.get()
    assert (row.person, row.channel, row.created_by) == (account.person, "desk", manager)

    # Una persona nova: sense les caselles, error i res desat.
    data = {"pas": "inscriu", "email": EMAIL, "person": "nova", **GUEST}
    response = client.post(url, data)
    assert response.status_code == 200 and "menors" in page(response)
    assert Enrolment.objects.count() == 1
    response = client.post(url, {**data, "is_adult": "on", "accept_privacy": "on"})
    assert response.status_code == 303
    assert Enrolment.objects.filter(person__contact_email=EMAIL).count() == 1


def test_the_desk_screen_cannot_enrol_someone_who_was_not_found_for_that_address(manager, texts):
    outing = open_now(manager)
    other = a_member()
    client = client_for(manager)
    url = reverse("administration:activity_enrol", args=[outing.pk])

    response = client.post(
        url, {"pas": "inscriu", "email": "ningu@example.org", "person": str(other.person.pk)}
    )

    assert response.status_code == 200
    assert not Enrolment.objects.exists()


def test_a_charge_for_a_guest_is_a_real_pending_charge(manager, texts):
    row = enrol_guest(open_to_all(manager))
    assert row.charge.status == Charge.Status.PENDING and row.charge.amount_cents == 6000
