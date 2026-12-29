# ruff: noqa: F811
"""ENC-165 (c) (decisió 134): canviar una activitat de data des del calendari. Dades inventades."""

import datetime
from html import unescape

import pytest
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import moving, notifications, sessions
from apps.activities.models import Activity, Session
from apps.core.models import AuditEntry, ClubDay, OutgoingEmail, Role, RolePermission
from apps.core.permissions import effective_permissions
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments
from apps.equipment.tests.test_assignments import jacket, keeper  # noqa: F401 (fixture)

from .helpers import a_course, an_open_outing, an_outing
from .test_attendance import enrolled, manager, opened  # noqa: F401 (fixture)
from .test_calendari_enc165 import MONDAY, course, lesson, page, pool, staff  # noqa: F401

pytestmark = pytest.mark.django_db
S = Activity.Status
D = datetime.timedelta(days=1)


def address(activity, day=None):
    url = reverse("administration:activity_move", args=[activity.pk])
    return f"{url}?data={day}" if day else url


def shown(client, url):
    return unescape(page(client, url))


def look(by, activity, day):
    return moving.preview(activity, day, by=by, granted=effective_permissions(by))


def move(by, activity, day, *, seen=None, reason="Mal temps"):
    seen = seen or look(by, activity, day).stamp
    return moving.move(
        activity, day, seen=seen, reason=reason, by=by, granted=effective_permissions(by)
    )


def hours(activity):
    """Les sessions, en hora de Barcelona."""
    rows = Session.objects.filter(activity=activity).order_by("pk")
    return [f"{timezone.localtime(s.starts_at):%d/%m %H:%M}" for s in rows]


def member(activity):
    row = enrolled(activity)
    row.person.contact_email = "alumna@example.org"
    row.person.save()
    return row


def test_a_course_moves_all_its_sessions_with_one_email(manager, pool):
    """Criteri 6. L'avís als inscrits és un, no un per sessió, i el motiu queda al registre."""
    water = course(manager, "Open Water", starts_on=MONDAY, ends_on=MONDAY + 7 * D)
    for n in (0, 7):
        lesson(water, pool, (19, 21), day=MONDAY + n * D)
    gone = lesson(water, pool, (9, 10), cancelled=True, cancellation_reason="Vent")
    member(water)
    effects = move(manager, water, MONDAY + 2 * D)
    water.refresh_from_db()
    assert (water.starts_on, water.ends_on) == (MONDAY + 2 * D, MONDAY + 9 * D)
    assert hours(water) == ["16/06 19:00", "23/06 19:00", "14/06 09:00"]
    assert (effects.sessions, effects.people, effects.begun) == (2, 1, False)
    assert OutgoingEmail.objects.filter(template=notifications.CHANGE).count() == 1
    assert AuditEntry.objects.get(field="starts_on").reason == "Mal temps"
    assert not AuditEntry.objects.filter(target_id=str(gone.pk), field="starts_at").exists()


def test_only_the_sessions_still_to_be_done_move(manager, pool):
    """Criteri 6, amb un curs començat: les fetes i el dia d'inici es queden."""
    today = timezone.localdate()
    water = course(
        manager, "Open Water", starts_on=today - 7 * D, ends_on=today + 14 * D,
        registration_closes_at=timezone.now() - 14 * D,
    )  # fmt: skip
    for n in (-7, 7, 14):
        lesson(water, pool, (19, 21), day=today + n * D)
    before = hours(water)
    effects = move(manager, water, today + 9 * D)  # la que ve, dos dies més tard
    water.refresh_from_db()
    assert (water.starts_on, water.ends_on) == (today - 7 * D, today + 16 * D)
    after = [f"{today + n * D:%d/%m} 19:00" for n in (9, 16)]
    assert hours(water) == [before[0], *after]
    assert (effects.sessions, effects.begun) == (2, True)


def test_the_hour_is_kept_when_the_clocks_change(manager, pool):
    friday = datetime.date(2027, 10, 29)
    water = course(manager, "Open Water", starts_on=friday, ends_on=friday)
    lesson(water, pool, (19, 21), day=friday)
    move(manager, water, friday + 3 * D)
    assert hours(water) == ["01/11 19:00"]


