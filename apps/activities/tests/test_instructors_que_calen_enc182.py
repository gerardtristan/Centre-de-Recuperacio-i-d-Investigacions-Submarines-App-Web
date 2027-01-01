# ruff: noqa: F811
"""ENC-182 (a) (decisió 142; RN-M02-74): quants instructors calen a cada sessió (P-1383), la
titulació d'instructor que demana el curs (P-1384) i a qui avisa el quadrant (P-1385). Només dades
inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.activities import catalogue, duplicate, reassign, roster, sessions, states
from apps.activities.models import CertificationLevel, DiverCertification
from apps.core.models import AuditEntry, Notice, OutgoingEmail
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import BEFORE_DEADLINE, a_course, an_entry
from .test_attendance import enrolled, manager  # noqa: F401 (fixture)
from .test_calendari_enc165 import MONDAY, course, lesson, pool, staff  # noqa: F401 (fixtures)
from .test_disponibilitat_enc171 import said
from .test_quadrant_enc171 import proposal, ready, rules
from .test_quadrant_pantalla_enc171 import PROPOSE, URL
from .test_reassignar_enc165 import choice, teacher, teachers

pytestmark = pytest.mark.django_db


@pytest.fixture
def sea(manager, pool):
    """En calen dos i ja hi ha en Jordi."""
    return lesson(course(manager, "Curs A"), pool, (10, 11), ready("Jordi"), instructors_needed=2)


# --- P-1383: quants en calen ----------------------------------------------------------------------


def test_the_roster_covers_only_who_is_missing(manager, sea):
    ready("Laia"), ready("Oriol")
    assert proposal()[1] == {sea: "Laia"}  # ni en Jordi un altre cop, ni un tercer
    assert len(roster.confirm(choice(sea, *_people("Laia")), MONDAY, by=manager)) == 1
    assert teachers(sea) == {"Jordi", "Laia"} and proposal()[1] == {}
    assert roster.Roster(MONDAY).short == []


def _people(*names):
    everyone = {person.first_name: person for person in sessions.instructor_people()}
    return [everyone[name] for name in names]


def test_two_missing_are_two_different_people_saved_at_once(manager, pool):
    ready("Laia")
    one = lesson(course(manager, "Curs A"), pool, (10, 11), instructors_needed=3)
    week, done = proposal()
    assert done == {one: "Laia"} and roster.missing(one) == 3
    ready("Oriol"), teacher("Marta")  # la Marta no ha dit res
    week, done = proposal()
    assert done == {one: "Laia, Oriol"} and rules(week, one) == {roster.UNSAID: ["Marta Prova"]}
    roster.confirm(choice(one, *_people("Laia", "Oriol")), MONDAY, by=manager)
    assert teachers(one) == {"Laia", "Oriol"}
    assert AuditEntry.objects.filter(action=sessions.INSTRUCTORS_CHANGED).count() == 1


def test_no_session_is_left_without_anybody_to_fill_another(manager, pool):
    ready("Laia"), ready("Oriol")
    first = lesson(course(manager, "Curs A"), pool, (10, 11), instructors_needed=2)
    second = lesson(course(manager, "Curs B"), pool, (10, 11))
    done = proposal()[1]
    assert set(done) == {first, second} and set(done.values()) == {"Laia", "Oriol"}


def test_it_moves_its_own_proposal_with_more_than_one_seat(manager, pool):
    """En Jordi, el primer per nom, és l'únic que pot a totes dues, que coincideixen de 11 a 12."""
    ready("Jordi")
    said(teacher("Oriol"), hours=(9, 12)), said(teacher("Laia"), hours=(11, 14))
    early = lesson(course(manager, "Curs A"), pool, (10, 12))
    late = lesson(course(manager, "Curs B"), pool, (11, 13), instructors_needed=2)
    assert proposal()[1] == {early: "Oriol", late: "Jordi, Laia"}


@pytest.mark.parametrize("change", ["taken", "fewer", "forged", "twice"])
def test_confirm_never_puts_more_than_are_missing(manager, sea, change):
    laia, oriol = ready("Laia"), ready("Oriol")
    sent = choice(sea, laia)
    if change == "taken":  # algú altre n'ha posat un entremig
        sessions.set_instructors(sea, [*sea.instructors.all(), oriol], by=manager)
    elif change == "fewer":
        sessions.update_session(sea, by=manager, instructors_needed=1)
    else:
        sent = choice(sea, laia, oriol if change == "forged" else laia)
    before = teachers(sea)
    with pytest.raises(ValidationError, match="No s'ha desat res"):
        roster.confirm(sent, MONDAY, by=manager)
    assert teachers(sea) == before and not Notice.objects.exists()


