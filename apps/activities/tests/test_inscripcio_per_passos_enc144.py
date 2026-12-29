"""ENC-144 (decisió 134; RN-M02-11 i RN-M02-35): la inscripció presencial, per passos. Els errors de
cada persona són a `test_guest_enrolment_views`, `test_inscripcio_persona_existent_enc013` i
`test_convidats_menors_enc025`. Només dades inventades."""

import datetime
import html
import time

import pytest
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.db import connection
from django.http import Http404
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from procrastinate.contrib.django.models import ProcrastinateJob

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.accounts.tasks import forget_expired_sessions
from apps.activities import cancellation, deadlines, enrolment, guests
from apps.activities.models import Activity, Enrolment, OutingType
from apps.activities.permissions import AC5, OUT_OF_SCOPE
from apps.core.models import (
    AuditEntry,
    Charge,
    Consent,
    GuestLink,
    LegalText,
    OutgoingEmail,
    Person,
    Role,
    RolePermission,
)
from apps.core.permission_catalog import CATALOG, SCOPE_ALL, SCOPE_OWN_ACTIVITIES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment.models import EquipmentNeed, EquipmentType, TypicalEquipmentTemplate
from apps.equipment.needs import SECTION_KEY
from conftest import CommittedDataTestCase, run_together

from .helpers import (
    POLICY_PUBLISHED,
    a_member,
    a_personal_account,
    an_open_outing,
    at_the_desk,
    desk_post,
    desk_shows,
    desk_url,
)
from .test_enrolment import _committed_manager

pytestmark = pytest.mark.django_db
S = Enrolment.Status
EMAIL = "nova.enc144@example.org"
NEW = {
    "first_name": "Berta", "last_name": "Nova Inventada", "contact_email": EMAIL,
    "phone": "600000144", "birth_date": "1990-05-01", "privacy_signed_on": "2026-12-01",
}  # fmt: skip
SAVED = (Person, Enrolment, EquipmentNeed, Charge, Consent, GuestLink, OutgoingEmail,
         ProcrastinateJob, AuditEntry)  # fmt: skip


@pytest.fixture(autouse=True)
def texts():
    LegalText.objects.get_or_create(
        kind="privacy",
        version=1,
        defaults={"content": "Política inventada.", "published_at": POLICY_PUBLISHED},
    )


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def desk(login_as, manager):
    return login_as(manager, AREA_ADMIN)


@pytest.fixture
def outing(manager):
    for name in ("Jaquet", "Ampolla", "Ploms"):
        TypicalEquipmentTemplate.objects.create(
            outing_type=OutingType.objects.get(name="Sortida de busseig"),
            quantity_per_participant=1,
            equipment_type=EquipmentType.objects.get(name=name),
        )  # fmt: skip
    return an_open_outing(manager, open_to_non_members=True)


def material(**changes):
    pk = {name: EquipmentType.objects.get(name=name).pk for name in ("Jaquet", "Ampolla", "Ploms")}
    return {
        f"need_{pk['Jaquet']}": "need", f"size_{pk['Jaquet']}": "M",
        f"need_{pk['Ampolla']}": "need", f"litres_{pk['Ampolla']}": "12",
        f"need_{pk['Ploms']}": "own",
        **{key.format(**pk): value for key, value in changes.items()},
    }  # fmt: skip


def text(response):
    return html.unescape(response.content.decode())


def counts():
    return [model.objects.count() for model in SAVED]


def to_the_summary(client, activity, person=None, **data):
    """Tots els passos menys confirmar: el que ha d'enviar el botó."""
    if person:
        desk_shows(client, person)
        data = {"persona": person, "dades_de": person, **data}
        done = desk_post(client, activity, "", data, "?nou=0")
        assert done.status_code == 303, done.context["error"]
    else:
        assert desk_post(client, activity, "", {**NEW, **data}, "?nou=1").status_code == 303
    assert desk_post(client, activity, "material", material()).status_code == 303
    assert desk_post(client, activity, "opcions").status_code == 303
    page = client.get(desk_url(activity, "resum"))
    return {"id": page.context["id"], "vist": page.context["seen"]}


def needs_of(row):
    needs = EquipmentNeed.objects.filter(enrolment=row)
    return sorted(needs.values_list("equipment_type__name", "brings_own", "size", "litres"))


