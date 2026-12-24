"""ENC-095 (RN-M03-02 i RN-M03-08): en canviar les dates d'una activitat o d'una sessió, les peces
del club previstes la segueixen. Si la peça ja és ocupada els dies nous, el canvi tira endavant i
l'assignació surt marcada. Només dades inventades."""

import datetime
import html
import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import attendance, services, sessions
from apps.activities.models import Activity, Session
from apps.activities.tests.helpers import a_course
from apps.activities.tests.test_attendance import a_session, enrolled, opened
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover, inventory
from apps.equipment.models import DiveCentre, EquipmentAssignment, UsageRate
from conftest import CommittedDataTestCase, run_together

from .test_assignment_views import LIST, page
from .test_assignments import (  # noqa: F401 (fixtures)
    JUNE,
    jacket,
    keeper,
    kind,
    manager,
    outing,
    rented_jacket,
)
from .test_blocked_piece_enc086 import _committed_admin
from .test_reviews import tank

pytestmark = pytest.mark.django_db
DAY = datetime.timedelta(days=1)
JULY = datetime.date(2027, 7, 5)
BUSY = "la peça és en una altra activitat aquells dies"


def redate(activity, by, starts, days=2):
    return services.update_activity(
        activity, by=by, starts_on=starts, ends_on=starts + (days - 1) * DAY
    )


def days(row):
    """(primer, últim) dia que l'assignació ocupa la peça; `None` si no n'ocupa cap."""
    row.refresh_from_db()
    return None if row.period.isempty else (row.period.lower, row.period.upper - DAY)


def offered(activity, item):
    return item in assignments.available_items(activity, item.type)


def test_the_planned_pieces_follow_the_activity(manager, keeper):  # noqa: F811
    for since, cents in ((JUNE, 200), (JULY, 300)):
        UsageRate.objects.create(
            equipment_type=kind("Jaquet"), cost_per_day_cents=cents, valid_from=since
        )
    activity, item = outing(manager), jacket(keeper)  # 14 i 15 de juny
    row = assignments.assign_club(enrolled(activity), item, by=keeper)
    assert row.cost_cents == 400
    june, july = outing(manager), outing(manager, JULY)
    assert not offered(june, item) and offered(july, item)

    redate(activity, manager, JULY, days=3)

    assert days(row) == (JULY, JULY + 2 * DAY)
    assert row.cost_cents == 900  # RN-M03-08: 3 dies × el cost d'ús vigent el primer dia
    assert offered(june, item) and not offered(july, item)
    assert activity.date_notices == []
    log = AuditEntry.objects.filter(action="equipment.assignment_days_changed", target_id=row.pk)
    assert {e.field: (e.old_value, e.new_value) for e in log} == {
        "period": ("2027-06-14/2027-06-15", "2027-07-05/2027-07-07"),
        "cost_cents": (400, 900),
    }
    assert {e.actor_account_id for e in log} == {manager.pk}


def test_a_change_that_is_not_of_dates_leaves_them_alone(manager, keeper):  # noqa: F811
    activity = outing(manager)
    row = assignments.assign_club(enrolled(activity), jacket(keeper), by=keeper)
    services.update_activity(activity, by=manager, title="Un altre títol inventat")
    assert days(row) == (JUNE, JUNE + DAY)
    assert not AuditEntry.objects.filter(action="equipment.assignment_days_changed").exists()


def test_rn_m03_19_a_reinforcement_class_follows_its_session(manager, keeper):  # noqa: F811
    course = a_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    session, other = (a_session(manager, course, JUNE + n * DAY) for n in (2, 4))

    def assign(name, session=None):
        return assignments.assign_club(
            enrolled(course, name), jacket(keeper), by=keeper, session=session
        )

    mine, theirs, whole = assign("A", session), assign("B", other), assign("C")

    def move(delta):
        starts, ends = session.starts_at + delta, session.ends_at + delta
        return sessions.update_session(session, by=manager, starts_at=starts, ends_at=ends)

    move(datetime.timedelta(hours=1))  # el mateix dia
    assert not AuditEntry.objects.filter(action="equipment.assignment_days_changed").exists()
    move(DAY)
    assert days(mine) == (JUNE + 3 * DAY, JUNE + 3 * DAY)
    assert days(theirs) == (JUNE + 4 * DAY, JUNE + 4 * DAY)
    assert days(whole) == (JUNE, JUNE + 9 * DAY)
    redate(course, manager, JUNE - DAY, days=12)  # les classes de reforç tenen el seu dia
    assert days(whole) == (JUNE - DAY, JUNE + 10 * DAY)
    assert days(mine) == (JUNE + 3 * DAY, JUNE + 3 * DAY)


