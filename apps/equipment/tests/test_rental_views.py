"""ENC-006 (d): llista de lloguer per centre, amb el CSV i la impressió (T-M03-10; RN-M03-18;
CA-M03-07; MT9 per objecte). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments
from apps.equipment.models import DiveCentre, RentalList

from .test_assignments import (  # noqa: F401 (fixtures)
    JUNE,
    keeper,
    kind,
    manager,
    outing,
    rented_jacket,
)

pytestmark = pytest.mark.django_db
R = Role.Code


def page(activity):
    return reverse("administration:equipment_rental_list", args=[activity.pk])


@pytest.fixture
def rented(manager, keeper):  # noqa: F811
    centre = DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)
    activity = outing(manager)
    row = assignments.assign_rented(enrolled(activity, "Ana"), kind("Jaquet"), centre, by=keeper)
    return activity, centre, row


def test_generate_print_csv_and_mark_sent(login_as, rented, keeper):  # noqa: F811
    activity, centre, row = rented
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(page(activity)).content.decode())
    assert "Centre inventat" in html and "Genera la llista" in html
    assert not RentalList.objects.exists()  # veure la pàgina no genera res
    html = main_of(client.post(page(activity), {"genera": centre.pk}).content.decode())
    reference = f"{row.enrolment_id}-AP"  # número d'inscripció i inicials, mai el nom
    assert "Jaquet" in html and reference in html and "Ana" not in html
    assert "Imprimeix" in html and "Descarrega el CSV" in html
    csv = client.post(page(activity), {"csv": centre.pk})
    assert csv["Content-Type"].startswith("text/csv")
    assert f"Jaquet;;1;{reference}" in csv.content.decode("utf-8-sig")
    assert RentalList.objects.count() == 2  # cada llista generada queda apuntada
    latest = RentalList.objects.order_by("-pk").first()
    assert client.post(page(activity), {"enviada": latest.pk}).status_code == 303
    latest.refresh_from_db()
    assert latest.sent_by == keeper
    # Una altra vegada, no: ho diu.
    response = client.post(page(activity), {"enviada": latest.pk}, follow=True)
    assert "ja és enviada" in response.content.decode()


def test_the_instructor_only_his_activities(login_as, rented, manager, make_admin):  # noqa: F811
    activity, centre, _row = rented
    teacher = make_admin(R.INSTRUCTOR)
    client = login_as(teacher, AREA_ADMIN)
    assert client.get(page(activity)).status_code == 404
    assert client.post(page(activity), {"genera": centre.pk}).status_code == 404
    a_session(manager, activity, JUNE, teacher.person)
    assert client.post(page(activity), {"genera": centre.pk}).status_code == 200


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD])
def test_without_mt9_not_found(login_as, rented, make_admin, role):  # noqa: F811
    activity, centre, _row = rented
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(page(activity)).status_code == 404
    assert client.post(page(activity), {"csv": centre.pk}).status_code == 404
    assert not RentalList.objects.exists()