# --- 1. El mateix que si s'hi apunta la persona --------------------------------------------------


def test_1_the_result_is_the_same_as_enrolling_oneself(desk, outing):
    online, at_desk = a_member("Primera"), a_member("Segona")
    own = enrolment.enrol(
        outing, online.person, channel="account", actor=online, answers={SECTION_KEY: material()}
    )
    assert at_the_desk(desk, outing, at_desk.person_id, material=material()).status_code == 303
    row = Enrolment.objects.get(person=at_desk.person)
    assert row.channel == Enrolment.Channel.DESK
    assert needs_of(row) == needs_of(own) and len(needs_of(row)) == 3
    same = ("status", "price_kind", "price_cents")
    assert [getattr(row, f) for f in same] == [getattr(own, f) for f in same]
    assert (row.charge.amount_cents, row.charge.status) == (own.charge.amount_cents, "pending")


def test_a_new_person_gets_the_invitation_in_the_same_transaction(desk, outing):
    assert at_the_desk(desk, outing, material=material(), **NEW).status_code == 303
    row = Enrolment.objects.get()
    assert (row.person.contact_email, row.person.origin) == (EMAIL, Person.Origin.GUEST)
    assert row.price_kind == Enrolment.PriceKind.NON_MEMBER and len(needs_of(row)) == 3
    jobs = ProcrastinateJob.objects.filter(task_name="accounts.invite_new")
    assert [job.args for job in jobs] == [{"person_id": row.person_id}]


# --- 2. Tornar enrere no perd res ----------------------------------------------------------------


def test_2_going_back_keeps_everything_also_after_correcting_the_person(desk, outing):
    to_the_summary(desk, outing)
    first = text(desk.get(desk_url(outing)))
    assert all(f'value="{value}"' in first for value in NEW.values())
    rows = desk.get(desk_url(outing, "material")).context["material"]["obligatori"]
    assert {(r["nom"], r["tria"], r["mida"]) for r in rows} == {
        ("Jaquet", "need", "M"), ("Ampolla", "need", "12"), ("Ploms", "own", ""),
    }  # fmt: skip
    desk_post(desk, outing, "", {**NEW, "first_name": "Berta Maria"})
    page = desk.get(desk_url(outing, "resum"))
    assert page.context["name"].startswith("Berta Maria") and len(page.context["material"]) == 3


def test_another_person_does_not_keep_the_material_of_the_previous_one(desk, outing):
    to_the_summary(desk, outing, a_member("Primera", account=False).pk)
    other = a_member("Segona", account=False).pk
    desk_shows(desk, other)
    desk_post(desk, outing, "", {"persona": other})
    assert desk.get(desk_url(outing, "resum"))["Location"] == desk_url(outing, "material")
    rows = desk.get(desk_url(outing, "material")).context["material"]["obligatori"]
    assert not any(row["tria"] for row in rows)


# --- 3. Res no es desa fins a «Confirma la inscripció» -------------------------------------------


def test_3_nothing_is_saved_before_confirming_and_no_data_is_in_an_address(desk, outing):
    before = counts()
    first = desk_post(desk, outing, "", NEW, "?nou=1")
    assert first["Location"] == desk_url(outing, "material")
    second = desk_post(desk, outing, "material", material())
    assert second["Location"] == desk_url(outing, "opcions")
    assert desk_post(desk, outing, "opcions", {})["Location"] == desk_url(outing, "resum")
    page = text(desk.get(desk_url(outing, "resum")))
    assert "Confirma la inscripció" in page and "01/12/2026" in page
    assert "Berta" not in page[: page.index("</title>")]
    assert counts() == before
    desk_post(desk, outing, "", {"descarta": "1"})
    assert "Berta" not in repr(dict(desk.session)) and counts() == before


def test_the_draft_is_gone_after_confirming(desk, outing):
    assert at_the_desk(desk, outing, material=material(), **NEW).status_code == 303
    assert "Berta" not in repr(dict(desk.session)) and EMAIL not in repr(dict(desk.session))


def test_an_expired_session_does_not_keep_the_draft(desk, outing):
    to_the_summary(desk, outing)
    Session.objects.update(expire_date=timezone.now() - datetime.timedelta(minutes=1))
    forget_expired_sessions(0)
    assert not Session.objects.exists()


