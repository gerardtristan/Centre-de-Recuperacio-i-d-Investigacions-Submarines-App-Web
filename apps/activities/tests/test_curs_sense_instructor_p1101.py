"""Un curs sense instructor es desa com a esborrany però no es publica (R18-04; P-1101, decisió
126; RN-M02-62; L-M02-05), i sense cap sessió tampoc (P-1116 B, decisió 131). La guarda és al servei
`states.publish`; la fitxa ho diu i enllaça a assignar-lo. Només dades inventades."""

import html

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import sessions, states
from apps.activities.models import Activity, Session
from apps.core.models import AccountRole, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import BEFORE_DEADLINE, a_course, a_place, an_outing, moment

pytestmark = pytest.mark.django_db
S = Activity.Status
MESSAGE = "hi ha sessions sense instructor"
LINK = "Afegeix un instructor"


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def teacher(make_admin):  # noqa: F811
    return make_admin("instructor")


def add(activity, manager, *people, day=14, cancelled=False):
    session = sessions.add_session(
        activity,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=moment(2027, 6, day, 9),
        ends_at=moment(2027, 6, day, 11),
        place=a_place(manager),
        instructors=list(people),
    )
    if cancelled:
        sessions.cancel_session(session, by=manager, reason="Motiu inventat.")
    return session


def publish(activity, manager):
    return states.publish(activity, by=manager, now=BEFORE_DEADLINE)


def test_a_course_with_a_session_without_instructor_is_not_published(manager):
    course = a_course(manager)
    add(course, manager)
    with pytest.raises(ValidationError, match="sense instructor"):
        publish(course, manager)
    course.refresh_from_db()
    assert course.status == S.DRAFT and course.published_at is None


def test_one_missing_instructor_among_several_sessions_is_enough_to_block(manager, teacher):
    course = a_course(manager)
    add(course, manager, teacher.person, day=14)
    add(course, manager, day=15)
    with pytest.raises(ValidationError):
        publish(course, manager)


def test_a_course_is_published_once_every_session_has_an_instructor(manager, teacher):
    course = a_course(manager)
    first, second = add(course, manager, day=14), add(course, manager, day=15)
    with pytest.raises(ValidationError):
        publish(course, manager)
    sessions.set_instructors(first, [teacher.person], by=manager)
    sessions.set_instructors(second, [teacher.person], by=manager)
    assert publish(course, manager).status == S.OPEN


def test_a_cancelled_session_does_not_need_an_instructor(manager, teacher):
    course = a_course(manager)
    add(course, manager, teacher.person, day=14)
    add(course, manager, day=15, cancelled=True)
    assert publish(course, manager).status == S.OPEN


def test_p1116_a_course_without_any_live_session_is_not_published(manager, teacher):
    course = a_course(manager)
    with pytest.raises(ValidationError, match="no té cap sessió"):
        publish(course, manager)
    add(course, manager, teacher.person, cancelled=True)
    with pytest.raises(ValidationError, match="no té cap sessió"):
        publish(course, manager)
    course.refresh_from_db()
    assert course.status == S.DRAFT and course.published_at is None
    add(course, manager, teacher.person, day=15)
    assert publish(course, manager).status == S.OPEN


def test_p1116_an_outing_without_sessions_is_published(manager):
    assert publish(an_outing(manager), manager).status == S.OPEN


def test_a_draft_without_instructor_can_be_saved_and_edited(manager):
    course = a_course(manager)
    session = add(course, manager)
    sessions.update_session(session, by=manager, is_practice=True)
    course.refresh_from_db()
    assert course.status == S.DRAFT


def test_an_outing_keeps_the_current_warning_and_is_published(manager):
    outing = an_outing(manager)
    add(outing, manager)
    assert publish(outing, manager).status == S.OPEN


def test_l_m02_05_losing_the_role_after_publishing_does_not_unpublish(manager, teacher):
    course = a_course(manager)
    session = add(course, manager, teacher.person)
    publish(course, manager)
    AccountRole.objects.filter(admin_account=teacher, role__code=Role.Code.INSTRUCTOR).update(
        removed_at=moment(2027, 5, 25)
    )
    sessions.release_former_instructors(now=BEFORE_DEADLINE)
    course.refresh_from_db()
    assert not Session.objects.get(pk=session.pk).instructors.exists()
    assert course.status == S.OPEN
    assert session.pk in set(
        sessions.sessions_short_of_instructors(BEFORE_DEADLINE).values_list("pk", flat=True)
    )


# --- La fitxa -----------------------------------------------------------------------------------


def detail(activity):
    return reverse("administration:activity_detail", args=[activity.pk])


def page(client, activity):
    return html.unescape(client.get(detail(activity)).content.decode())


def test_the_course_page_says_it_and_links_to_assign_an_instructor(login_as, manager):
    course = a_course(manager)
    session = add(course, manager)
    text = page(login_as(manager, AREA_ADMIN), course)
    assert MESSAGE in text and LINK in text
    assert f'href="#sessio-{session.pk}"' in text and f'id="sessio-{session.pk}"' in text


def test_p1116_the_course_page_says_that_a_session_is_missing(login_as, manager):
    course = a_course(manager)
    client = login_as(manager, AREA_ADMIN)
    assert "no es pot publicar: encara no té cap sessió" in page(client, course)
    response = client.post(detail(course), {"accio": "publica"})
    shown = html.unescape(client.get(response["Location"]).content.decode())
    assert "Afegeix-n'hi almenys una, amb instructor, abans de publicar-lo" in shown
    add(course, manager)  # ara el que falta és l'instructor
    text = page(client, course)
    assert MESSAGE in text and "encara no té cap sessió" not in text


def test_publishing_from_the_page_is_refused_with_a_clear_message(login_as, manager):
    course = a_course(manager)
    add(course, manager)
    client = login_as(manager, AREA_ADMIN)
    response = client.post(detail(course), {"accio": "publica"})
    assert response.status_code == 303
    assert "No es pot publicar" in html.unescape(client.get(response["Location"]).content.decode())
    course.refresh_from_db()
    assert course.status == S.DRAFT


def test_the_link_goes_away_when_every_session_has_an_instructor(login_as, manager, teacher):
    course = a_course(manager)
    add(course, manager, teacher.person)
    assert LINK not in page(login_as(manager, AREA_ADMIN), course)


def test_an_outing_page_has_no_such_link(login_as, manager):
    outing = an_outing(manager)
    add(outing, manager)
    text = page(login_as(manager, AREA_ADMIN), outing)
    assert LINK not in text and "No es pot publicar" not in text


def test_a_published_course_keeps_the_usual_warning_without_the_link(login_as, manager, teacher):
    course = a_course(manager)
    add(course, manager, teacher.person)
    publish(course, manager)
    Session.instructors.through.objects.all().delete()  # L-M02-05: la sessió queda sense instructor
    text = page(login_as(manager, AREA_ADMIN), course)
    usual_warning = "Hi ha sessions on falten instructors."  # sense l'enllaç de publicar
    assert usual_warning in text and LINK not in text