def test_looking_saves_and_sends_nothing(staff, manager, pool):
    water = course(manager, "Open Water", starts_on=MONDAY, ends_on=MONDAY)
    lesson(water, pool, (19, 21))
    member(water)
    entries = AuditEntry.objects.count()
    html = shown(staff, address(water, MONDAY + D))
    assert "Si passa a dimarts 15/06" in html and "Es mou 1 sessió" in html
    assert "S'avisarà 1 persona inscrita" in html and "Motiu" in html and "Alumna" not in html
    water.refresh_from_db()
    assert water.starts_on == MONDAY and hours(water) == ["14/06 19:00"]
    assert AuditEntry.objects.count() == entries and not OutgoingEmail.objects.exists()


def test_every_clash_is_seen_before_confirming(staff, manager, make_admin, pool, keeper):
    """Criteri 6: l'instructor, el lloc, el dia del club i el material."""
    laia, friday = make_admin(Role.Code.INSTRUCTOR).person, MONDAY + 4 * D
    water = course(manager, "Open Water", starts_on=MONDAY, ends_on=MONDAY + 7 * D)
    lesson(water, pool, (19, 21), laia)
    lesson(water, pool, (19, 21), laia, day=MONDAY + 7 * D)
    lesson(course(manager, "Fotografia"), pool, (20, 22), laia, day=friday + 7 * D)
    ClubDay.objects.create(date=friday, name="Festa inventada", kind="holiday")
    free = friday + 5 * D  # quan el curs encara no hi és, i en moure'l sí
    item, other = jacket(keeper), an_open_outing(manager, starts_on=free, ends_on=free)
    assignments.assign_club(enrolled(water), item, by=keeper)
    assignments.assign_club(enrolled(other, "B"), item, by=keeper)
    html = shown(staff, address(water, friday))
    assert "El 18/06/2027 és al calendari del club (Festiu: Festa inventada)." in html
    when = "alhora a «Open Water: piscina» i a «Fotografia: piscina» (divendres 25/06, de 20:00"
    assert f"Instructor: {laia.first_name}, {when}" in html
    assert f"Lloc: {pool.name}, {when}" in html
    assert f"Material: Jaquet {item.code}, alhora a «Open Water» i a «{other.title}»" in html
    assert "Material reservat: Jaquet × 1." in html and "Cal tornar a assignar 1 peça" in html


def test_the_same_piece_every_week_follows_the_course(manager, pool, keeper):
    """Moure'l una setmana porta cada sessió al dia que encara era de la següent."""
    water = course(manager, "Open Water", starts_on=MONDAY, ends_on=MONDAY + 14 * D)
    row, item = enrolled(water), jacket(keeper)
    rows = [
        assignments.assign_club(
            row, item, by=keeper, session=lesson(water, pool, (19, 21), day=MONDAY + n * D)
        )
        for n in (0, 7, 14)
    ]
    for day in (MONDAY + 7 * D, MONDAY):
        effects = move(manager, water, day)
        assert not any("Cal tornar" in text for text in effects.material)
        for n, held in enumerate(rows):
            held.refresh_from_db()
            assert held.period.lower == day + 7 * n * D


@pytest.mark.parametrize("change", ["date", "teacher", "clash", "enrolment"])
def test_what_has_changed_since_looking_is_looked_at_again(
    staff, manager, make_admin, pool, change
):
    """Criteri 3, i tampoc es desa amb un xoc que no s'havia vist."""
    water = course(manager, "Open Water", starts_on=MONDAY, ends_on=MONDAY)
    session, day = lesson(water, pool, (19, 21)), MONDAY + D
    sent = {"data": f"{day}", "versio": look(manager, water, day).stamp, "motiu": "Vent"}
    if change == "date":
        ends = session.ends_at + datetime.timedelta(hours=1)
        sessions.update_session(session, by=manager, ends_at=ends)
    elif change == "teacher":
        person = make_admin(Role.Code.INSTRUCTOR).person
        sessions.set_instructors(session, [person], by=manager)
    elif change == "clash":
        lesson(course(manager, "Fotografia"), pool, (19, 21), day=day)
    else:
        enrolled(water)
    html = main_of(staff.post(address(water), sent).content.decode())
    assert "Alguna cosa ha canviat mentrestant" in html and "Si passa a dimarts" in html
    assert hours(water) == ["14/06 19:00"]
    assert look(manager, water, day).stamp in html  # i es pot tornar a confirmar