def test_a_later_step_goes_to_the_first_one_missing(desk, outing):
    for step in ("material", "opcions", "resum"):
        assert desk.get(desk_url(outing, step))["Location"] == desk_url(outing)
    assert desk.get(desk_url(outing, "cap")).status_code == 404


def test_the_material_says_which_row_is_wrong(desk, outing):
    member = a_member(account=False).pk
    desk_shows(desk, member)
    desk_post(desk, outing, "", {"persona": member})
    page = desk_post(desk, outing, "material", material(**{"size_{Jaquet}": ""}))
    rows = {row["nom"]: row["error"] for row in page.context["material"]["obligatori"]}
    assert rows == {"Jaquet": "Escriu la talla.", "Ampolla": "", "Ploms": ""}
    page = desk_post(desk, outing, "material", {})
    assert all(row["error"] for row in page.context["material"]["obligatori"])


# --- 5. Plena, i el que canvia mentre s'omple ----------------------------------------------------


def test_5_a_full_activity_offers_the_waitlist(desk, manager, outing):
    Activity.objects.filter(pk=outing.pk).update(max_places=1)
    guests.enrol_existing(outing, a_member("Primera", account=False).pk, by=manager)
    seen = to_the_summary(desk, outing)
    page = text(desk.get(desk_url(outing, "resum")))
    assert "L'activitat és plena." in page and "Apunta-la a la llista d'espera" in page
    assert "Confirma la inscripció" not in page
    done = desk.post(desk_url(outing, "resum"), seen, follow=True)
    assert "La persona és a la llista d'espera." in text(done)
    row = Enrolment.objects.get(person__contact_email=EMAIL)
    assert (row.status, row.charge) == (S.WAITLISTED, None) and len(needs_of(row)) == 3


@pytest.mark.parametrize("change", ["price", "place"])
def test_a_change_after_the_summary_warns_and_saves_nothing(desk, manager, outing, change):
    seen = to_the_summary(desk, outing)
    if change == "price":
        Activity.objects.filter(pk=outing.pk).update(price_non_member_cents=9900)
    else:
        Activity.objects.filter(pk=outing.pk).update(max_places=1)
        guests.enrol_existing(outing, a_member("Primera", account=False).pk, by=manager)
    before = counts()
    done = desk.post(desk_url(outing, "resum"), seen, follow=True)
    assert "no s'ha desat res" in text(done) and counts() == before
    assert done.context["seen"] != seen["vist"]
    again = {"id": done.context["id"], "vist": done.context["seen"]}
    desk.post(desk_url(outing, "resum"), again)
    assert Enrolment.objects.filter(person__contact_email=EMAIL).count() == 1


def test_a_closed_activity_says_so(desk, outing):
    to_the_summary(desk, outing)
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.CLOSED)
    assert "no té les inscripcions obertes" in text(desk.get(desk_url(outing, "resum")))
    assert "Berta" not in repr(dict(desk.session))


# --- 6. AC5 amb «les seves activitats» -----------------------------------------------------------


