# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-029: els comptadors del 03 per a la cua de feina de l'Inici i els filtres de les llistes on
porten. Cada xifra és el nombre de files; sense el permís de la pantalla, 0. Dades inventades."""

import datetime

import pytest
from django.db.backends.postgresql.psycopg_any import DateRange
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover, reviews
from apps.equipment.models import EquipmentAssignment

from .test_assignments import jacket, keeper, manager, outing  # noqa: F401 (fixtures)
from .test_review_views import tank

pytestmark = pytest.mark.django_db
R = Role.Code
REVIEWS = reverse("administration:equipment_reviews") + "?estat=vencudes"
ASSIGNMENTS = reverse("administration:equipment_assignments") + "?estat=no-retornat"


def test_overdue_reviews_are_the_rows_of_the_filter(login_as, keeper, make_admin):
    client = login_as(keeper, AREA_ADMIN)
    assert reviews.overdue_count(keeper) == len(client.get(REVIEWS).context["due"]) == 0
    late, _soon = tank(keeper, -3), tank(keeper, 5)
    assert list(client.get(REVIEWS).context["due"]) == [late]
    assert reviews.overdue_count(keeper) == 1
    assert reviews.overdue_count(make_admin(R.SECRETARY)) == 0


def lend(activity, keeper, name, days_ago):
    row = assignments.assign_club(enrolled(activity, name), jacket(keeper), by=keeper)
    handover.deliver(row, by=keeper)
    last = timezone.localdate() - datetime.timedelta(days=days_ago)
    EquipmentAssignment.objects.filter(pk=row.pk).update(period=DateRange(last, last, "[]"))
    return row


def test_activities_with_unreturned_material_are_the_rows_of_the_filter(
    login_as, manager, keeper, make_admin
):
    client = login_as(keeper, AREA_ADMIN)
    assert handover.unreturned_count(keeper) == len(client.get(ASSIGNMENTS).context["activities"])
    activity = outing(manager)
    first, second = lend(activity, keeper, "Ada", 30), lend(activity, keeper, "Bru", 30)
    lend(outing(manager), keeper, "Cir", 1)  # encara dins els dies de l'ajust (VC-29)
    assert client.get(ASSIGNMENTS).context["activities"] == [activity]  # una fila, dues peces
    assert handover.unreturned_count(keeper) == 1
    # Un instructor, només les de les seves sessions (MT7 per objecte), i sense MT7, res.
    teacher = make_admin(R.INSTRUCTOR)
    assert handover.unreturned_count(teacher) == 0
    a_session(manager, activity, timezone.localdate(), teacher.person)
    assert handover.unreturned_count(teacher) == 1
    assert handover.unreturned_count(make_admin(R.SECRETARY)) == 0
    for row in (first, second):
        row.refresh_from_db()
        handover.give_back(row, by=keeper)
    assert handover.unreturned_count(keeper) == 0
