"""Canviar el ple dret i l'edat mínima d'un tipus amb socis (T-M01-58; P-375, decisió 115): pas
de confirmació amb el resum dels afectats (només recomptes), nota obligatòria i registre; cap
soci no es reescriu. El ple dret no canvia amb un canvi de tipus en curs (P-950). Només dades
inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.core.models import AuditEntry, Person
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import types
from apps.members.fee_rules import local_today
from apps.members.models import Member, MemberRequest, MembershipType
from apps.members.tests.test_member_requests import make_member
from apps.members.tests.test_roster import admin_client

pytestmark = pytest.mark.django_db

EDIT = "administration:membership_type_edit"
FULL = {"name": "Ple dret", "full_rights": "on", "min_age": "14", "active": "on"}
CONFIRM = {"step": "confirm", "reason": "Acord de la junta (inventat)", "reviewed": "on"}


def full():
    return MembershipType.objects.get(code="full")


def aged(member, years):
    birth = local_today() - datetime.timedelta(days=round(years * 365.25))
    Person.objects.filter(pk=member.person_id).update(birth_date=birth)


def post(client, data):
    return client.post(reverse(EDIT, args=[full().pk]), data)


def test_without_members_the_rules_change_without_confirmation(make_admin):  # noqa: F811
    response = post(admin_client(make_admin("administrator")), {**FULL, "min_age": "16"})
    assert response.status_code == 302 and full().min_age == 16
    assert AuditEntry.objects.get(action=types.CHANGED).reason == ""


def test_with_members_the_change_asks_for_confirmation_and_saves_nothing(make_admin):  # noqa: F811
    make_member(type_code="full")
    response = post(admin_client(make_admin("administrator")), {**FULL, "min_age": "16"})
    html = response.content.decode()
    assert response.status_code == 200 and "Revisa el canvi" in html
    assert 'name="reason"' in html and 'name="reviewed"' in html
    assert full().min_age == 14 and not AuditEntry.objects.filter(action=types.CHANGED).exists()


@pytest.mark.parametrize("missing", ["reason", "reviewed"])
def test_without_note_or_explicit_confirmation_nothing_is_saved(make_admin, missing):  # noqa: F811
    make_member(type_code="full")
    data = {**FULL, "min_age": "16", **CONFIRM, missing: ""}
    response = post(admin_client(make_admin("administrator")), data)
    assert response.status_code == 200 and "Revisa el canvi" in response.content.decode()
    assert full().min_age == 14


def test_the_service_asks_for_the_note_too(make_admin):  # noqa: F811
    make_member(type_code="full")
    with pytest.raises(ValidationError):
        types.update(
            full(), name="Ple dret", full_rights=True, min_age=16, active=True, reason="  ",
            by=make_admin("administrator"),
        )  # fmt: skip
    assert full().min_age == 14


def test_with_the_note_it_is_saved_and_logged_without_touching_members(make_admin):  # noqa: F811
    member = make_member(type_code="full")
    admin = make_admin("administrator")
    response = post(admin_client(admin), {**FULL, "min_age": "16", **CONFIRM})
    assert response.status_code == 302 and full().min_age == 16
    entry = AuditEntry.objects.get(action=types.CHANGED)
    assert (entry.field, entry.old_value, entry.new_value) == ("min_age", 14, 16)
    assert entry.reason == CONFIRM["reason"] and entry.actor_account == admin
    member.refresh_from_db()
    assert (member.type, member.status) == (full(), Member.Status.ACTIVE)


def test_the_summary_counts_by_status_and_age_without_personal_data(make_admin):  # noqa: F811
    for first, status, years in (
        ("Anna", "active", 15),
        ("Berta", "active", 30),
        ("Carla", "pending", 15.5),
        ("Dora", "unpaid", None),
        ("Eva", "left", 15),  # de baixa: no compta
    ):
        member = make_member(first, type_code="full", status=status)
        if years:
            aged(member, years)
    response = post(admin_client(make_admin("administrator")), {**FULL, "min_age": "16"})
    html = response.content.decode()
    impact = response.context["impact"]
    assert impact["by_status"] == [("Pendent", 1), ("Actiu", 2), ("Impagat", 1)]
    assert (impact["under_min_age"], impact["no_birth_date"], impact["total"]) == (2, 1, 4)
    assert "2 socis tenen avui menys de 16 anys" in html
    assert "1 soci no té la data de naixement" in html
    for personal in ("Anna", "Berta", "Prova", "example.org"):
        assert personal not in html


def test_losing_full_rights_is_summarised(make_admin):  # noqa: F811
    MembershipType.objects.create(
        code="ple-dret-2", name="Ple dret 2", annual_fee_cents=9000, full_rights=True, min_age=14
    )  # sempre en queda un de ple dret actiu
    make_member(type_code="full")
    response = post(admin_client(make_admin("administrator")), {**FULL, "full_rights": ""})
    assert response.context["impact"]["loses_full_rights"]
    assert "1 soci deixarà de ser de ple dret" in response.content.decode()
    post(admin_client(make_admin("treasurer")), {**FULL, "full_rights": "", **CONFIRM})
    assert not full().full_rights


def test_full_rights_do_not_change_with_a_type_change_in_flight(make_admin):  # noqa: F811
    # P-950: un pas a simpatitzant pendent llegeix el ple dret dels dos tipus.
    MembershipType.objects.create(
        code="ple-dret-2", name="Ple dret 2", annual_fee_cents=9000, full_rights=True, min_age=14
    )
    member = make_member(type_code="full")
    MemberRequest.objects.create(
        kind=MemberRequest.Kind.CHANGE_TYPE,
        person=member.person,
        member=member,
        requested_type=MembershipType.objects.get(code="supporter"),
        channel=MemberRequest.Channel.WEB,
    )
    admin = make_admin("administrator")
    rules = {"name": "Ple dret", "active": True, "reason": "Prova", "by": admin}
    with pytest.raises(ValidationError):
        types.update(full(), full_rights=False, min_age=14, **rules)
    types.update(full(), full_rights=True, min_age=16, **rules)  # l'edat mínima, sí
    assert (full().full_rights, full().min_age) == (True, 16)