def test_6_with_ac5_for_own_activities_only_those(
    login_as, manager, make_admin  # noqa: F811
):  # fmt: skip
    assert CATALOG[AC5].allowed_scopes == (SCOPE_ALL, SCOPE_OWN_ACTIVITIES)
    assert set(CATALOG[AC5].initial.values()) == {SCOPE_ALL}  # ningú no canvia d'abast
    helper = make_admin(Role.Code.COURSES_MANAGER)
    own = an_open_outing(manager, open_to_non_members=True, responsible=helper.person)
    other = an_open_outing(manager, open_to_non_members=True)
    data = {**NEW, "birth_date": datetime.date(1990, 5, 1),
            "privacy_signed_on": datetime.date(2026, 12, 1)}  # fmt: skip
    row = guests.enrol_guest(other, data, by=manager)  # quan encara era per a totes
    RolePermission.objects.filter(
        role__code=Role.Code.COURSES_MANAGER, permission_code=AC5
    ).update(scope=SCOPE_OWN_ACTIVITIES)  # fmt: skip
    client = login_as(helper, AREA_ADMIN)
    search = "administration:activity_desk_person_search"
    assert client.get(desk_url(own)).status_code == 200
    assert client.post(reverse(search, args=[own.pk]), {"q": "Prova"}).status_code == 200
    assert client.post(reverse(search, args=[other.pk]), {"q": "Prova"}).status_code == 403
    for step in ("", "material", "opcions", "resum"):
        assert client.get(desk_url(other, step)).status_code == 404
        assert client.post(desk_url(other, step), NEW).status_code == 404
    with pytest.raises(Http404):
        guests.enrol_guest(other, data, by=helper)
    assert at_the_desk(client, own, **NEW).status_code == 303
    assert Enrolment.objects.filter(activity=own).count() == 1

    # Els altres serveis amb AC5 també miren l'activitat, no només la pantalla, i l'intent queda al
    # registre: la transacció del servei no el desfà (CA-M02-16).
    Enrolment.objects.filter(pk=row.pk).update(
        status=S.OFFERED, offer_expires_at=timezone.now() + datetime.timedelta(days=1)
    )
    member = a_member(account=False)
    for attempt in (
        lambda: cancellation.cancel_enrolment(row, by=helper, reason="Motiu inventat."),
        lambda: enrolment.enrol(other, member, channel="desk", actor=helper),
        lambda: deadlines.accept_offer(row, actor=helper),
        lambda: deadlines.decline_offer(row, actor=helper),
        lambda: guests.record_guardian(row, {}, by=helper),
    ):
        before = AuditEntry.objects.filter(action=OUT_OF_SCOPE).count()
        with pytest.raises(Http404):
            attempt()
        assert AuditEntry.objects.filter(action=OUT_OF_SCOPE).count() == before + 1


# --- Consentiments: només signats en paper, amb la data ------------------------------------------


def test_the_privacy_policy_is_recorded_as_signed_on_paper(desk, manager, outing):
    at_the_desk(desk, outing, material=material(), **NEW)
    consent = Consent.objects.get(person__contact_email=EMAIL)
    assert (consent.channel, consent.recorded_by) == (Consent.Channel.IN_PERSON, manager)
    entry = AuditEntry.objects.get(action="consents.granted", target_id=str(consent.person_id))
    assert entry.details["signed_on_paper"] == "2026-12-01"


@pytest.mark.parametrize("day", ["", "2999-01-01"])
def test_without_the_signed_paper_nobody_new_is_enrolled(desk, manager, outing, day):
    page = desk_post(desk, outing, "", {**NEW, "privacy_signed_on": day}, "?nou=1")
    assert page.context["form"].errors["privacy_signed_on"]
    data = {**NEW, "birth_date": datetime.date(1990, 5, 1), "accept_privacy": True}
    data["privacy_signed_on"] = datetime.date.fromisoformat(day) if day else None
    with pytest.raises(ValidationError, match="signat en paper"):
        guests.enrol_guest(outing, data, by=manager)


def test_a_paper_older_than_the_policy_is_not_valid(desk, manager, outing):
    LegalText.objects.create(
        kind="privacy", version=2, content="Política nova, inventada.",
        published_at=POLICY_PUBLISHED + datetime.timedelta(days=40),
    )  # fmt: skip
    page = desk_post(desk, outing, "", NEW, "?nou=1")
    assert "és del 11/12/2026; cal signar-la de nou" in text(page)
    data = {**NEW, "birth_date": datetime.date(1990, 5, 1)}
    with pytest.raises(ValidationError, match="cal signar-la de nou"):
        guests.enrol_guest(
            outing, {**data, "privacy_signed_on": datetime.date(2026, 12, 10)}, by=manager
        )
    guests.enrol_guest(
        outing, {**data, "privacy_signed_on": datetime.date(2026, 12, 11)}, by=manager
    )


# --- Qui es tria, i el que no passa d'una persona a una altra ------------------------------------

GUARDIAN = {
    "guardian_name": "Montse Representant Inventada", "guardian_email": "montse@example.org",
    "guardian_phone": "600000001", "guardian_authorised": "on",
}  # fmt: skip


def a_child(first):
    return Person.objects.create(
        first_name=first, last_name="Petit Inventat", origin="guest",
        birth_date=datetime.date(2016, 5, 1),
    )  # fmt: skip


