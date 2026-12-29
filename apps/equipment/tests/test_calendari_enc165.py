# ruff: noqa: F811
"""ENC-165 (a): el material al calendari de l'administració. El xoc és el d'una peça que, en canviar
les dates, ja era d'algú altre (RN-M03-02). Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities.tests.helpers import a_course
from apps.activities.tests.test_attendance import a_session, enrolled, opened
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, calendar
from apps.equipment.models import EquipmentAssignment

from .test_assignments import JUNE, jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_date_change_enc095 import DAY, JULY, redate

pytestmark = pytest.mark.django_db
WEEK = f"{reverse('administration:activity_calendar')}?data=2027-06-14"
ONE_DAY = f"{reverse('administration:activity_calendar_day')}?data="


def page(client, url):
    return main_of(client.get(url).content.decode())


def stuck(manager, keeper):
    """La jaqueta és d'una sortida del juny; una altra, que també la té, s'hi mou."""
    item = jacket(keeper)
    here, moved = outing(manager), outing(manager, JULY)
    first = assignments.assign_club(enrolled(here), item, by=keeper)
    second = assignments.assign_club(enrolled(moved, "B"), item, by=keeper)
    redate(moved, manager, JUNE + DAY)  # 15 i 16
    return item, first, second


def test_a_piece_wanted_in_two_places_is_a_clash(login_as, manager, keeper):
    item, first, second = stuck(manager, keeper)
    (clash,) = calendar.clashes(manager, JUNE, JUNE + 6 * DAY)
    assert (clash.first, clash.last) == (JUNE + DAY, JUNE + DAY)
    assert {side[0].pk for side in clash.sides} == {first.activity_id, second.activity_id}
    assert calendar.clashes(manager, JUNE, JUNE) == []  # el 14 encara no

    html = page(login_as(manager, AREA_ADMIN), WEEK)
    assert "1 xoc" in html and f"Jaquet {item.code}" in html and "Material · 15/06" in html
    day = page(login_as(manager, AREA_ADMIN), f"{ONE_DAY}2027-06-15")
    assert day.count(f"Jaquet {item.code} també és per a «") == 2

    EquipmentAssignment.objects.filter(pk=first.pk).update(status="cancelled")
    assert calendar.clashes(manager, JUNE, JUNE + 6 * DAY) == []


def test_the_clash_of_a_piece_needs_the_material_permission(login_as, manager, keeper):
    """Com `day_material`: amb AC7 i sense MT7, cap xoc de peces, ni al recompte."""
    item, *_rows = stuck(manager, keeper)
    staff = login_as(manager, AREA_ADMIN)
    urls = (WEEK, f"{ONE_DAY}2027-06-15")
    assert all(
        item.code in page(staff, url) and "i de material" in page(staff, url) for url in urls
    )
    RolePermission.objects.filter(permission_code="equipment.participants.view").delete()
    assert calendar.clashes(manager, JUNE, JUNE + 6 * DAY) is None
    for url in urls:
        html = page(staff, url)
        assert item.code not in html and "Xoc" not in html and "xocs-titol" not in html
        assert "Tots els cursos i activitats" in html and "material" not in html


def test_a_delivered_piece_that_keeps_its_days_is_a_clash_too(manager, keeper):
    item, first, second = stuck(manager, keeper)
    assert not EquipmentAssignment.objects.get(pk=second.pk).period.lower  # sense dies
    given = timezone.make_aware(datetime.datetime.combine(JUNE, datetime.time(9)))
    EquipmentAssignment.objects.filter(pk=first.pk).update(status="delivered", delivered_at=given)
    assert len(calendar.clashes(manager, JUNE, JUNE + 6 * DAY)) == 1


def test_what_goes_out_and_comes_back(login_as, manager, keeper):
    activity = outing(manager)  # 14 i 15 de juny
    for name in ("A", "B"):
        assignments.assign_club(enrolled(activity, name), jacket(keeper), by=keeper)
    assignments.assign_own(enrolled(activity, "Propi"), kind("Aletes"), by=keeper)
    row = [{"nom": "Jaquet × 2", "per": activity.title}]
    assert calendar.day_material(manager, JUNE) == {"surt": row, "torna": []}
    assert calendar.day_material(manager, JUNE + DAY) == {"surt": [], "torna": row}
    assert "Jaquet × 2" in page(login_as(manager, AREA_ADMIN), f"{ONE_DAY}2027-06-14")


def test_the_teacher_only_sees_the_material_of_their_activities(
    login_as, manager, keeper, make_admin
):
    teacher = make_admin(Role.Code.INSTRUCTOR)
    mine = opened(a_course(manager, title="Curs meu", starts_on=JUNE, ends_on=JUNE))
    a_session(manager, mine, JUNE, teacher.person)
    assignments.assign_club(enrolled(mine), jacket(keeper), by=keeper)
    stuck(manager, keeper)
    material = calendar.day_material(teacher, JUNE)
    assert [row["per"] for row in material["surt"]] == ["Curs meu"]
    html = page(login_as(teacher, AREA_ADMIN), WEEK)
    assert "Curs meu" in html and "Jaquet" not in html and "xocs-titol" not in html
    assert calendar.day_material(make_admin(Role.Code.SECRETARY), JUNE) is None
