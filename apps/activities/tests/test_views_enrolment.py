"""Pantalles d'inscripció, «Les meves activitats», participants i llista d'espera (T-M02-11,
T-M02-12, T-M02-13 i T-M02-22; AC2, AC3, AC8 i AC16; C3; CA-M02-06, 10, 12, 13, 16 i 40;
RN-M02-25). Accés directe a cada adreça, amb permís i sense. Només dades inventades.
"""

import datetime

import pytest
from django import forms
from django.urls import reverse

from apps.activities import enrolment, extensions, participants, permissions, sessions, waitlist
from apps.activities.models import Activity, DiverCertification, Enrolment, Session
from apps.activities.tests import helpers
from apps.core import audit
from apps.core.models import AuditEntry, Charge
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.models import LicenceRecord, Member

from .helpers import (
    BEFORE_DEADLINE,
    REASON,
    a_course,
    a_member,
    a_personal_account,
    an_open_outing,
    an_outing,
    at,
    client_for,
    pay,
)

pytestmark = pytest.mark.django_db

S = Enrolment.Status
ACCOUNT = Enrolment.Channel.ACCOUNT
NOW = BEFORE_DEADLINE
FAR = at(2099, 1, 1, 9)  # les vistes miren l'hora real: una data límit molt llunyana


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


def an_outing_open_now(manager, **fields):
    """Oberta de debò avui: les vistes no reben `now`."""
    fields.setdefault("starts_on", datetime.date(2099, 2, 1))
    fields.setdefault("ends_on", datetime.date(2099, 2, 1))
    fields.setdefault("registration_closes_at", FAR)
    return an_open_outing(manager, **fields)


def enrol(activity, account=None):
    account = account or a_member()
    return enrolment.enrol(activity, account.person, channel=ACCOUNT, actor=account)


def page(response):
    return main_of(response.content.decode())


# --- Inscriure's amb el compte personal (AC2) ----------------------------------------------------


def test_a_member_sees_the_own_price_and_enrols(manager):
    outing = an_outing_open_now(manager)
    account = a_member()
    client = client_for(account)
    url = reverse("activities:enrol", args=[outing.pk])

    shown = page(client.get(url))
    assert "45,00" in shown and "preu de soci" in shown
    assert "60,00" not in shown

    response = client.post(url)

    row = Enrolment.objects.get()
    assert response.status_code == 303
    assert response["Location"] == reverse("activities:my_detail", args=[row.pk])
    assert (row.person, row.status, row.price_cents) == (account.person, S.PENDING_PAYMENT, 4500)
    assert row.charge.activity == outing
    # Tornar-hi porta a la inscripció que ja té (CA-M02-13).
    assert client.get(url)["Location"] == reverse("activities:my_detail", args=[row.pk])
    assert client.post(url)["Location"] == reverse("activities:my_detail", args=[row.pk])
    assert Enrolment.objects.count() == 1


def test_ca_m02_10_a_non_member_is_told_how_to_join(manager):
    outing = an_outing_open_now(manager, open_to_non_members=False)
    client = client_for(a_personal_account())
    url = reverse("activities:enrol", args=[outing.pk])

    shown = page(client.get(url))
    assert "només per a socis" in shown
    assert reverse("members:join") in shown
    assert "<form" not in shown

    assert client.post(url).status_code == 200
    assert not Enrolment.objects.exists()


def test_a_non_member_sees_the_non_member_price(manager):
    outing = an_outing_open_now(manager, open_to_non_members=True)
    client = client_for(a_personal_account())

    shown = page(client.get(reverse("activities:enrol", args=[outing.pk])))

    assert "60,00" in shown and "preu de no soci" in shown


def test_ca_m02_12_requirements_warn_and_block_on_the_screen(manager):
    warn = an_outing_open_now(manager, licence_required=True, requirements_mode="warn")
    block = an_outing_open_now(manager, licence_required=True, requirements_mode="block")
    account = a_member()
    client = client_for(account)

    shown = page(client.get(reverse("activities:enrol", args=[warn.pk])))
    assert "revisarà aquests requisits" in shown and "Llicència vigent" in shown
    assert client.post(reverse("activities:enrol", args=[warn.pk])).status_code == 303
    row = Enrolment.objects.get(activity=warn)
    detail = page(client.get(reverse("activities:my_detail", args=[row.pk])))
    assert "Requisits per revisar" in detail and "Llicència vigent" in detail

    shown = page(client.get(reverse("activities:enrol", args=[block.pk])))
    assert "No et pots inscriure" in shown and "<form" not in shown
    response = client.post(reverse("activities:enrol", args=[block.pk]))
    assert response.status_code == 200
    assert not Enrolment.objects.filter(activity=block).exists()