def test_a_delivered_piece_follows_the_activity_too(manager, keeper):  # noqa: F811
    """Es lliura divendres i, amb mala mar, la sortida passa a una altra setmana: la peça és fora i
    no es pot prometre a ningú més aquells dies."""
    UsageRate.objects.create(equipment_type=kind("Jaquet"), cost_per_day_cents=200, valid_from=JUNE)
    activity, item = outing(manager), jacket(keeper)
    row = assignments.assign_club(enrolled(activity), item, by=keeper)
    handover.deliver(row, by=keeper)
    redate(activity, manager, JULY, days=3)
    assert days(row) == (JULY, JULY + 2 * DAY)
    assert (row.status, row.cost_cents, activity.date_notices) == ("delivered", 600, [])
    other = outing(manager, JULY)
    assert not offered(other, item)
    with pytest.raises(ValidationError, match="ja és assignada aquells dies"):
        assignments.assign_club(enrolled(other, "Altra"), item, by=keeper)


def test_a_delivered_piece_busy_on_the_new_days_keeps_the_old_ones(
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    """No es queda sense dies: ha de continuar sortint a «no retornat» (RN-M03-14)."""
    activity, item = outing(manager), jacket(keeper)
    row = assignments.assign_club(enrolled(activity), item, by=keeper)
    assignments.assign_club(enrolled(outing(manager, JULY), "Altra"), item, by=keeper)
    handover.deliver(row, by=keeper)
    redate(activity, manager, JULY)
    assert days(row) == (JUNE, JUNE + DAY)
    assert activity.date_notices == [
        "Hi ha 1 peça ja lliurada que els dies nous és en una altra activitat: conserva els dies "
        "vells. Recull-la i assigna'n una altra."
    ]
    assert list(handover.unreturned(JUNE + 30 * DAY)) == [row]


def test_the_delivered_piece_goes_before_one_that_was_waiting_for_it(
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    activity, there, item = outing(manager), outing(manager, JULY), jacket(keeper)
    first = assignments.assign_club(enrolled(there, "Altra"), item, by=keeper)
    waiting = assignments.assign_club(enrolled(activity, "Ana"), item, by=keeper)
    redate(activity, manager, JULY)
    handover.mark_not_used(first, by=keeper)
    mine = assignments.assign_club(enrolled(activity, "Biel"), item, by=keeper)
    handover.deliver(mine, by=keeper)
    redate(activity, manager, JUNE)
    assert days(mine) == (JUNE, JUNE + DAY) and days(waiting) is None


def test_what_is_closed_or_not_of_the_club_is_not_touched(
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    activity, centre = outing(manager), DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)

    def club(name):
        return assignments.assign_club(enrolled(activity, name), jacket(keeper), by=keeper)

    rows = [
        handover.give_back(handover.deliver(club("Retornada"), by=keeper), by=keeper),
        handover.mark_not_used(club("No feta servir"), by=keeper),
        handover.cancel(club("Cancel·lada"), by=keeper, reason="Motiu inventat."),
        assignments.assign_rented(enrolled(activity, "Llogada"), kind("Jaquet"), centre, by=keeper),
        assignments.assign_own(enrolled(activity, "Pròpia"), kind("Aletes"), by=keeper),
    ]
    fields = ("pk", "period", "cost_cents", "participant_price_cents", "charge", "status")
    before = list(EquipmentAssignment.objects.order_by("pk").values(*fields))
    assert len(before) == len(rows)
    redate(activity, manager, JULY)
    assert list(EquipmentAssignment.objects.order_by("pk").values(*fields)) == before


def test_a_piece_busy_on_the_new_days_is_marked_and_must_be_assigned_again(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    item, spare = jacket(keeper), jacket(keeper)
    there = outing(manager, JULY)
    theirs = assignments.assign_club(enrolled(there, "Primer"), item, by=keeper)
    activity = outing(manager)
    ana, biel = enrolled(activity, "Ana"), enrolled(activity, "Biel")
    row = assignments.assign_club(ana, item, by=keeper)
    fine = assignments.assign_club(biel, spare, by=keeper)

    redate(activity, manager, JULY + DAY)  # el 6 i el 7 de juliol: es toquen el 6

    activity.refresh_from_db()
    assert activity.starts_on == JULY + DAY  # el canvi tira endavant
    assert days(row) is None  # ni els dies vells ni els nous
    assert days(fine) == (JULY + DAY, JULY + 2 * DAY)
    assert days(theirs) == (JULY, JULY + DAY)
    assert offered(outing(manager), item)

    client = login_as(keeper, AREA_ADMIN)
    shown = html.unescape(main_of(client.get(page(activity)).content.decode()))
    assert BUSY[0].upper() + BUSY[1:] in shown
    assert f'name="lliura" value="{row.pk}"' not in shown
    assert "Material que no es pot lliurar" in client.get(LIST).content.decode()
    with pytest.raises(ValidationError, match=BUSY):
        handover.deliver(row, by=keeper)
    late = datetime.datetime(2027, 8, 1, 10, tzinfo=datetime.UTC)
    with pytest.raises(ValidationError, match=BUSY):  # tampoc acabada: era a l'altra activitat
        handover.deliver(row, by=keeper, now=late)

    handover.mark_not_used(row, by=keeper)
    again = assignments.assign_club(ana, jacket(keeper), by=keeper)
    assert handover.deliver(again, by=keeper).status == "delivered"


def test_a_marked_piece_gets_its_days_when_the_dates_change_to_free_ones(
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    item = jacket(keeper)
    assignments.assign_club(enrolled(outing(manager, JULY), "Primer"), item, by=keeper)
    activity = outing(manager)
    row = assignments.assign_club(enrolled(activity), item, by=keeper)
    redate(activity, manager, JULY)
    assert days(row) is None and len(activity.date_notices) == 1
    redate(activity, manager, JUNE)
    assert days(row) == (JUNE, JUNE + DAY) and activity.date_notices == []
    assert handover.deliver(row, by=keeper).status == "delivered"


def _form(form):
    """Les dades del formulari tal com surten, per tornar-les a enviar amb algun canvi."""
    values = {f.html_name: f.value() for f in form}
    return {name: value for name, value in values.items() if value not in (None, False)}


def test_who_changes_the_dates_is_told_how_many_pieces_to_assign_again(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    """Compta tot el que amb les dates noves no es pot lliurar: la peça ocupada i la revisió que
    venç abans de l'últim dia nou (RN-M03-03). Al missatge, cap dada personal."""
    activity, item = outing(manager), jacket(keeper)
    assignments.assign_club(enrolled(outing(manager, JULY), "Primer"), item, by=keeper)
    assignments.assign_club(enrolled(activity, "Ana"), item, by=keeper)
    assignments.assign_club(enrolled(activity, "Biel"), tank(keeper, JUNE + 5 * DAY), by=keeper)
    assignments.assign_club(enrolled(activity, "Carla"), jacket(keeper), by=keeper)
    client = login_as(manager, AREA_ADMIN)
    url = reverse("administration:activity_edit", args=[activity.pk])

    def save(starts):
        data = _form(client.get(url).context["form"])
        data |= {"starts_on": starts.isoformat(), "ends_on": (starts + DAY).isoformat()}
        response = client.post(url, data, follow=True)
        assert Activity.objects.get(pk=activity.pk).starts_on == starts
        shown = main_of(response.content.decode())
        assert shown.count('class="avis avis-ok"') == 1  # l'avís, amb el seu color
        return [str(m) for m in response.context["messages"]]

    saved, notice = save(JULY)
    assert "Cal tornar a assignar 2 peces del club" in notice
    assert len(save(JUNE)) == 1  # de tornada, cap


def test_the_session_form_tells_it_too(login_as, manager, keeper):  # noqa: F811
    course = a_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    session = a_session(manager, course, JUNE + DAY)
    item = jacket(keeper)
    assignments.assign_club(enrolled(course), item, by=keeper, session=session)
    assignments.assign_club(enrolled(outing(manager, JULY), "Altra"), item, by=keeper)
    client = login_as(manager, AREA_ADMIN)
    url = reverse("administration:activity_detail", args=[course.pk])
    rows = client.get(url).context["session_rows"]
    prefix = rows[0]["form"].prefix
    data = {"edita_sessio": session.pk, **_form(rows[0]["form"])}
    data |= {
        f"{prefix}-starts_at": f"{JULY.isoformat()}T09:00",
        f"{prefix}-ends_at": f"{JULY.isoformat()}T11:00",
    }
    response = client.post(url, data, follow=True)
    assert timezone.localdate(Session.objects.get(pk=session.pk).starts_at) == JULY
    texts = [str(m) for m in response.context["messages"]]
    assert len(texts) == 2 and "Cal tornar a assignar 1 peça del club" in texts[1]


class TestSimultaneous(CommittedDataTestCase):
    def setUp(self):
        self.keeper = _committed_admin(Role.Code.EQUIPMENT_MANAGER)
        self.manager = _committed_admin(Role.Code.COURSES_MANAGER)

    def test_two_activities_moved_at_once_to_the_same_days(self):
        """Una es queda la peça i l'altra surt marcada; cap de les dues falla."""
        item, activities = jacket(self.keeper), [outing(self.manager), outing(self.manager, JULY)]
        rows = [assignments.assign_club(enrolled(a), item, by=self.keeper) for a in activities]
        august = datetime.date(2027, 8, 2)
        run_together([lambda a=a: redate(a, self.manager, august) for a in activities])
        assert {a.starts_on for a in Activity.objects.all()} == {august}
        assert sorted(days(row) is None for row in rows) == [False, True]
        assert sorted(len(a.date_notices) for a in activities) == [0, 1]

    def test_who_assigns_waits_for_the_new_dates(self):
        activity, item = outing(self.manager), jacket(self.keeper)
        enrolment = enrolled(activity)
        moving = threading.Event()

        def move():
            with transaction.atomic():
                redate(Activity.objects.get(pk=activity.pk), self.manager, JULY)
                moving.set()
                time.sleep(1)

        def assign():
            moving.wait(20)
            return assignments.assign_club(enrolment, item, by=self.keeper)

        _, row = run_together([move, assign])
        assert days(row) == (JULY, JULY + DAY)

    def test_the_roll_call_and_an_assignment_of_the_same_class_do_not_wait_for_each_other(self):
        """Passar llista té la inscripció i, en desar, necessita la sessió per la clau forana."""
        course = opened(a_course(self.manager))
        session, row = a_session(self.manager, course, timezone.localdate()), enrolled(course)
        marking, record = threading.Event(), attendance.audit.record

        def slow_record(action, **kwargs):
            if action == attendance.MARKED:
                marking.set()
                time.sleep(1)
            return record(action, **kwargs)

        def assign():
            marking.wait(20)
            return assignments.assign_own(row, kind("Aletes"), by=self.keeper, session=session)

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(attendance.audit, "record", slow_record)
            mark, assigned = run_together([
                lambda: attendance.mark(row, session, present=True, by=self.manager), assign,
            ])  # fmt: skip
        assert mark.present and assigned.session == session

    def test_a_delivery_and_another_assignment_do_not_wait_for_each_other(self):
        """La peça es bloqueja sempre abans que l'assignació: si no, PostgreSQL en tallava una."""
        item = jacket(self.keeper)
        row = assignments.assign_club(enrolled(outing(self.manager)), item, by=self.keeper)
        other = enrolled(outing(self.manager), "Altra")
        delivering, lock = threading.Event(), inventory.lock_item
        main = threading.local()

        def slow_lock(pk):
            if getattr(main, "delivers", False):
                delivering.set()
                time.sleep(1)
            return lock(pk)

        def deliver():
            main.delivers = True
            return handover.deliver(row, by=self.keeper).status

        def assign():
            delivering.wait(20)
            try:
                assignments.assign_club(other, item, by=self.keeper)
            except ValidationError as error:
                return error.messages[0]

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(inventory, "lock_item", slow_lock)
            result = run_together([deliver, assign])
        assert result == ["delivered", "Aquesta peça ja és assignada aquells dies."]
