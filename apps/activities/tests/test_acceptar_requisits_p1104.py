"""Acceptar els requisits que falten a un participant (R18-08; P-1104; RN-M02-65; AC30): el botó
«Accepta els requisits» de la llista de participants, el motiu obligatori, el registre d'activitat
i que només afecti aquella inscripció. Només dades inventades."""

import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import enrolment, privacy, requirement_acceptance
from apps.activities.models import DiverCertification, Enrolment
from apps.activities.permissions import AC30
from apps.core.models import AuditEntry, Person, Role
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import BEFORE_DEADLINE, a_member, an_open_outing

pytestmark = pytest.mark.django_db
REASON = "La sòcia ha fet un curs equivalent a un altre club (motiu inventat)."
BUTTON = "Accepta els requisits"


@pytest.fixture
def world(make_admin):  # noqa: F811
    manager = make_admin(Role.Code.COURSES_MANAGER)
    activity = an_open_outing(manager, min_age=16)  # sense data de naixement: «edat desconeguda»
    plain = an_open_outing(manager)  # sense requisits
    missing = a_member("Falta")
    fine = a_member("Compleix")
    for account, where in ((missing, activity), (fine, plain)):
        enrolment.enrol(
            where, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
        )
    return type(
        "World",
        (),
        {
            "manager": manager,
            "activity": activity,
            "plain": plain,
            "missing": Enrolment.objects.get(activity=activity),
            "fine": Enrolment.objects.get(activity=plain),
        },
    )


def accept_url(row):
    return reverse("administration:activity_accept_requirements", args=[row.activity_id, row.pk])


def participants_url(activity):
    return reverse("administration:activity_participants", args=[activity.pk])