def test_ca_m02_40_a_full_activity_offers_the_waiting_list(manager):
    outing = an_outing_open_now(manager, max_places=1)
    enrol(outing)
    account = a_member()
    client = client_for(account)
    url = reverse("activities:enrol", args=[outing.pk])

    shown = page(client.get(url))
    assert "llista d'espera" in shown

    response = client.post(url)
    row = Enrolment.objects.get(person=account.person)
    assert response.status_code == 303 and row.status == S.WAITLISTED
    detail = page(client.get(reverse("activities:my_detail", args=[row.pk])))
    assert "La teva posició a la llista d'espera" in detail
    outing.refresh_from_db()
    assert outing.status == Activity.Status.OPEN


def test_a_closed_or_hidden_activity_takes_no_enrolments(manager):
    closed = an_open_outing(manager)  # la data límit (2027) no ha arribat, però es tanca a mà
    Activity.objects.filter(pk=closed.pk).update(status=Activity.Status.REGISTRATION_CLOSED)
    draft = an_outing(manager)
    client = client_for(a_member())

    shown = page(client.get(reverse("activities:enrol", args=[closed.pk])))
    assert "ja no té les inscripcions obertes" in shown and "<form" not in shown
    assert client.post(reverse("activities:enrol", args=[closed.pk])).status_code == 200
    assert client.get(reverse("activities:enrol", args=[draft.pk])).status_code == 404
    assert client.post(reverse("activities:enrol", args=[draft.pk])).status_code == 404
    assert client.get(reverse("activities:enrol", args=[987654])).status_code == 404
    assert not Enrolment.objects.exists()


def test_without_a_personal_session_the_enrolment_pages_ask_to_log_in(manager, client):
    outing = an_outing_open_now(manager)
    row = enrol(outing)
    urls = [
        reverse("activities:enrol", args=[outing.pk]),
        reverse("activities:my_list"),
        reverse("activities:my_detail", args=[row.pk]),
        reverse("activities:my_calendar", args=[row.pk]),
    ]
    login = reverse("accounts:login")
    for url in urls:
        assert client.get(url)["Location"].startswith(login), url
        # Una sessió d'administració no serveix per a l'àrea personal.
        assert client_for(manager).get(url)["Location"].startswith(login), url
    assert client.post(reverse("activities:my_offer", args=[row.pk]))["Location"].startswith(login)


def test_questions_from_other_modules_are_asked_and_saved(manager):
    """Punt d'extensió de la inscripció (el 03 hi posarà el material)."""
    saved = []
    section = extensions.EnrolmentSection(
        key="prova",
        label="Secció inventada",
        fields=lambda activity, person: {
            "talla": forms.CharField(label="Talla inventada", max_length=5)
        },
        save=lambda enrolment, data: saved.append((enrolment.pk, data)),
    )
    extensions.register_enrolment_section(section)
    try:
        outing = an_outing_open_now(manager)
        client = client_for(a_member())
        url = reverse("activities:enrol", args=[outing.pk])

        assert "Talla inventada" in page(client.get(url))
        assert client.post(url, {}).status_code == 200  # falta la resposta
        assert not Enrolment.objects.exists()
        assert client.post(url, {"prova-talla": "M"}).status_code == 303
    finally:
        extensions._enrolment_sections.pop("prova", None)

    assert saved == [(Enrolment.objects.get().pk, {"talla": "M"})]


# --- Les meves activitats (AC3): només el propi --------------------------------------------------


def test_my_activities_lists_only_the_own_enrolments(manager):
    outing = an_outing_open_now(manager, title="Sortida inventada pròpia")
    other = an_outing_open_now(manager, title="Sortida inventada aliena")
    mine, theirs = a_member("Meva"), a_member("Altra")
    row = enrol(outing, mine)
    enrol(other, theirs)
    enrol(outing, theirs)

    shown = page(client_for(mine).get(reverse("activities:my_list")))

    assert "Sortida inventada pròpia" in shown and "Sortida inventada aliena" not in shown
    assert shown.count(reverse("activities:my_detail", args=[row.pk])) == 1
    assert "Altra" not in shown
    empty = page(client_for(a_personal_account()).get(reverse("activities:my_list")))
    assert "Encara no t'has inscrit" in empty