def test_an_id_written_by_hand_says_nothing_of_the_person(desk, outing):
    child = a_child("Pol")
    page = desk_post(desk, outing, "", {"persona": child.pk})
    assert page.status_code == 200 and "Tria la persona de la llista" in text(page)
    assert "Pol" not in text(page) and "guardian_name" not in text(page)
    search = reverse("administration:activity_desk_person_search", args=[outing.pk])
    assert "Pol" in text(desk.post(search, {"q": "Pol"}))
    assert "guardian_name" in text(desk_post(desk, outing, "", {"persona": child.pk}))


def test_another_child_never_gets_the_representative_of_the_previous_one(desk, outing):
    first, second = a_child("Pol"), a_child("Nil")
    desk_shows(desk, first.pk, second.pk)
    sent = {"persona": first.pk, "dades_de": first.pk, **GUARDIAN}
    for _with_a_draft in range(2):  # mentre es tria i, després, corregint l'esborrany
        page = desk_post(desk, outing, "", {**sent, "persona": second.pk})
        assert page.status_code == 200 and "Nil" in text(page)
        assert 'name="guardian_name"' in text(page) and "montse" not in text(page).lower()
        assert desk_post(desk, outing, "", sent).status_code == 303
    other = {**GUARDIAN, "guardian_email": "joan@example.org"}
    assert at_the_desk(desk, outing, second.pk, material=material(), **other).status_code == 303
    row = Enrolment.objects.get()
    assert (row.person, row.guardian.email) == (second, "joan@example.org")


def test_another_new_person_starts_from_zero(desk, outing):
    clara = {**NEW, "first_name": "Clara", "birth_date": "1985-02-03"}
    for query in ("?nou=1", ""):  # «Crea un no soci», o escrivint-la al damunt de l'altra
        to_the_summary(desk, outing)
        assert "Berta" not in text(desk.get(desk_url(outing) + "?nou=1"))
        desk_post(desk, outing, "", clara, query)
        assert desk.get(desk_url(outing, "resum"))["Location"] == desk_url(outing, "material")
        rows = desk.get(desk_url(outing, "material")).context["material"]["obligatori"]
        assert not any(row["tria"] for row in rows)


def test_a_tab_left_behind_saves_nothing(desk, outing):
    to_the_summary(desk, outing)
    old = desk.session["desk_enrolment"]["id"]
    seen = to_the_summary(desk, outing, first_name="Clara", birth_date="1985-02-03")
    for step, data in (("", NEW), ("material", material()), ("opcions", {}), ("", {"descarta": 1})):
        done = desk.post(desk_url(outing, step), {**data, "id": old}, follow=True)
        assert "en una altra pestanya" in text(done), step
        assert desk.session["desk_enrolment"]["id"] == seen["id"]
    page = desk.get(desk_url(outing, "material")).context["material"]
    assert page["accio_url"].endswith(f"?id={seen['id']}")
    assert f'name="id" value="{seen["id"]}"' in text(desk.get(desk_url(outing, "opcions")))


def test_a_draft_that_comes_back_after_confirming_enrols_nobody_twice(desk, outing):
    seen = to_the_summary(desk, outing)
    draft = dict(desk.session["desk_enrolment"])
    assert desk.post(desk_url(outing, "resum"), seen).status_code == 303
    session = desk.session  # una altra petició de la mateixa sessió la desa tal com era
    session["desk_enrolment"] = {**draft, "id": "un-altre-pas"}
    session.save()
    again = desk.post(desk_url(outing, "resum"), {**seen, "id": "un-altre-pas"}, follow=True)
    assert "ja està feta" in text(again)
    assert Person.objects.filter(contact_email=EMAIL).count() == Enrolment.objects.count() == 1
    assert "Berta" not in repr(dict(desk.session))


def test_the_summary_says_who_and_where_the_emails_go(desk, outing):
    to_the_summary(desk, outing)
    page = text(desk.get(desk_url(outing, "resum")))
    assert "01/05/1990" in page and EMAIL in page
    child = {**NEW, "first_name": "Pol", "birth_date": "2016-05-01", **GUARDIAN}
    to_the_summary(desk, outing, **child)
    page = text(desk.get(desk_url(outing, "resum")))
    assert "Montse Representant Inventada" in page and "montse@example.org" in page
    assert EMAIL not in page
    known = a_member("Martina", account=False)  # AC5 no dona accés al seu correu sencer
    Person.objects.filter(pk=known.pk).update(contact_email="martina@example.org")
    to_the_summary(desk, outing, known.pk)
    page = text(desk.get(desk_url(outing, "resum")))
    assert "m***@example.org" in page and "martina@example.org" not in page


