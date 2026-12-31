# ruff: noqa: F811
"""ENC-171 (b) (decisió 134; RN-M02-74): el quadrant de la setmana. Només dades inventades."""

import datetime
import random
import time

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.activities import availability, reassign, roster, sessions
from apps.activities.models import InstructorAvailability, Session
from apps.core.models import AuditEntry, Notice, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences.models import Licence
from conftest import CommittedDataTestCase, run_together

from .helpers import a_course, a_place
from .test_attendance import manager  # noqa: F401 (fixture)
from .test_calendari_enc165 import MONDAY, course, lesson, pool  # noqa: F401 (fixture)
from .test_disponibilitat_enc171 import said
from .test_enrolment import _committed_manager
from .test_reassignar_enc165 import choice, teacher, teachers

pytestmark = pytest.mark.django_db
DAY = datetime.timedelta(days=1)


def ready(name):
    """Instructor que compleix els requisits i pot tota la setmana."""
    person = teacher(name)
    said(person, until=MONDAY + 6 * DAY)
    return person


def setting(key, value):
    Setting.objects.filter(key=key).update(initial_value=value)


def proposal(monday=MONDAY):
    week = roster.Roster(monday)
    done = week.propose()
    names = {s: ", ".join(sorted(p.first_name for p in people)) for s, people in done.items()}
    return week, names


def rules(week, session):
    return dict(week.why(session, week.propose()))


@pytest.fixture
def one(manager, pool):
    return lesson(course(manager, "Curs A"), pool, (10, 11))


def test_nobody_without_the_requirements_or_who_cannot_is_proposed(one):
    """Criteri 1, també amb l'ajust VC-46 en «avís», i criteri 4: callar no és poder."""
    said(teacher("Berta", technical=False), until=MONDAY + 6 * DAY)
    said(teacher("Jordi"), can=False)
    teacher("Oriol")  # no ha dit res
    week, done = proposal()
    assert done == {}
    assert rules(week, one) == {
        roster.UNSAID: ["Oriol Prova"],
        roster.CANNOT: ["Jordi Prova"],
        roster.REQUIREMENTS: ["Berta Prova"],
    }
    laia = ready("Laia")
    assert proposal()[1] == {one: "Laia"}
    Licence.objects.filter(person=laia).update(expires_on=MONDAY - DAY)
    assert proposal()[1] == {}


def test_the_existing_clash_rule_and_the_two_settings(manager, pool, one):
    laia = ready("Laia")
    other = lesson(course(manager, "Curs B"), pool, (10, 12), laia)
    week, done = proposal()
    assert done == {} and rules(week, one) == {roster.BUSY: ["Laia Prova"]}
    Session.objects.filter(pk=other.pk).update(starts_at=one.ends_at)  # l'una darrere de l'altra
    assert proposal()[1] == {one: "Laia"}
    setting(roster.REST_KEY, 2)
    week, done = proposal()
    assert done == {} and rules(week, one) == {roster.REST: ["Laia Prova"]}
    setting(roster.REST_KEY, 0)
    setting(roster.MAX_KEY, 1)
    week, done = proposal()
    assert done == {} and rules(week, one) == {roster.FULL: ["Laia Prova"]}
    setting(roster.MAX_KEY, 2)
    assert proposal()[1] == {one: "Laia"}


def test_the_rest_also_counts_from_the_week_before(manager, pool):
    laia = ready("Laia")
    setting(roster.REST_KEY, 12)
    lesson(course(manager, "Curs A"), pool, (22, 23), laia, day=MONDAY - DAY)
    early = lesson(course(manager, "Curs B"), pool, (9, 10))
    week, done = proposal()
    assert done == {} and roster.REST in rules(week, early)


def test_the_same_data_gives_the_same_proposal(manager, pool):
    """Criteri 2."""
    for name in ("Laia", "Oriol", "Jordi", "Marta"):
        ready(name)
    for hour in (9, 10, 11, 12, 13):
        lesson(course(manager, f"Curs {hour}"), pool, (hour, hour + 2))
    first = proposal()[1]
    assert len(first) == 5 and all(proposal()[1] == first for _again in range(3))


def test_the_work_is_shared_by_who_has_fewer_that_month(manager, pool, one):
    """Criteri 3."""
    laia, oriol = ready("Laia"), ready("Oriol")
    assert proposal()[1] == {one: "Laia"}  # empat: per nom
    earlier = lesson(course(manager, "Curs B"), pool, (10, 11), laia, day=MONDAY - 10 * DAY)
    assert proposal()[1] == {one: "Oriol"}
    lesson(course(manager, "Curs C"), pool, (10, 11), oriol, day=MONDAY - 40 * DAY)  # al maig
    assert proposal()[1] == {one: "Oriol"}
    Session.objects.filter(pk=earlier.pk).update(cancelled=True, cancellation_reason="Vent")
    assert proposal()[1] == {one: "Laia"}
    second = lesson(course(manager, "Curs D"), pool, (12, 13))
    assert proposal()[1] == {one: "Laia", second: "Oriol"}