def test_changing_who_teaches_does_not_add_anybody(manager, sea):
    """«Canvia qui la dona» substitueix qui falta, i prou."""
    jordi, laia, oriol = *_people("Jordi"), ready("Laia"), ready("Oriol")
    with pytest.raises(ValidationError, match="No s'ha desat res"):
        reassign.confirm(choice(sea, laia, oriol), absent=jordi, by=manager)
    reassign.confirm(choice(sea, laia), absent=jordi, by=manager)
    assert teachers(sea) == {"Laia"}


def test_it_is_born_as_one_and_only_a_sensible_number_is_saved(manager, sea, pool):
    start = sea.starts_at + datetime.timedelta(days=1)
    data = {"kind": "sea", "starts_at": start, "ends_at": start + datetime.timedelta(hours=1)}
    assert (
        sessions.add_session(sea.activity, by=manager, place=pool, **data).instructors_needed == 1
    )
    for wrong in (0, -1, None, True, "2", sessions.MAX_NEEDED + 1):
        with pytest.raises(ValidationError, match="necessita d'1 a 99"):
            sessions.update_session(sea, by=manager, instructors_needed=wrong)
    assert sessions.update_session(sea, by=manager, instructors_needed=3) == ["instructors_needed"]
    entry = AuditEntry.objects.get(action=sessions.SESSION_UPDATED)
    assert (entry.old_value, entry.new_value) == (2, 3)


def test_a_copy_keeps_how_many_are_needed(manager, sea):
    copy = duplicate.duplicate(sea.activity, MONDAY + datetime.timedelta(days=364), by=manager)
    assert copy.sessions.get().instructors_needed == 2


def test_publishing_still_asks_for_only_one(manager, pool):
    """RN-M02-62 no canvia."""
    draft = a_course(manager)
    session = lesson(draft, pool, (10, 11), teacher("Jordi"), instructors_needed=2)
    assert not states.sessions_missing_instructor(draft).exists()
    states.publish(draft, by=manager, now=BEFORE_DEADLINE)
    draft.refresh_from_db()
    assert draft.status == "open"
    assert list(sessions.sessions_short_of_instructors(BEFORE_DEADLINE)) == [session]


def test_the_activity_and_the_roster_say_the_same(staff, manager, sea):
    ready("Laia")
    url = reverse("administration:activity_detail", args=[sea.activity_id])
    detail = main_of(staff.get(url).content.decode())
    assert "Hi ha sessions on falten instructors." in detail and "Falta 1 instructor<" in detail
    week = main_of(staff.get(URL).content.decode())
    assert "Falten instructors a 1 sessió" in week and "Falta 1 instructor<" in week
    # Ja té en Jordi: el calendari només el deixaria canviar, i a la fitxa se n'hi afegeix un altre
    there = f"{url}?sessio={sea.pk}"
    assert f'href="{there}#sessio-{sea.pk}"' in week
    assert f'id="sessio-{sea.pk}">' in detail  # plegada, si no s'hi ve del quadrant
    assert f'id="sessio-{sea.pk}" open' in staff.get(there).content.decode()
    sessions.set_instructors(sea, _people("Jordi", "Laia"), by=manager)
    assert "alten instructors" not in main_of(staff.get(url).content.decode())
    assert "tenen els instructors que calen" in main_of(staff.get(URL).content.decode())


def test_the_screen_asks_for_each_missing_one_and_says_how_many_are_left(staff, manager, pool):
    laia, oriol = ready("Laia"), ready("Oriol")
    one = lesson(course(manager, "Curs A"), pool, (10, 11), instructors_needed=3)
    page = main_of(staff.get(PROPOSE).content.decode())
    assert page.count(f'name="instructor-{one.pk}"') == 2  # només n'hi ha dos que puguin
    assert f'id="instructor-{one.pk}-1"' in page and f'id="instructor-{one.pk}-2"' in page
    assert "Qui donarà «Curs A: piscina» (instructor 2 de 3)" in page
    assert page.count("Proposada") == 2 and "Falta 1 instructor<" in page
    assert "No hi ha cap instructor més." in page
    sent = {
        "sessio": [one.pk, one.pk],
        f"versio-{one.pk}": choice(one)[one.pk][0],
        f"instructor-{one.pk}": [laia.pk, oriol.pk],
    }
    for _click in range(2):  # el segon no torna a fer res
        assert staff.post(URL, sent).status_code == 303
    assert teachers(one) == {"Laia", "Oriol"} and Notice.objects.count() == 2


# --- P-1384: la titulació d'instructor que demana el curs -----------------------------------------


def _ask_level(manager, session, *, holders=(), verified=True, rank=20, source="declared"):
    """La fitxa del curs demana el nivell 20; `holders` en tenen un de `rank`."""
    asked, _new = CertificationLevel.objects.get_or_create(name="Nivell inventat 20", rank=20)
    held, _new = CertificationLevel.objects.get_or_create(
        rank=rank, defaults={"name": f"Nivell inventat {rank}"}
    )
    for person in _people(*holders):
        DiverCertification.objects.create(
            person=person, level=held, source=source,
            verified_by=manager if verified else None,
            verified_at=timezone.now() if verified else None,
        )  # fmt: skip
    catalogue.update_entry(session.activity.catalogue_entry, by=manager, instructor_level=asked)


