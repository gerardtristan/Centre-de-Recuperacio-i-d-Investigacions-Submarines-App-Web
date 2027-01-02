# ruff: noqa: F811
"""ENC-123 (P-1275 B, decisió 135): «Activitats» i «Pagaments» a la fitxa del soci. Les inscripcions
cancel·lades i caducades hi surten amb l'estat i sense el motiu (P-1276 B, decisió 137).

Cada secció, amb el permís de la pantalla on la dada ja es veia: AC7 i AC8, amb el seu abast, i B6;
a la línia plegada, al recompte, a les files i al fragment. Dades inventades."""

import datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.activities.models import Activity, Enrolment, Session
from apps.activities.reports import participants_table
from apps.activities.tests.helpers import a_place, outing_data
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_fitxa_carrega_mes_enc123 import fragment
from apps.members.tests.test_fitxa_seccions_enc123 import detail, part, shown, summary
from apps.members.tests.test_route_permissions import a_member, client_for
from apps.payments import attempts
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_payments_list import (
    MANAGEMENT_ROLES,
    SYSTEM,
    WITH_B6,
    fee,
    in_progress,
)

pytestmark = pytest.mark.django_db
D = datetime.date
R = Role.Code
E = Enrolment.Status
S = PaymentAttempt.Status
P4, AC7, AC8 = "members.list", "activities.manage", "activities.participants.view"
WITH_ACTIVITIES = {R.COURSES_MANAGER, R.TREASURER, R.ADMINISTRATOR, R.PRESIDENT}
PRIVATE = "Motiu privat inventat"


@pytest.fixture
def place(make_admin):
    return a_place(make_admin(R.ADMINISTRATOR), prices=None)


def enrol(member, place, title, day, status=E.CONFIRMED):
    activity = Activity.objects.create(
        **outing_data(place, title=title, starts_on=day, ends_on=day, status=Activity.Status.OPEN)
    )
    return Enrolment.objects.create(
        activity=activity, person=member.person, status=status, channel="account",
        price_kind="member", price_cents=4500, created_at=timezone.now(),
        requirements_warning=PRIVATE, cancelled_reason=PRIVATE if status in Enrolment.ENDED else "",
    )  # fmt: skip


@pytest.fixture
def member(place):
    """Quatre inscripcions, dues de les quals acabades, i dos intents del mateix càrrec."""
    member = a_member("Teresa")
    enrol(member, place, "Sortida antiga", D(2025, 5, 3))
    enrol(member, place, "Sortida nova", D(2027, 5, 3), E.PENDING_PAYMENT)
    enrol(member, place, "Sortida deixada", D(2027, 6, 3), E.CANCELLED)
    enrol(member, place, "Sortida caducada", D(2027, 7, 3), E.EXPIRED)
    charge = fee(member.person, "Càrrec inventat", 4500)
    failed = in_progress(charge)
    attempts.transition(failed, S.FAILED, by=SYSTEM)
    in_progress(charge, PaymentAttempt.Method.BIZUM)
    return member


def grant(role, code, scope="all"):
    RolePermission.objects.update_or_create(
        role=Role.objects.get(code=role), permission_code=code, defaults={"scope": scope}
    )


def revoke(code):
    RolePermission.objects.filter(permission_code=code).delete()