def test_a_failure_halfway_moves_nothing(manager, pool, monkeypatch):
    water = course(manager, "Open Water", starts_on=MONDAY, ends_on=MONDAY + 7 * D)
    for n in (0, 7):
        lesson(water, pool, (19, 21), day=MONDAY + n * D)
    seen = look(manager, water, MONDAY + D).stamp

    def fail(*args, **kwargs):
        raise ValidationError("No es pot")

    monkeypatch.setattr(moving.services, "update_activity", fail)
    with pytest.raises(ValidationError, match="No es pot"):
        move(manager, water, MONDAY + D, seen=seen)
    assert hours(water) == ["14/06 19:00", "21/06 19:00"]


def test_from_the_screen_with_a_reason(staff, manager):
    trip, day = an_open_outing(manager, title="Sortida a Tossa"), MONDAY + D
    enrolled(trip)
    sent = {"data": f"{day}", "versio": look(manager, trip, day).stamp, "motiu": " "}
    assert "Escriu el motiu" in staff.post(address(trip), sent).content.decode()
    response = staff.post(address(trip), sent | {"motiu": "Vent de llevant"})
    month = reverse("administration:activity_calendar_month")
    assert response["Location"] == f"{month}?data={day}"
    told = str(list(get_messages(response.wsgi_request))[0])
    assert told == "Fet: «Sortida a Tossa» passa al 15/06/2027."
    trip.refresh_from_db()
    assert (trip.starts_on, trip.ends_on) == (day, day + D)


@pytest.mark.parametrize(
    ("asked", "told"),
    [
        (f"{MONDAY}", "Ja és aquest dia"),
        ("2020-01-01", "Aquest dia ja ha passat"),
        (f"{MONDAY - 100 * D}", "La data límit d'inscripció"),  # la regla de sempre
    ],
)
def test_a_date_that_is_not_good(staff, manager, asked, told):
    trip = an_open_outing(manager)
    for response in (
        staff.get(address(trip, asked)),
        staff.post(address(trip), {"data": asked, "versio": "x", "motiu": "Vent"}),
    ):
        html = unescape(main_of(response.content.decode()))
        assert told in html and "Si passa a" not in html
    for senseless in ("", "ahir", "9999-12-31"):
        assert staff.get(address(trip, senseless)).status_code == 200
        html = staff.post(address(trip), {"data": senseless}).content.decode()
        assert "Escriu la nova data" in html
    trip.refresh_from_db()
    assert trip.starts_on == MONDAY


@pytest.mark.parametrize("status", [S.DONE, S.CLOSED, S.CANCELLED])
def test_what_is_done_or_cancelled_does_not_move(staff, manager, status):
    trip = opened(an_outing(manager, title="Una sortida"), status)
    response = staff.post(address(trip), {"data": f"{MONDAY + D}", "versio": "x", "motiu": "Vent"})
    assert response.status_code == 302
    with pytest.raises(ValidationError):
        move(manager, trip, MONDAY + D)
    month = f"{reverse('administration:activity_calendar_month')}?data={MONDAY}"
    assert address(trip) not in page(staff, month)


def test_only_with_edit_permission(login_as, make_admin, client, manager, pool):
    teacher = make_admin(Role.Code.INSTRUCTOR)
    water = course(manager, "Open Water", starts_on=MONDAY, ends_on=MONDAY)
    lesson(water, pool, (19, 21), teacher.person)
    lesson(a_course(manager, title="Esborrany"), pool, (9, 10))
    month = f"{reverse('administration:activity_calendar_month')}?data={MONDAY}"
    assert client.get(address(water)).status_code == 302  # sense sessió, a l'entrada
    staff, sent = login_as(manager, AREA_ADMIN), {"data": f"{MONDAY + D}"}
    assert page(staff, month).count("data-moure") == 2
    own = login_as(teacher, AREA_ADMIN)
    assert "data-moure" not in page(own, month) and "Open Water" in page(own, month)
    assert own.get(address(water)).status_code == own.post(address(water), sent).status_code == 404
    staff = login_as(manager, AREA_ADMIN)
    RolePermission.objects.filter(permission_code="activities.manage").update(scope="read")
    assert "data-moure" not in page(staff, month)
    assert staff.post(address(water), sent).status_code == 404
    assert hours(water) == ["14/06 19:00"]
