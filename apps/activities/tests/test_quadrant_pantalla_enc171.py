# ruff: noqa: F811
"""ENC-171 (b) (decisió 134; RN-M02-74): la pantalla del quadrant. Només dades inventades."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import InstructorAvailability
from apps.core.models import AuditEntry, Notice, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .test_attendance import manager  # noqa: F401 (fixture)
from .test_calendari_enc165 import course, lesson, pool, staff  # noqa: F401 (fixtures)
from .test_disponibilitat_enc171 import account_of
from .test_quadrant_enc171 import a_big_week, one, ready  # noqa: F401 (fixture)
from .test_reassignar_enc165 import data, teacher, teachers

pytestmark = pytest.mark.django_db
R = Role.Code
URL = f"{reverse('administration:instructor_roster')}?data=2027-06-16"
PROPOSE = f"{URL}&proposa=1"


def test_the_screen_proposes_says_why_and_saves_nothing(staff, manager, pool, one):
    ready("Laia"), teacher("Oriol")
    late = lesson(course(manager, "Curs B"), pool, (10, 12))
    before = AuditEntry.objects.count()
    page = main_of(staff.get(URL).content.decode())
    assert "2 sessions sense instructor" in page and "Proposada" not in page
    assert "Confirma els canvis</button>" not in page and "No ho ha dit" in page
    page = main_of(staff.get(PROPOSE).content.decode())
    assert "Proposada" in page and "proposta sense desar" in page
    assert page.count("Confirma els canvis</button>") == 1 and "En falta 1 per cobrir" in page
    assert "No han dit si poden:</strong> Oriol Prova." in page
    assert "Fan una altra sessió a la mateixa hora:</strong> Laia Prova." in page
    assert not teachers(one) and not teachers(late)
    assert AuditEntry.objects.count() == before and not Notice.objects.exists()


def test_confirm_from_the_screen(staff, manager, pool, one):
    laia, oriol = ready("Laia"), ready("Oriol")
    other = lesson(course(manager, "Curs B"), pool, (10, 12))
    sent = data((one, laia), (other, oriol))
    InstructorAvailability.objects.filter(person=oriol).update(can=False)
    page = staff.post(URL, sent, follow=True).content.decode()
    assert 'role="alert"' in page and "ja no pot donar «Curs B" in page
    assert not teachers(one) and not Notice.objects.exists()
    InstructorAvailability.objects.filter(person=oriol).update(can=True)
    for _click in range(2):  # el segon no torna a fer res
        response = staff.post(URL, sent)
        assert (response.status_code, response["Location"]) == (303, URL.replace("-16", "-14"))
    assert teachers(one) == {"Laia"} and teachers(other) == {"Oriol"}
    assert Notice.objects.count() == 2


def test_only_who_manages_activities(login_as, client, make_admin, one):
    laia = ready("Laia")
    assert client.get(URL).status_code == 302
    people = [laia] + [make_admin(role).person for role in (R.SECRETARY, R.BOARD)]
    for person in people:
        other = login_as(account_of(person), AREA_ADMIN)
        assert other.get(URL).status_code == other.post(URL, data((one, laia))).status_code == 404
    admin = login_as(make_admin(R.ADMINISTRATOR), AREA_ADMIN)
    assert admin.get(URL).status_code == 200
    RolePermission.objects.filter(permission_code="activities.manage").update(scope="read")
    assert admin.get(PROPOSE).status_code == 404 and not teachers(one)


def test_the_queries_do_not_grow_with_the_rows(staff, manager, pool):
    def queries():
        with CaptureQueriesContext(connection) as seen:
            assert staff.get(PROPOSE).status_code == 200
        return len(seen)

    a_big_week(manager, pool, 2, 3)
    queries()  # el que només es llegeix un cop
    few = queries()
    a_big_week(manager, pool, 6, 12, first=2)
    assert queries() == few