def page(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return html.unescape(response.content.decode())


# --- El permís AC30 --------------------------------------------------------------------------


def test_ac30_is_editable_and_starts_with_the_courses_manager_and_the_administrator():
    permission = CATALOG[AC30]
    assert permission.ref == "AC30" and not permission.protected
    assert dict(permission.initial) == {
        Role.Code.COURSES_MANAGER: "all",
        Role.Code.ADMINISTRATOR: "all",
    }


# --- El servei -------------------------------------------------------------------------------


def test_accepting_keeps_who_when_and_why_and_logs_it_with_what_was_missing(world):
    row = requirement_acceptance.accept(world.missing, by=world.manager, reason=f"  {REASON} ")
    row.refresh_from_db()
    assert row.requirements_accepted_by == world.manager
    assert row.requirements_accepted_reason == REASON
    assert abs((timezone.now() - row.requirements_accepted_at).total_seconds()) < 60
    (entry,) = AuditEntry.objects.filter(action=requirement_acceptance.ACCEPTED)
    assert entry.reason == REASON and entry.target_id == str(row.pk)
    assert entry.actor_account_id == world.manager.pk
    assert "Edat mínima: 16 anys" in entry.details["missing"]
    assert entry.details["activity"] == world.activity.pk


def test_it_only_touches_that_enrolment_and_none_of_the_persons_data(world):
    person = world.missing.person
    before = (
        Person.objects.filter(pk=person.pk).values().get(),
        Enrolment.objects.filter(pk=world.missing.pk)
        .values("status", "price_cents", "price_kind", "requirements_warning", "charge_id")
        .get(),
        DiverCertification.objects.filter(person=person).count(),
        Enrolment.objects.get(pk=world.fine.pk).requirements_accepted_at,
    )
    requirement_acceptance.accept(world.missing, by=world.manager, reason=REASON)
    after = (
        Person.objects.filter(pk=person.pk).values().get(),
        Enrolment.objects.filter(pk=world.missing.pk)
        .values("status", "price_cents", "price_kind", "requirements_warning", "charge_id")
        .get(),
        DiverCertification.objects.filter(person=person).count(),
        Enrolment.objects.get(pk=world.fine.pk).requirements_accepted_at,
    )
    assert before == after
    assert Enrolment.objects.filter(requirements_accepted_at__isnull=False).count() == 1


@pytest.mark.parametrize("reason", ["", "   ", None, "curt", "x" * 501])
def test_the_reason_is_mandatory_reasonable_and_bounded(world, reason):
    with pytest.raises(ValidationError):
        requirement_acceptance.accept(world.missing, by=world.manager, reason=reason)
    world.missing.refresh_from_db()
    assert world.missing.requirements_accepted_at is None
    assert not AuditEntry.objects.filter(action=requirement_acceptance.ACCEPTED).exists()


def test_it_refuses_what_has_nothing_to_accept_or_was_already_accepted_or_has_ended(world):
    with pytest.raises(ValidationError):  # compleix els requisits: res a acceptar
        requirement_acceptance.accept(world.fine, by=world.manager, reason=REASON)
    requirement_acceptance.accept(world.missing, by=world.manager, reason=REASON)
    with pytest.raises(ValidationError):  # no es torna a acceptar amb un altre motiu
        requirement_acceptance.accept(world.missing, by=world.manager, reason=REASON + " Bis.")
    Enrolment.objects.filter(pk=world.missing.pk).update(
        requirements_accepted_at=None, requirements_accepted_by=None,
        requirements_accepted_reason="", status=Enrolment.Status.EXPIRED,
    )  # fmt: skip
    with pytest.raises(ValidationError):  # una inscripció caducada ja no és vigent
        requirement_acceptance.accept(world.missing, by=world.manager, reason=REASON)
    assert AuditEntry.objects.filter(action=requirement_acceptance.ACCEPTED).count() == 1


@pytest.mark.parametrize("role", [Role.Code.SECRETARY, Role.Code.TREASURER, Role.Code.PRESIDENT])
def test_the_service_needs_ac30(world, make_admin, role):  # noqa: F811
    with pytest.raises(Http404):
        requirement_acceptance.accept(world.missing, by=make_admin(role), reason=REASON)
    with pytest.raises(Http404):  # un compte personal no té mai permisos de rol
        requirement_acceptance.accept(world.missing, by=a_member("Altra"), reason=REASON)
    world.missing.refresh_from_db()
    assert world.missing.requirements_accepted_at is None


# --- La llista de participants i la pantalla ----------------------------------------------------


def test_the_button_is_only_on_the_row_that_misses_a_requirement(login_as, world):
    client = login_as(world.manager, AREA_ADMIN)
    body = page(client, participants_url(world.activity))
    assert BUTTON in body and accept_url(world.missing) in body
    assert BUTTON not in page(client, participants_url(world.plain))  # compleix: sense botó


def test_the_button_and_the_screen_need_ac30(login_as, make_admin, world):  # noqa: F811
    for role in (Role.Code.TREASURER, Role.Code.PRESIDENT, Role.Code.BOARD):
        client = login_as(make_admin(role), AREA_ADMIN)
        url = participants_url(world.activity)
        if client.get(url).status_code == 200:  # veu la llista (AC20), però no el botó
            assert BUTTON not in page(client, url)
        assert client.get(accept_url(world.missing)).status_code == 404
        assert client.post(accept_url(world.missing), {"motiu": REASON}).status_code == 404
    world.missing.refresh_from_db()
    assert world.missing.requirements_accepted_at is None


def test_the_manager_accepts_from_the_screen_and_the_list_says_who_and_when(login_as, world):
    client = login_as(world.manager, AREA_ADMIN)
    screen = page(client, accept_url(world.missing))
    assert "Falta Prova" in screen and "Edat mínima: 16 anys" in screen
    assert "dades de salut" in screen  # l'avís d'ajuda dels camps de text lliure
    response = client.post(accept_url(world.missing), {"motiu": REASON})
    assert response.status_code == 303 and response["Location"] == participants_url(world.activity)
    body = page(client, participants_url(world.activity))
    today = timezone.localdate().strftime("%d/%m/%Y")
    person = world.manager.person
    who = f"{person.first_name} {person.last_name}".strip()
    assert f"Requisits acceptats per {who}, {today}." in body
    assert accept_url(world.missing) not in body  # ja acceptats: el botó desapareix
    csv = client.post(participants_url(world.activity)).content.decode("utf-8-sig")
    assert "Requisits acceptats per" in csv


def test_without_a_reason_the_screen_asks_for_it_and_saves_nothing(login_as, world):
    client = login_as(world.manager, AREA_ADMIN)
    response = client.post(accept_url(world.missing), {"motiu": "   "})
    assert response.status_code == 200
    assert "Cal explicar el motiu" in html.unescape(response.content.decode())
    world.missing.refresh_from_db()
    assert world.missing.requirements_accepted_at is None


def test_an_enrolment_of_another_activity_or_with_nothing_to_accept(login_as, world):
    client = login_as(world.manager, AREA_ADMIN)
    wrong = reverse(
        "administration:activity_accept_requirements", args=[world.plain.pk, world.missing.pk]
    )
    assert client.get(wrong).status_code == 404 and client.post(wrong).status_code == 404
    response = client.get(accept_url(world.fine))  # compleix: torna a la llista amb un avís
    assert response.status_code == 303
    assert client.post(accept_url(world.fine), {"motiu": REASON}).status_code == 200  # error


# --- RGPD ------------------------------------------------------------------------------------


def test_anonymising_the_person_neutralises_the_free_text_reason(world):
    requirement_acceptance.accept(world.missing, by=world.manager, reason=REASON)
    person = world.missing.person
    assert REASON in str(privacy.export(person))
    privacy.anonymise(person, by=world.manager)
    world.missing.refresh_from_db()
    assert world.missing.requirements_accepted_reason == "Esborrat RGPD de la persona."
    assert world.missing.requirements_accepted_by == world.manager  # qui ho va fer es queda