# --- L'edat d'un no soci que ja té fitxa (RN-M02-35) ----------------------------------------------


def a_guest(birth_date=None):
    return Person.objects.create(
        first_name="Nil", last_name="Convidat Inventat", contact_email="nil@example.org",
        origin="guest", birth_date=birth_date,
    )  # fmt: skip


def test_a_known_non_member_without_a_birth_date_has_to_give_it(desk, outing, manager):
    guest = a_guest()
    with pytest.raises(ValidationError, match="Escriu la data de naixement"):
        guests.enrol_existing(outing, guest.pk, by=manager)
    page = at_the_desk(desk, outing, guest.pk, material=material())
    assert page.status_code == 200 and "Escriu la data de naixement." in text(page)
    assert 'name="birth_date"' in text(page)
    bad = at_the_desk(desk, outing, guest.pk, material=material(), birth_date="2099-01-01")
    assert bad.status_code == 200 and 'name="birth_date"' in text(bad)
    to_the_summary(desk, outing, guest.pk, birth_date="1990-05-01")
    assert "01/05/1990" in text(desk.get(desk_url(outing, "resum")))
    guest.refresh_from_db()
    assert guest.birth_date is None and not Enrolment.objects.exists()
    assert (
        at_the_desk(desk, outing, guest.pk, material=material(), birth_date="1990-05-01")
    ).status_code == 303
    guest.refresh_from_db()
    assert guest.birth_date == datetime.date(1990, 5, 1)
    assert Enrolment.objects.get().person == guest
    row = AuditEntry.objects.get(action="persons.birth_date_set")
    assert row.actor_account == manager and "1990" not in repr(row.details)


def test_a_known_non_member_below_the_minimum_age_is_not_enrolled(desk, outing, manager):
    Activity.objects.filter(pk=outing.pk).update(min_age=18)
    outing.refresh_from_db()
    guest = a_guest(datetime.date(2011, 5, 1))
    with pytest.raises(ValidationError, match="com a mínim 18 anys"):
        guests.enrol_existing(outing, guest.pk, by=manager)
    page = at_the_desk(desk, outing, guest.pk, material=material())
    assert page.status_code == 200 and "com a mínim 18 anys" in text(page)
    late = a_guest()  # i amb la data que s'escriu ara, que tampoc no es desa
    page = at_the_desk(desk, outing, late.pk, material=material(), birth_date="2011-05-01")
    assert page.status_code == 200 and "com a mínim 18 anys" in text(page)
    late.refresh_from_db()
    assert late.birth_date is None and not Enrolment.objects.exists()


def test_the_new_birth_date_can_ask_for_the_representative(desk, outing):
    child, other = a_guest(), a_guest()
    date = {"birth_date": "2016-05-01"}
    page = at_the_desk(desk, outing, child.pk, material=material(), **date)
    assert page.status_code == 200 and 'name="guardian_name"' in text(page)
    assert 'value="2016-05-01"' in text(page)
    # La data tampoc no passa d'una persona a una altra.
    page = at_the_desk(desk, outing, other.pk, dades_de=child.pk, **date)
    assert page.status_code == 200 and "2016-05-01" not in text(page)
    done = at_the_desk(desk, outing, child.pk, material=material(), **date, **GUARDIAN)
    assert (
        done.status_code == 303 and Enrolment.objects.get().guardian.email == "montse@example.org"
    )


def test_a_date_corrected_to_an_adult_drops_the_representative(desk, outing):
    guest = a_guest()
    to_the_summary(desk, outing, guest.pk, birth_date="2016-05-01", **GUARDIAN)
    page = text(desk.get(desk_url(outing, "resum")))
    assert "Montse Representant" in page and "montse@example.org" in page
    to_the_summary(desk, outing, guest.pk, birth_date="1990-05-01", **GUARDIAN)
    assert "montse" not in repr(dict(desk.session)).lower()
    page = text(desk.get(desk_url(outing, "resum")))
    assert "Representant" not in page and "n***@example.org" in page