def test_someone_elses_enrolment_is_not_found_and_logged(manager):
    outing = an_outing_open_now(manager)
    mine, theirs = a_member(), a_member()
    row = enrol(outing, theirs)
    client = client_for(mine)

    for name in ("my_detail", "my_calendar"):
        assert client.get(reverse(f"activities:{name}", args=[row.pk])).status_code == 404
    assert client.post(reverse("activities:my_offer", args=[row.pk])).status_code == 404
    assert client.get(reverse("activities:my_detail", args=[987654])).status_code == 404

    entries = AuditEntry.objects.filter(action=audit.Action.PERSONAL_AREA_NOT_FOUND)
    assert entries.count() == 4
    assert all(entry.actor_account == mine for entry in entries)
    row.refresh_from_db()
    assert row.status == S.PENDING_PAYMENT


def test_the_detail_shows_the_amount_the_term_and_never_marks_it_paid_by_itself(manager):
    outing = an_outing_open_now(manager)
    account = a_member()
    row = enrol(outing, account)
    client = client_for(account)
    url = reverse("activities:my_detail", args=[row.pk])

    shown = page(client.get(url))
    assert "Pendent de pagament" in shown and "45,00" in shown and "Cal pagar abans del" in shown

    # Cap adreça del navegador no confirma el pagament: enviar-hi dades no canvia res.
    assert client.post(url, {"status": "confirmed"}).status_code == 405
    row.refresh_from_db()
    assert row.status == S.PENDING_PAYMENT

    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    shown = page(client.get(url))
    assert "Confirmada" in shown and "Cal pagar abans del" not in shown


def test_an_offer_is_accepted_or_declined_from_the_own_page(manager):
    outing = an_outing_open_now(manager, max_places=1)
    inside = enrol(outing)
    first, second = a_member("Primera"), a_member("Segona")
    one, two = enrol(outing, first), enrol(outing, second)
    Enrolment.objects.filter(pk=inside.pk).update(status=S.EXPIRED)
    waitlist.run_deadlines()
    client = client_for(first)

    shown = page(client.get(reverse("activities:my_detail", args=[one.pk])))
    assert "S'ha alliberat una plaça" in shown and "Accepto la plaça" in shown

    response = client.post(reverse("activities:my_offer", args=[one.pk]), {"resposta": "rebutja"})
    one.refresh_from_db()
    two.refresh_from_db()
    assert response.status_code == 303
    assert one.status == S.EXPIRED and two.status == S.OFFERED

    response = client_for(second).post(
        reverse("activities:my_offer", args=[two.pk]), {"resposta": "accepta"}
    )
    two.refresh_from_db()
    assert response.status_code == 303
    assert two.status == S.PENDING_PAYMENT and two.charge.amount_cents == 4500
    # Tornar-hi quan ja no hi ha oferta: missatge, cap canvi.
    again = client_for(second).post(
        reverse("activities:my_offer", args=[two.pk]), {"resposta": "accepta"}, follow=True
    )
    assert "no té cap plaça oferta" in again.content.decode()
    assert Charge.objects.filter(person=second.person).count() == 1


def test_rn_m02_25_the_calendar_has_only_the_own_schedule(manager, make_admin):  # noqa: F811
    teacher = make_admin("instructor")
    course = a_course(
        manager,
        starts_on=datetime.date(2099, 2, 1),
        ends_on=datetime.date(2099, 2, 2),
        registration_closes_at=FAR,
    )
    sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2099, 2, 1, 9),
        ends_at=at(2099, 2, 1, 11),
        location="Piscina inventada",
        instructors=[teacher.person],
    )
    helpers.states_publish(course, manager)
    mine, other = a_member("Meva"), a_member("Altra")
    row = enrol(course, mine)
    enrol(course, other)

    response = client_for(mine).get(reverse("activities:my_calendar", args=[row.pk]))

    body = response.content.decode()
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/calendar")
    assert "attachment" in response["Content-Disposition"]
    assert "BEGIN:VEVENT" in body and "Piscina inventada" in body
    for name in ("Meva", "Altra", teacher.person.first_name, "Prova"):
        assert name not in body
    # Qui espera plaça encara no té horari.
    Enrolment.objects.filter(pk=row.pk).update(status=S.WAITLISTED, waitlist_position=1)
    assert client_for(mine).get(reverse("activities:my_calendar", args=[row.pk])).status_code == 404


def test_the_personal_menu_links_to_my_activities(manager):
    client = client_for(a_personal_account())
    assert reverse("activities:my_list") in client.get(reverse("core:home")).content.decode()


