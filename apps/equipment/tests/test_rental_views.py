"""ENC-006 (d): llista de lloguer per centre, amb el CSV i la impressió (T-M03-10; RN-M03-18;
CA-M03-07; MT9 per objecte). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import cancellation
from apps.activities.models import Activity
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core.models import Charge, Role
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


def test_ca_m03_22_a_cancelled_activity_with_a_sent_list_says_tell_the_centre(
    login_as,
    rented,
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    """ENC-032 (RN-M03-22, L-M03-05): surt a la llista de lloguer i a «Material dels
    participants», i cap participant rep cap càrrec nou."""
    activity, centre, _row = rented
    other = outing(manager)
    other_row = assignments.assign_rented(enrolled(other, "B"), kind("Jaquet"), centre, by=keeper)
    Activity.objects.filter(pk__in=[activity.pk, other.pk]).update(status="open")
    client = login_as(keeper, AREA_ADMIN)
    for each in (activity, other):
        each.refresh_from_db()
        client.post(page(each), {"genera": centre.pk})
    client.post(page(activity), {"enviada": RentalList.objects.get(activity=activity).pk})
    assert "Avisa el centre" not in main_of(client.get(page(activity)).content.decode())
    charges = Charge.objects.count()
    for each in (activity, other):
        cancellation.cancel_activity(each, by=manager, reason="Mala mar inventada")
    assert Charge.objects.count() == charges
    other_row.refresh_from_db()
    assert other_row.status == "cancelled"
    html = main_of(client.get(page(activity)).content.decode())
    assert "Avisa el centre" in html and "Centre inventat" in html
    # La de l'altra no s'ha enviat mai: no hi ha ningú per avisar.
    assert "Avisa el centre" not in main_of(client.get(page(other)).content.decode())
    listing = reverse("administration:equipment_assignments")
    html = main_of(client.get(listing).content.decode())
    material = "administration:equipment_activity_assignments"
    assert reverse(material, args=[activity.pk]) in html and "Avisa el centre" in html
    assert reverse(material, args=[other.pk]) not in html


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
