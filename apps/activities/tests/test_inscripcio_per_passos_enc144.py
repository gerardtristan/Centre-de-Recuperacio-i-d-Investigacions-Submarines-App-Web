"""ENC-144 (decisió 134; RN-M02-11 i RN-M02-35): la inscripció presencial, per passos. Els errors de
cada persona són a `test_guest_enrolment_views`, `test_inscripcio_persona_existent_enc013` i
`test_convidats_menors_enc025`. Només dades inventades."""

import dataclasses
import datetime
import html
import time

import pytest
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from procrastinate.contrib.django.models import ProcrastinateJob

from apps.accounts.security import AREA_ADMIN
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.accounts.tasks import forget_expired_sessions
from apps.activities import enrolment, guests
from apps.activities.models import Activity, Enrolment, OutingType
from apps.activities.permissions import AC5
from apps.core import permissions as core_permissions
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

from .helpers import a_member, an_open_outing, at_the_desk, desk_url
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
        kind="privacy", version=1, defaults={"content": "Política inventada."}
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
            outing_type=OutingType.objects.get(name="Immersió"), quantity_per_participant=1,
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
    first = desk_url(activity) + ("" if person else "?nou=1")
    assert client.post(first, {"persona": person} if person else {**NEW, **data}).status_code == 303
    assert client.post(desk_url(activity, "material"), material()).status_code == 303
    assert client.post(desk_url(activity, "opcions"), {}).status_code == 303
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
    desk.post(desk_url(outing) + "?nou=1", {**NEW, "first_name": "Berta Maria"})
    page = desk.get(desk_url(outing, "resum"))
    assert page.context["name"].startswith("Berta Maria") and len(page.context["material"]) == 3


def test_another_person_does_not_keep_the_material_of_the_previous_one(desk, outing):
    to_the_summary(desk, outing, a_member("Primera", account=False).pk)
    desk.post(desk_url(outing), {"persona": a_member("Segona", account=False).pk})
    assert desk.get(desk_url(outing, "resum"))["Location"] == desk_url(outing, "material")
    rows = desk.get(desk_url(outing, "material")).context["material"]["obligatori"]
    assert not any(row["tria"] for row in rows)


# --- 3. Res no es desa fins a «Confirma la inscripció» -------------------------------------------


def test_3_nothing_is_saved_before_confirming_and_no_data_is_in_an_address(desk, outing):
    before = counts()
    first = desk.post(desk_url(outing) + "?nou=1", NEW)
    assert first["Location"] == desk_url(outing, "material")
    second = desk.post(desk_url(outing, "material"), material())
    assert second["Location"] == desk_url(outing, "opcions")
    assert desk.post(desk_url(outing, "opcions"), {})["Location"] == desk_url(outing, "resum")
    page = text(desk.get(desk_url(outing, "resum")))
    assert "Confirma la inscripció" in page and "01/12/2026" in page
    assert "Berta" not in page[: page.index("</title>")]
    assert counts() == before
    desk.post(desk_url(outing), {"descarta": "1"})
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
    desk.post(desk_url(outing), {"persona": a_member(account=False).pk})
    page = desk.post(desk_url(outing, "material"), material(**{"size_{Jaquet}": ""}))
    rows = {row["nom"]: row["error"] for row in page.context["material"]["obligatori"]}
    assert rows == {"Jaquet": "Escriu la talla.", "Ampolla": "", "Ploms": ""}
    page = desk.post(desk_url(outing, "material"), {})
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


# --- 6. AC5 amb «les seves activitats» -----------------------------------------------------------


def test_6_with_ac5_for_own_activities_only_those(
    login_as, manager, make_admin, monkeypatch  # noqa: F811
):  # fmt: skip
    # El catàleg encara no deixa donar AC5 amb aquest abast: la prova l'hi afegeix.
    own_too = dataclasses.replace(CATALOG[AC5], allowed_scopes=(SCOPE_ALL, SCOPE_OWN_ACTIVITIES))
    monkeypatch.setattr(core_permissions, "CATALOG", {**CATALOG, AC5: own_too})
    helper = make_admin(Role.Code.COURSES_MANAGER)
    own = an_open_outing(manager, open_to_non_members=True, responsible=helper.person)
    other = an_open_outing(manager, open_to_non_members=True)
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
    data = {**NEW, "birth_date": datetime.date(1990, 5, 1),
            "privacy_signed_on": datetime.date(2026, 12, 1)}  # fmt: skip
    with pytest.raises(Http404):
        guests.enrol_guest(other, data, by=helper)
    assert at_the_desk(client, own, **NEW).status_code == 303
    assert Enrolment.objects.get().activity == own


# --- Consentiments: només signats en paper, amb la data ------------------------------------------


def test_the_privacy_policy_is_recorded_as_signed_on_paper(desk, manager, outing):
    at_the_desk(desk, outing, material=material(), **NEW)
    consent = Consent.objects.get(person__contact_email=EMAIL)
    assert (consent.channel, consent.recorded_by) == (Consent.Channel.IN_PERSON, manager)
    entry = AuditEntry.objects.get(action="consents.granted", target_id=str(consent.person_id))
    assert entry.details["signed_on_paper"] == "2026-12-01"


@pytest.mark.parametrize("day", ["", "2999-01-01"])
def test_without_the_signed_paper_nobody_new_is_enrolled(desk, manager, outing, day):
    page = desk.post(desk_url(outing) + "?nou=1", {**NEW, "privacy_signed_on": day})
    assert page.context["form"].errors["privacy_signed_on"]
    data = {**NEW, "birth_date": datetime.date(1990, 5, 1), "accept_privacy": True}
    data["privacy_signed_on"] = datetime.date.fromisoformat(day) if day else None
    with pytest.raises(ValidationError, match="signat en paper"):
        guests.enrol_guest(outing, data, by=manager)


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
        client.post(desk_url(outing) + "?nou=1", NEW)
        client.post(desk_url(outing, "material"), {})
        client.post(desk_url(outing, "opcions"), {})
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