def get(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.content.decode()


def has(client, member, key, *texts):
    """La secció surt sencera (línia, files i fragment) o no en surt res enlloc."""
    page, rows = get(client, detail(member, f"?obre={key}")), client.get(fragment(member, key))
    there = f'id="{key}' in page
    assert rows.status_code == (200 if there else 404)
    assert all((text in page) is there for text in texts)
    return there


# --- Permisos -----------------------------------------------------------------------------------


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_each_role_only_gets_what_it_already_sees(make_admin, member, role):
    """Amb P4 a tots els rols: la secció depèn del seu permís, no d'obrir la fitxa."""
    grant(role, P4)
    client = client_for(make_admin(role))
    assert has(client, member, "activitats", "Sortida nova") is (role in WITH_ACTIVITIES)
    assert has(client, member, "pagaments", "Bizum") is (role in WITH_B6)


def test_the_initial_matrix_opens_them_to_treasurer_and_administrator_only(make_admin, member):
    for role in MANAGEMENT_ROLES:
        client = client_for(make_admin(role))
        expected = 200 if role in {R.TREASURER, R.ADMINISTRATOR} else 404
        for key in ("activitats", "pagaments"):
            assert client.get(fragment(member, key)).status_code == expected, (role, key)


@pytest.mark.parametrize("code", [AC7, AC8])
def test_activities_need_both_permissions(make_admin, member, code):
    revoke(code)
    client = client_for(make_admin(R.ADMINISTRATOR))
    assert not has(client, member, "activitats", "Sortida nova")
    assert has(client, member, "pagaments", "Bizum")


def test_with_own_sessions_only_the_confirmed_ones_of_what_they_teach(make_admin, member, place):
    """Un compte que porta fitxes i activitats, però que als participants només té «les seves
    sessions»: ni la línia plegada ni el recompte no diuen les altres."""
    grant(R.INSTRUCTOR, P4)
    grant(R.INSTRUCTOR, AC7)
    teacher = make_admin(R.INSTRUCTOR)
    client = client_for(teacher)
    assert summary(get(client, detail(member)), "activitats") == "Cap inscripció"

    def teach(enrolment, cancelled=False):
        start = timezone.make_aware(datetime.datetime(2027, 5, 3, 9))
        session = Session.objects.create(
            activity=enrolment.activity, kind="theory", starts_at=start,
            ends_at=start + datetime.timedelta(hours=1), place=place, cancelled=cancelled,
            cancellation_reason="Motiu inventat" if cancelled else "",
        )  # fmt: skip
        session.instructors.add(teacher.person)

    old, new = member.person.activity_enrolments.order_by("activity__starts_on")[:2]
    teach(new)  # pendent de pagament: la llista de participants tampoc no l'hi ensenya
    teach(member.person.activity_enrolments.get(activity__title="Sortida deixada"))
    teach(enrol(member, place, "Sortida anul·lada", D(2027, 8, 3)), cancelled=True)
    teach(old)
    teach(old)  # dues sessions, una sola fila
    page = get(client, detail(member))
    assert summary(page, "activitats") == "Sortida antiga · ✓ Confirmada"
    rows = get(client, fragment(member, "activitats"))
    assert rows.count('<th scope="row"') == 1
    assert "Sortida nova" not in page + rows and "Sortida anul" not in page + rows
    assert "Sortida deixada" not in page + rows


# --- Què hi surt --------------------------------------------------------------------------------


def test_activities_newest_first_with_link_and_without_reasons(make_admin, member):
    page = get(client_for(make_admin(R.ADMINISTRATOR)), detail(member, "?obre=activitats"))
    assert shown(page, "activitats")
    # La línia plegada diu la més recent que encara val, no la cancel·lada.
    assert summary(page, "activitats") == "Sortida nova · ◷ Pendent de pagament · 3 més"
    rows = part(page, "activitats").split("</summary>")[1]
    titles = ("Sortida caducada", "Sortida deixada", "Sortida nova", "Sortida antiga")
    assert sorted(titles, key=rows.index) == list(titles)
    assert rows.count("</span> Caducada") == rows.count("</span> Cancel·lada") == 1
    assert "03/05/2027" in rows and "03/05/2025" in rows
    new = member.person.activity_enrolments.get(activity__title="Sortida nova").activity
    assert f'href="{reverse("administration:activity_detail", args=[new.pk])}"' in rows
    assert PRIVATE not in page  # P-1276 B: l'estat, mai el motiu
    assert "no surten aquí" not in page


def test_when_everything_is_over_the_line_says_the_last_one(make_admin, place):
    member = a_member("Marta")
    enrol(member, place, "Sortida deixada", D(2027, 6, 3), E.CANCELLED)
    page = get(client_for(make_admin(R.ADMINISTRATOR)), detail(member))
    assert summary(page, "activitats") == "Sortida deixada · ■ Cancel·lada"


def test_the_participants_list_still_leaves_them_out(make_admin, member):
    left = member.person.activity_enrolments.get(activity__title="Sortida deixada").activity
    _headers, body, _people, _rows = participants_table(left, viewer=make_admin(R.ADMINISTRATOR))
    assert body == []


def test_payments_say_each_attempt_with_link_to_its_file(make_admin, member):
    page = get(client_for(make_admin(R.TREASURER)), detail(member, "?obre=pagaments"))
    today = f"{timezone.localdate():%d/%m/%Y}"
    assert summary(page, "pagaments") == f"{today} · Bizum · ■ En curs · 1 més"
    rows = part(page, "pagaments").split("</summary>")[1]
    assert rows.count("Càrrec inventat") == 2 and rows.count("45,00") == 2
    assert rows.index("En curs") < rows.index("Fallit") and "Targeta" in rows
    for attempt in PaymentAttempt.objects.all():
        assert f'href="{reverse("administration:payments_detail", args=[attempt.pk])}"' in rows


def test_another_person_is_never_mixed_in(make_admin, member):
    other = a_member("Altra")
    page = get(client_for(make_admin(R.ADMINISTRATOR)), detail(other))
    assert summary(page, "activitats") == "Cap inscripció"
    assert summary(page, "pagaments") == "Cap pagament"
    assert "Sortida nova" not in page and "Càrrec inventat" not in page


def test_more_rows_cost_the_same_queries(make_admin, place):
    client = client_for(make_admin(R.ADMINISTRATOR))
    yesterday = timezone.localdate() - datetime.timedelta(1)  # una de feta i la resta per venir

    def queries(count):
        member = a_member(f"Files{count}")
        for n in range(count):
            enrol(member, place, f"Sortida {n}", yesterday + datetime.timedelta(n))
            in_progress(fee(member.person, f"Càrrec {n}"))
        found = []
        for url in (
            detail(member),
            fragment(member, "activitats", "?files=40"),
            fragment(member, "pagaments", "?files=40"),
        ):
            with CaptureQueriesContext(connection) as captured:
                get(client, url)
            found.append(len(captured))
        return found

    queries(1)  # escalfa el que només es llegeix una vegada
    assert queries(2) == queries(40)