@pytest.fixture
def one(manager, pool):
    return lesson(course(manager, "Curs A"), pool, (10, 11))


def test_blank_checks_nothing(manager, one):
    assert an_entry(manager).instructor_level is None
    ready("Laia")
    assert proposal()[1] == {one: "Laia"}


@pytest.mark.parametrize(
    ("rank", "verified", "proposed"),
    [(20, True, True), (30, True, True), (10, True, False), (20, False, False)],
)
def test_only_who_has_the_level_or_a_higher_one_verified(manager, one, rank, verified, proposed):
    ready("Laia")
    _ask_level(manager, one, holders=["Laia"], rank=rank, verified=verified)
    week, done = proposal()
    assert done == ({one: "Laia"} if proposed else {})
    if not proposed:
        assert rules(week, week.short[0]) == {roster.LEVEL: ["Laia Prova"]}


def test_one_from_a_club_course_counts_without_verifying_it(manager, one):
    """P-1422 A (decisió 143): verificada o d'un curs del club."""
    ready("Laia")
    _ask_level(manager, one, holders=["Laia"], verified=False, source="club_course")
    assert proposal()[1] == {one: "Laia"}


def test_the_screen_names_the_rule_and_what_would_fix_it(staff, manager, one):
    ready("Laia")
    _ask_level(manager, one)
    page = main_of(staff.get(PROPOSE).content.decode())
    assert "que demana el curs, verificada o del club:</strong> Laia Prova." in page
    assert "Cal «Nivell inventat 20» o un nivell més alt" in page


def test_confirm_checks_the_level_again_but_by_hand_nothing_changes(manager, one):
    laia = ready("Laia")
    sent = choice(one, laia)
    _ask_level(manager, one)  # la fitxa canvia entre la proposta i «Confirma»
    with pytest.raises(ValidationError, match="titulació d'instructor.*No s'ha desat res"):
        roster.confirm(sent, MONDAY, by=manager)
    assert not teachers(one)
    assert reassign.candidates(one) == [laia]
    sessions.set_instructors(one, [laia], by=manager)
    assert teachers(one) == {"Laia"}


def test_the_level_is_kept_with_the_entry_and_logged(manager, one):
    level = CertificationLevel.objects.create(name="Nivell inventat 5", rank=5)
    entry = an_entry(manager, instructor_level=level)
    CertificationLevel.objects.filter(pk=level.pk).update(active=False)
    level.refresh_from_db()
    with pytest.raises(ValidationError, match="desactivat"):
        an_entry(manager, instructor_level=level)
    assert catalogue.update_entry(entry, by=manager, instructor_level=level) == []  # el conserva
    assert catalogue.update_entry(entry, by=manager, instructor_level=None) == ["instructor_level"]
    row = AuditEntry.objects.get(action=catalogue.ENTRY_UPDATED, field="instructor_level")
    assert (row.old_value, row.new_value) == (level.pk, None)


def test_the_queries_do_not_grow_with_the_seats_or_the_levels(staff, manager, pool):
    def queries():
        with CaptureQueriesContext(connection) as seen:
            assert staff.get(PROPOSE).status_code == 200
        return len(seen)

    def add(n):
        ready(f"Persona{n}")
        session = lesson(course(manager, f"Curs {n}"), pool, (n, n + 1), instructors_needed=2)
        _ask_level(manager, session, holders=[f"Persona{n}"])

    add(8)
    queries()  # el que només es llegeix un cop
    few = queries()
    for n in range(9, 14):
        add(n)
    assert queries() == few


# --- P-1385: a qui s'avisa ------------------------------------------------------------------------


def test_the_roster_tells_only_the_instructor(staff, manager, pool, one):
    laia = ready("Laia")
    alumna = enrolled(one.activity, "Alumna")
    alumna.person.contact_email = "alumna@example.org"
    alumna.person.save()
    extra = lesson(one.activity, pool, (12, 13), reinforcement_for=alumna)  # el reforç, tampoc
    page = main_of(staff.get(PROPOSE).content.decode())
    assert "S&#x27;avisarà qui triïs. Les persones inscrites, no." in page
    roster.confirm(choice(one, laia) | choice(extra, laia), MONDAY, by=manager)
    assert set(Notice.objects.values_list("account__person__first_name", flat=True)) == {"Laia"}
    assert not OutgoingEmail.objects.exists()


def test_who_is_told_in_change_who_teaches_does_not_change(staff, one):
    ready("Laia")
    page = main_of(
        staff.get(reverse("administration:session_reassign", args=[one.pk])).content.decode()
    )
    assert "S&#x27;avisarà qui triïs i les persones inscrites." in page