def test_it_moves_its_own_proposal_to_cover_more(manager, pool):
    """La Laia pot a totes dues hores i l'Oriol, només a la primera."""
    ready("Laia"), said(teacher("Oriol"), hours=(9, 11))
    setting(roster.MAX_KEY, 1)
    first = lesson(course(manager, "Curs A"), pool, (9, 10))
    second = lesson(course(manager, "Curs B"), pool, (12, 13))
    assert proposal()[1] == {first: "Oriol", second: "Laia"}
    third = lesson(course(manager, "Curs C"), pool, (15, 16))
    week, done = proposal()
    assert len(done) == 2 and set(week.short) - set(done) <= {second, third}  # la millor


def test_confirm_saves_logs_and_tells_each_instructor(manager, pool, one):
    laia, oriol = ready("Laia"), ready("Oriol")
    other = lesson(course(manager, "Curs B"), pool, (10, 12))
    choices = choice(one, laia) | choice(other, oriol)
    assert len(roster.confirm(choices, MONDAY, by=manager)) == 2
    assert teachers(one) == {"Laia"} and teachers(other) == {"Oriol"}
    assert AuditEntry.objects.filter(action=sessions.INSTRUCTORS_CHANGED).count() == 2
    told = Notice.objects.values_list("account__person__first_name", "title")
    assert set(told) == {
        ("Laia", "Dones una sessió nova: Curs A"),
        ("Oriol", "Dones una sessió nova: Curs B"),
    }


@pytest.mark.parametrize("change", ["cannot", "silent", "rest", "full", "licence", "taken", "week"])
def test_confirm_checks_everything_again_and_is_all_or_nothing(manager, pool, one, change):
    laia, oriol = ready("Laia"), ready("Oriol")
    other = lesson(course(manager, "Curs B"), pool, (12, 13))
    choices, monday = choice(other, oriol) | choice(one, laia), MONDAY
    if change == "cannot":
        said(laia, can=False, hours=(8, 11))
    elif change == "silent":
        InstructorAvailability.objects.filter(person=laia).delete()
    elif change == "rest":
        lesson(course(manager, "Curs C"), pool, (7, 9), laia)
        setting(roster.REST_KEY, 3)
    elif change == "full":
        lesson(course(manager, "Curs C"), pool, (7, 9), laia)
        setting(roster.MAX_KEY, 1)
    elif change == "licence":
        Licence.objects.filter(person=laia).update(expires_on=MONDAY - DAY)
    elif change == "taken":
        sessions.set_instructors(one, [oriol], by=manager)
    else:
        monday += 7 * DAY
    before = AuditEntry.objects.count(), teachers(one)
    with pytest.raises(roster.ValidationError, match="No s'ha desat res"):
        roster.confirm(choices, monday, by=manager)
    assert not teachers(other) and (AuditEntry.objects.count(), teachers(one)) == before
    assert not Notice.objects.exists()


def a_big_week(manager, place, people, lessons, first=0):
    """`people` instructors amb quatre files cadascun i `lessons` sessions sense ningú."""
    chance, activity = random.Random(171), a_course(manager)  # noqa: S311
    for n in range(first, first + people):
        person = teacher(f"Persona{n}")
        for _row in range(4):
            start = chance.randint(8, 16)
            said(person, day=MONDAY + chance.randint(0, 6) * DAY, hours=(start, start + 5))
    for _n in range(lessons):
        start = chance.randint(9, 19)
        lesson(activity, place, (start, start + 2), day=MONDAY + chance.randint(0, 6) * DAY)


def test_a_big_week_takes_less_than_two_seconds(manager, pool):
    """El lot no diu cap mida: 30 instructors i 60 sessions és molt més del que fa el club."""
    a_big_week(manager, pool, 30, 60)
    start = time.perf_counter()
    week = roster.Roster(MONDAY)
    done = week.propose()
    gaps = [week.why(session, done) for session in week.short if session not in done]
    assert time.perf_counter() - start < 2
    assert len(done) > 20 and gaps


def test_the_queries_do_not_grow_with_the_rows(manager, pool):
    def queries():
        with CaptureQueriesContext(connection) as seen:
            proposal()
        return len(seen)

    a_big_week(manager, pool, 2, 3)
    queries()  # el que només es llegeix un cop
    few = queries()
    a_big_week(manager, pool, 6, 12, first=2)
    assert queries() == few


class TestTwoAtOnce(CommittedDataTestCase):
    def test_she_says_no_while_someone_confirms(self):
        """La disponibilitat i el quadrant bloquegen la mateixa persona: una espera l'altra."""
        manager, laia = _committed_manager(), ready("Laia")
        session = lesson(course(manager, "Curs A"), a_place(manager, prices=None), (10, 11))
        choices = {session.pk: (reassign.version(session), [laia.pk])}

        def confirm():
            try:
                roster.confirm(choices, MONDAY, by=manager)
            except roster.ValidationError:
                return "refused"
            return "saved"

        def say_no():
            availability.add(laia, by=manager, can=False, starts_on=MONDAY)
            return "said"

        answer, _said = run_together([confirm, say_no])
        # Desada i avisada, o rebutjada: mai desada sense que ningú no ho sàpiga.
        warned = Notice.objects.filter(title__startswith="Un instructor").exists()
        assert (answer, bool(teachers(session))) in {("saved", True), ("refused", False)}
        assert not warned or answer == "saved"