def test_the_summary_shows_the_birth_date_of_the_file(desk, outing):
    guest = a_guest()
    to_the_summary(desk, outing, guest.pk, birth_date="2016-05-01", **GUARDIAN)
    # Mentrestant, una altra petició n'ha desat una, d'adult: és la que val.
    Person.objects.filter(pk=guest.pk).update(birth_date=datetime.date(1985, 2, 3))
    page = text(desk.get(desk_url(outing, "resum")))
    assert "03/02/1985" in page and "01/05/2016" not in page
    assert "Representant" not in page and "n***@example.org" in page


def test_a_birth_date_saved_meanwhile_is_not_overwritten(outing, manager, monkeypatch):
    guest = a_guest()  # la còpia llegida abans del bloqueig: encara sense data
    Person.objects.filter(pk=guest.pk).update(birth_date=datetime.date(1985, 2, 3))
    monkeypatch.setattr(guests.members, "selectable_person", lambda pk: guest)
    guests.enrol_existing(outing, guest.pk, by=manager, birth_date=datetime.date(1990, 5, 1))
    assert Person.objects.get(pk=guest.pk).birth_date == datetime.date(1985, 2, 3)


def test_the_activity_is_always_locked_before_the_person(login_as, manager):
    """Taulell i web, en el mateix ordre: si no, dues inscripcions alhora de la mateixa persona es
    podrien esperar l'una a l'altra."""
    outing = an_open_outing(manager, open_to_non_members=True)
    date = datetime.date(1990, 5, 1)
    client = login_as(a_personal_account(), AREA_PERSONAL)
    web, data = reverse("activities:member_enrol", args=[outing.pk]), {"birth_date": "1990-05-01"}
    guest = a_guest()
    for enrols in (
        lambda: guests.enrol_existing(outing, guest.pk, by=manager, birth_date=date),
        lambda: client.post(web, data),
    ):
        with CaptureQueriesContext(connection) as queries:
            enrols()
        locks = [
            q["sql"] for q in queries if " FOR UPDATE" in q["sql"] or " FOR NO KEY" in q["sql"]
        ]
        tables = [sql.split(' FROM "')[1].split('"')[0] for sql in locks]
        assert tables.index("activities_activity") < tables.index("core_person")
    assert Enrolment.objects.count() == 2


def test_a_member_is_never_asked_for_the_birth_date(desk, outing):
    member = a_member(account=False)
    assert member.birth_date is None
    assert at_the_desk(desk, outing, member.pk, material=material()).status_code == 303


# --- Dues pulsacions -----------------------------------------------------------------------------


def test_the_second_press_says_it_is_done_and_an_old_summary_does_nothing(desk, outing):
    old = to_the_summary(desk, outing)
    seen = to_the_summary(desk, outing, first_name="Una altra")
    assert "ja no és a mitges" in text(desk.post(desk_url(outing, "resum"), old, follow=True))
    assert not Enrolment.objects.exists()
    for _press in range(2):
        done = desk.post(desk_url(outing, "resum"), seen, follow=True)
        assert "Inscripció feta." in text(done)
    assert Enrolment.objects.get().person.first_name == "Una altra"


class TestTwoPresses(CommittedDataTestCase):
    def test_two_presses_at_once_create_one_person_and_one_enrolment(self):
        manager = _committed_manager()
        outing = an_open_outing(manager, open_to_non_members=True)
        client = Client()
        client.force_login(manager)
        session = client.session
        session.update({AREA_SESSION_KEY: AREA_ADMIN, AUTH_AT_SESSION_KEY: time.time()})
        session.save()
        desk_post(client, outing, "", NEW, "?nou=1")
        desk_post(client, outing, "material", {})
        desk_post(client, outing, "opcions", {})
        page = client.get(desk_url(outing, "resum")).context
        seen = {"id": page["id"], "vist": page["seen"]}

        def press():
            other = Client()
            other.cookies = client.cookies.copy()
            return other.post(desk_url(outing, "resum"), seen).status_code

        assert run_together([press, press]) == [303, 303]
        assert Person.objects.filter(contact_email=EMAIL).count() == 1
        assert Enrolment.objects.count() == Charge.objects.count() == 1
        assert "Berta" not in repr(dict(client.session))