def test_the_public_detail_shows_free_places_and_the_way_in(manager, client):
    outing = an_outing_open_now(manager, max_places=3)
    enrol(outing)
    url = reverse("activities:detail", args=[outing.pk])

    shown = page(client.get(url))

    assert "Places lliures" in shown and ">2<" in shown.replace(" ", "")
    assert reverse("activities:enrol", args=[outing.pk]) in shown
    assert "Prova" not in shown  # cap nom d'inscrit


def test_the_public_detail_of_a_full_activity_mentions_the_waiting_list(manager, client):
    outing = an_outing_open_now(manager, max_places=1)
    enrol(outing)

    shown = page(client.get(reverse("activities:detail", args=[outing.pk])))

    assert "llista d'espera" in shown
    assert "Inscripcions obertes" in shown  # omplir les places no les tanca (088)


# --- Participants (AC8) i minimització (C3; AC19) ------------------------------------------------


@pytest.fixture
def populated(manager, make_admin):  # noqa: F811
    """Una sortida amb una plaça pagada, una de pendent i una persona esperant; l'instructor fa
    classe en un curs amb un alumne confirmat i un de pendent."""
    outing = an_outing_open_now(manager, max_places=2, licence_required=True)
    paid, pending, waiting = enrol(outing), enrol(outing), enrol(outing)
    pay(paid.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": paid.charge_id})
    teacher = make_admin("instructor")
    course = a_course(
        manager,
        starts_on=datetime.date(2099, 3, 1),
        ends_on=datetime.date(2099, 3, 2),
        registration_closes_at=FAR,
    )
    sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2099, 3, 1, 9),
        ends_at=at(2099, 3, 1, 11),
        instructors=[teacher.person],
    )
    helpers.states_publish(course, manager)
    student, unpaid = a_member("Alumna"), a_member("Pendent")
    confirmed = enrol(course, student)
    pay(confirmed.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": confirmed.charge_id})
    enrol(course, unpaid)
    member = Member.objects.get(person=student.person)
    LicenceRecord.objects.create(
        member=member,
        licence_type="Federativa inventada",
        issued_on=datetime.date(2099, 1, 1),
        expires_on=datetime.date(2099, 12, 31),
        source=LicenceRecord.Source.values[0],
    )
    from apps.activities import catalogue

    level = catalogue.create_level(by=manager, name="Nivell inventat B1", rank=10)
    DiverCertification.objects.create(
        person=student.person, level=level, source=DiverCertification.Source.DECLARED
    )
    return type(
        "World",
        (),
        {
            "outing": outing,
            "course": course,
            "teacher": teacher,
            "student": student,
            "waiting": waiting,
            "pending": pending,
        },
    )


def test_a_manager_sees_states_prices_and_requirements(populated, manager):
    listing = participants.listing(populated.outing, viewer=manager)

    assert (listing.limited, listing.show_payment) == (False, True)
    assert (listing.occupied, listing.free, listing.max_places) == (2, 0, 2)
    assert [row.status for row in listing.inside] == [S.CONFIRMED, S.PENDING_PAYMENT]
    assert all(row.price == "45,00 €" for row in listing.inside)
    assert [row.waitlist_position for row in listing.waiting] == [1]
    assert all(row.warnings and row.warnings[0].key == "licence" for row in listing.inside)
    assert listing.inside[0].certifications is None and listing.inside[0].licence_valid is None

    url = reverse("administration:activity_participants", args=[populated.outing.pk])
    shown = page(client_for(manager).get(url))
    assert "Pendent de pagament" in shown and "45,00" in shown and "Llista d'espera" in shown
    assert (
        reverse("administration:waitlist_entry", args=[populated.outing.pk, populated.waiting.pk])
        in shown
    )


def test_without_ac19_nobody_learns_who_has_paid(populated, make_admin):  # noqa: F811
    """El responsable de material té AC8 de consulta i no té AC19: veu qui hi va, no qui ha
    pagat ni cap import."""
    viewer = make_admin("equipment_manager")
    assert permissions.can(viewer, permissions.PARTICIPANTS, write=False)
    assert not permissions.can(viewer, permissions.INCOME, write=False)

    listing = participants.listing(populated.outing, viewer=viewer)

    assert (listing.limited, listing.show_payment) == (False, False)
    assert {row.status_label for row in listing.inside} == {"Inscrit"}
    assert all(
        (row.status, row.price, row.price_kind, row.payment_due_at) == (None, None, None, None)
        for row in (*listing.inside, *listing.waiting)
    )
    url = reverse("administration:activity_participants", args=[populated.outing.pk])
    shown = page(client_for(viewer).get(url))
    assert "Pendent de pagament" not in shown and "45,00" not in shown and "Confirmada" not in shown
    assert "administration:waitlist_entry" not in shown and "/llista-espera/" not in shown


def test_c3_an_instructor_sees_only_the_confirmed_students_of_the_own_activity(populated):
    teacher = populated.teacher

    listing = participants.listing(populated.course, viewer=teacher)

    assert listing.limited and not listing.show_payment
    assert (listing.occupied, listing.free, listing.waiting, listing.ended) == (None, None, (), ())
    assert [row.name for row in listing.inside] == ["Alumna Prova"]
    row = listing.inside[0]
    assert row.certifications == ("Nivell inventat B1",) and row.licence_valid is True
    assert (row.status, row.price, row.channel, row.warnings) == (None, None, None, ())

    url = reverse("administration:activity_participants", args=[populated.course.pk])
    shown = page(client_for(teacher).get(url))
    assert "Alumna Prova" in shown and "Nivell inventat B1" in shown
    for hidden in ("Pendent Prova", "45,00", "Pendent de pagament", "example.org", "Llista d'esp"):
        assert hidden not in shown, hidden


def test_ca_m02_16_an_instructor_outside_the_own_sessions_is_not_found_and_logged(populated):
    teacher = populated.teacher
    url = reverse("administration:activity_participants", args=[populated.outing.pk])

    assert client_for(teacher).get(url).status_code == 404

    entry = AuditEntry.objects.get(action=permissions.OUT_OF_SCOPE)
    assert entry.actor_account == teacher and entry.target_id == str(populated.outing.pk)


@pytest.mark.parametrize("role", ["secretary", "board", "history_department"])
def test_roles_without_ac8_do_not_see_participants(populated, make_admin, role):  # noqa: F811
    url = reverse("administration:activity_participants", args=[populated.outing.pk])
    assert client_for(make_admin(role)).get(url).status_code == 404


# --- Llista d'espera a mà (AC16) -----------------------------------------------------------------


def test_the_manager_moves_and_offers_from_the_screen(manager):
    outing = an_outing_open_now(manager, max_places=1)
    inside, first, second = enrol(outing), enrol(outing), enrol(outing)
    client = client_for(manager)
    url = reverse("administration:waitlist_entry", args=[outing.pk, second.pk])

    assert "2 de 2" in page(client.get(url))
    response = client.post(url, {"accio": "mou", "mou-position": "1", "mou-reason": ""})
    assert response.status_code == 200 and "motiu" in page(response).lower()
    response = client.post(url, {"accio": "mou", "mou-position": "1", "mou-reason": REASON})
    assert response.status_code == 303
    assert list(enrolment.waitlist(outing)) == [second, first]

    # Sense plaça lliure no hi ha res a oferir.
    response = client.post(url, {"accio": "ofereix", "ofereix-reason": ""})
    assert response.status_code == 200 and "plaça lliure" in page(response)
    Enrolment.objects.filter(pk=inside.pk).update(status=S.EXPIRED)
    response = client.post(url, {"accio": "ofereix", "ofereix-reason": ""})
    second.refresh_from_db()
    assert response.status_code == 303 and second.status == S.OFFERED
    # Ja no és a la llista: la seva pàgina de gestió deixa d'existir.
    assert client.get(url).status_code == 404


def test_a_waiting_entry_only_opens_inside_its_activity(manager):
    outing = an_outing_open_now(manager, max_places=1)
    other = an_outing_open_now(manager, max_places=1)
    enrol(outing)
    waiting = enrol(outing)
    inside = Enrolment.objects.filter(activity=outing).exclude(pk=waiting.pk).get()
    client = client_for(manager)

    assert (
        client.get(
            reverse("administration:waitlist_entry", args=[other.pk, waiting.pk])
        ).status_code
        == 404
    )
    assert (
        client.get(
            reverse("administration:waitlist_entry", args=[outing.pk, inside.pk])
        ).status_code
        == 404
    )


@pytest.mark.parametrize("role", ["secretary", "instructor", "equipment_manager", "board"])
def test_without_ac16_the_waiting_list_cannot_be_touched(manager, make_admin, role):  # noqa: F811
    outing = an_outing_open_now(manager, max_places=1)
    enrol(outing)
    first, second = enrol(outing), enrol(outing)
    url = reverse("administration:waitlist_entry", args=[outing.pk, second.pk])
    client = client_for(make_admin(role))

    assert client.get(url).status_code == 404
    data = {"accio": "mou", "mou-position": "1", "mou-reason": REASON}
    assert client.post(url, data).status_code == 404
    assert list(enrolment.waitlist(outing)) == [first, second]
