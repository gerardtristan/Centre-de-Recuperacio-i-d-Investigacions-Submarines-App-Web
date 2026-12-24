"""ENC-105 (decisió 132): el material llogat segueix els dies d'una activitat (P-1254 A;
RN-M03-06), cancel·lar una sessió n'allibera les peces previstes (P-1255 A; RN-M03-20) i una peça
lliurada compta «en ús» fins que es retorna (P-1257 A; RN-M03-02). Només dades inventades."""

import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import sessions
from apps.activities.models import Enrolment
from apps.activities.tests.helpers import a_course, an_outing
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, closing, handover, reviews, stock
from apps.equipment.models import CentreRate, EquipmentAssignment
from conftest import CommittedDataTestCase, run_together

from .test_assignments import JUNE, jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_blocked_piece_enc086 import _committed_admin
from .test_date_change_enc095 import DAY, JULY, _form, days, offered, redate
from .test_rental_charges import centre, rent, switch_on  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
A = EquipmentAssignment.Status
TWO = (
    "Cal revisar 2 lloguers amb el centre: tenen els dies nous, però el cost i el preu no han "
    "canviat."
)
LENT = "ja és lliurada"
WIND = "Vent fort (inventat)."


def lend(activity, item, by, name="Alumna", session=None):
    row = assignments.assign_club(enrolled(activity, name), item, by=by, session=session)
    return handover.deliver(row, by=by)


# --- P-1254 A: el material llogat -----------------------------------------------------------------


def test_the_rentals_follow_only_the_days(manager, keeper, centre, switch_on):  # noqa: F811
    activity = outing(manager)
    planned, given = rent(activity, centre, keeper), rent(activity, centre, keeper, "B")
    handover.deliver(given, by=keeper)
    back = handover.give_back(
        handover.deliver(rent(activity, centre, keeper, "C"), by=keeper), by=keeper
    )
    CentreRate.objects.create(  # la tarifa dels dies nous és una altra
        centre=centre, label="Jaquet", equipment_type=kind("Jaquet"), cost_cents=9900,
        member_price_cents=9900, valid_from=JULY, created_by=keeper,
    )  # fmt: skip
    money = ("pk", "rate", "cost_cents", "participant_price_cents", "charge__amount_cents")
    before = list(EquipmentAssignment.objects.order_by("pk").values(*money))

    redate(activity, manager, JULY, days=3)

    assert days(planned) == days(given) == (JULY, JULY + 2 * DAY)
    assert days(back) == (JUNE, JUNE + DAY)
    assert list(EquipmentAssignment.objects.order_by("pk").values(*money)) == before
    assert activity.date_notices == [TWO]
    log = AuditEntry.objects.filter(action=assignments.DAYS_CHANGED)
    assert {(e.target_id, e.field, e.new_value) for e in log} == {
        (str(row.pk), "period", "2027-07-05/2027-07-07") for row in (planned, given)
    }
    redate(activity, manager, JULY, days=3)  # tornar a desar el mateix no avisa
    assert activity.date_notices == [] and log.count() == 2
    redate(activity, manager, JUNE)  # desfer-ho, sí: el centre ja en deu tenir els altres dies
    assert days(planned) == (JUNE, JUNE + DAY) and activity.date_notices == [TWO]


def test_the_unreturned_notice_follows_the_new_days(manager, keeper, centre):  # noqa: F811
    activity = outing(manager)
    row = handover.deliver(rent(activity, centre, keeper), by=keeper)
    redate(activity, manager, JULY)
    assert not handover.unreturned(JUNE + 10 * DAY).exists()
    assert list(handover.unreturned(JULY + 10 * DAY)) == [row]


def test_a_rental_of_a_class_follows_the_class(manager, keeper, centre):  # noqa: F811
    course = a_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    session = a_session(manager, course, JUNE + DAY)
    row = assignments.assign_rented(
        enrolled(course), kind("Jaquet"), centre, by=keeper, session=session
    )
    sessions.update_session(
        session, by=manager, starts_at=session.starts_at + DAY, ends_at=session.ends_at + DAY
    )
    assert days(row) == (JUNE + 2 * DAY, JUNE + 2 * DAY)
    assert len(session.date_notices) == 1 and "1 lloguer amb el centre" in session.date_notices[0]


def test_who_saves_the_dates_sees_how_many_rentals_to_review(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
    centre,  # noqa: F811
):
    activity = outing(manager)
    rent(activity, centre, keeper), rent(activity, centre, keeper, "B")
    client = login_as(manager, AREA_ADMIN)
    url = reverse("administration:activity_edit", args=[activity.pk])
    data = _form(client.get(url).context["form"])
    data |= {"starts_on": JULY.isoformat(), "ends_on": JULY.isoformat()}
    response = client.post(url, data, follow=True)
    assert TWO in [str(m) for m in response.context["messages"]]


# --- P-1255 A: cancel·lar una sessió ------------------------------------------------------------


def test_a_cancelled_class_frees_its_planned_material(manager, keeper, centre, switch_on):  # noqa: F811
    course = a_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    session, other = (a_session(manager, course, JUNE + n * DAY) for n in (2, 4))
    item, there = jacket(keeper), outing(manager, JUNE + 2 * DAY, days=1)
    planned = assignments.assign_club(enrolled(course, "A"), item, by=keeper, session=session)
    rented = assignments.assign_rented(
        enrolled(course, "B"), kind("Jaquet"), centre, by=keeper, session=session
    )
    given = lend(course, jacket(keeper), keeper, "C", session)
    theirs = assignments.assign_club(enrolled(course, "D"), item, by=keeper, session=other)
    whole = assignments.assign_club(enrolled(course, "E"), jacket(keeper), by=keeper)
    assert not offered(there, item)

    sessions.cancel_session(session, by=manager, reason=WIND)

    for row in (planned, rented, given, theirs, whole):
        row.refresh_from_db()
    assert (planned.status, planned.note) == (A.CANCELLED, "La sessió s'ha cancel·lat.")
    assert (rented.status, rented.charge.status) == (A.CANCELLED, "cancelled")
    assert given.status == A.DELIVERED  # s'ha de retornar
    assert handover.give_back(given, by=keeper).status == A.RETURNED
    assert (theirs.status, whole.status) == (A.PLANNED, A.PLANNED)
    assert offered(there, item)
    released = AuditEntry.objects.filter(action=closing.RELEASED)
    assert released.count() == 2
    session.save()  # tornar a desar no torna a alliberar res
    assert released.count() == 2
    with pytest.raises(ValidationError, match="cancel·lada"):
        assignments.assign_club(enrolled(course, "F"), item, by=keeper, session=session)


# --- P-1257 A: una peça lliurada és en ús fins que es retorna -----------------------------------


def in_stock(day, by):
    """(disponibles, en ús) de tot el material."""
    lines = stock.stock(day, viewer=by)
    return sum(line.available for line in lines), sum(line.in_use for line in lines)


def test_a_piece_given_out_early_is_not_free_until_the_end_of_its_days(manager, keeper):  # noqa: F811
    item, today = jacket(keeper), timezone.localdate()
    early, after = outing(manager), outing(manager, JULY + 2 * DAY)
    row = assignments.assign_club(enrolled(outing(manager, JULY)), item, by=keeper)
    assert offered(early, item) and in_stock(today, keeper) == (1, 0)

    handover.deliver(row, by=keeper)

    assert in_stock(today, keeper) == in_stock(JUNE, keeper) == (0, 1)
    assert stock.in_use_count(today) == 1  # la xifra del dashboard
    assert not offered(early, item) and offered(after, item)
    with pytest.raises(ValidationError, match=LENT):
        assignments.assign_club(enrolled(early), item, by=keeper)
    assignments.assign_club(enrolled(after), item, by=keeper)

    handover.give_back(row, by=keeper)
    assert offered(early, item) and in_stock(today, keeper) == (1, 0)
    assignments.assign_club(enrolled(early, "Altra"), item, by=keeper)


def test_a_piece_given_out_keeps_being_out_when_its_activity_moves(manager, keeper):  # noqa: F811
    activity, between, item = outing(manager), outing(manager, JUNE + 7 * DAY), jacket(keeper)
    row = lend(activity, item, keeper)
    assert offered(between, item)
    redate(activity, manager, JULY)
    assert days(row) == (JULY, JULY + DAY) and activity.date_notices == []
    assert not offered(between, item)
    assert in_stock(timezone.localdate(), keeper) == (0, 1)


def test_moving_past_someone_who_needs_the_piece_keeps_the_old_days(manager, keeper):  # noqa: F811
    activity, between, item = outing(manager), outing(manager, JUNE + 7 * DAY), jacket(keeper)
    row = lend(activity, item, keeper)
    waiting = assignments.assign_club(enrolled(between), item, by=keeper)
    redate(activity, manager, JULY)
    assert days(row) == (JUNE, JUNE + DAY)
    assert len(activity.date_notices) == 1 and "1 peça ja lliurada" in activity.date_notices[0]
    handover.give_back(row, by=keeper)
    assert handover.deliver(waiting, by=keeper).status == A.DELIVERED


def test_a_planned_piece_does_not_move_under_one_already_given_out(manager, keeper):  # noqa: F811
    item, activity = jacket(keeper), outing(manager, JULY + 7 * DAY)
    row = assignments.assign_club(enrolled(activity), item, by=keeper)
    lend(outing(manager, JULY), item, keeper, "Altra")
    redate(activity, manager, JUNE)
    assert days(row) is None and "Cal tornar a assignar 1 peça" in activity.date_notices[0]


def test_it_is_not_given_out_early_if_another_activity_has_it_before(manager, keeper):  # noqa: F811
    item = jacket(keeper)
    first = assignments.assign_club(enrolled(outing(manager)), item, by=keeper)
    later = assignments.assign_club(enrolled(outing(manager, JULY), "B"), item, by=keeper)
    with pytest.raises(ValidationError, match="abans, la peça és d'algú altre"):
        handover.deliver(later, by=keeper)
    later.refresh_from_db()
    assert later.status == A.PLANNED and later.delivered_at is None
    handover.give_back(handover.deliver(first, by=keeper), by=keeper)
    assert handover.deliver(later, by=keeper).status == A.DELIVERED


def test_the_same_person_takes_it_once_for_two_classes(manager, keeper):  # noqa: F811
    course = a_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    one, between, two = (a_session(manager, course, JUNE + n * DAY) for n in (2, 3, 4))
    who, other, item = enrolled(course), enrolled(course, "Altra"), jacket(keeper)
    first, second = (
        assignments.assign_club(who, item, by=keeper, session=session) for session in (one, two)
    )
    handover.deliver(first, by=keeper)

    waiting = assignments.assign_club(other, item, by=keeper, session=between)
    with pytest.raises(ValidationError, match="abans, la peça és d'algú altre"):
        handover.deliver(second, by=keeper)
    handover.cancel(waiting, by=keeper, reason="Ja en té una (inventat).")

    assert handover.deliver(second, by=keeper).status == A.DELIVERED
    with pytest.raises(ValidationError, match=LENT):  # cap altra persona, entremig
        assignments.assign_club(other, item, by=keeper, session=between)


def test_the_same_person_takes_it_once_for_two_outings(login_as, manager, keeper):  # noqa: F811
    one, two, item = outing(manager), outing(manager, JUNE + 5 * DAY), jacket(keeper)
    first, second = enrolled(one), enrolled(two, "Provisional")
    Enrolment.objects.filter(pk=second.pk).update(person=first.person)
    second.refresh_from_db()
    rows = [assignments.assign_club(who, item, by=keeper) for who in (first, second)]
    client = login_as(keeper, AREA_ADMIN)
    for row in rows:
        url = reverse("administration:equipment_activity_assignments", args=[row.activity_id])
        client.post(url, {"lliura": row.pk})
        row.refresh_from_db()
        assert row.status == A.DELIVERED

    redate(one, manager, JULY)  # la seva altra sortida no l'atura
    assert days(rows[0]) == (JULY, JULY + DAY) and one.date_notices == []
    redate(two, manager, JULY)  # els mateixos dies, no: la restricció de la base de dades
    assert days(rows[1]) == (JUNE + 5 * DAY, JUNE + 6 * DAY) and len(two.date_notices) == 1


def test_what_happened_before_giving_it_out_can_still_be_written_down(manager, keeper):  # noqa: F811
    """La peça es va fer servir la setmana passada i ningú no ho va apuntar; ara la té un altre."""
    item, day = jacket(keeper), timezone.localdate() - 7 * DAY
    last_week = an_outing(
        manager, starts_on=day, ends_on=day, registration_closes_at=timezone.now() - 8 * DAY
    )
    lend(outing(manager, JULY), item, keeper, "Altra")
    late = assignments.assign_club(enrolled(last_week), item, by=keeper)
    assert handover.deliver(late, by=keeper).status == A.DELIVERED


def test_the_inventory_and_the_review_say_in_use(login_as, manager, keeper):  # noqa: F811
    item = jacket(keeper)
    row = lend(outing(manager, JULY), item, keeper)
    review = reviews.schedule_review(item, kind="other", due_on=JULY, by=keeper)
    client = login_as(keeper, AREA_ADMIN)
    pages = [
        reverse("administration:equipment_inventory"),
        reverse("administration:equipment_item", args=[item.pk]),
        reverse("administration:equipment_review", args=[review.pk]),
    ]

    def shown(url):
        page = main_of(client.get(url).content.decode())
        return "</span> En ús</span>" in page, "</span> Disponible</span>" in page

    assert [shown(url) for url in pages] == [(True, False)] * 3
    handover.give_back(row, by=keeper)
    assert [shown(url) for url in pages] == [(False, True)] * 3


class TestSimultaneous(CommittedDataTestCase):
    def setUp(self):
        self.keeper = _committed_admin(Role.Code.EQUIPMENT_MANAGER)
        self.manager = _committed_admin(Role.Code.COURSES_MANAGER)

    def test_giving_it_out_early_and_assigning_it_before_at_once(self):
        """La peça es bloqueja: només un dels dos la té."""
        item = jacket(self.keeper)
        row = assignments.assign_club(enrolled(outing(self.manager, JULY)), item, by=self.keeper)
        other = enrolled(outing(self.manager), "Altra")

        def attempt(action):
            try:
                return bool(action())
            except ValidationError:
                return False

        result = run_together([
            lambda: attempt(lambda: handover.deliver(row, by=self.keeper)),
            lambda: attempt(lambda: assignments.assign_club(other, item, by=self.keeper)),
        ])  # fmt: skip
        assert sorted(result) == [False, True]

    def test_who_assigns_to_a_class_waits_for_its_cancellation(self):
        course = a_course(self.manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
        session, row = a_session(self.manager, course, JUNE + DAY), enrolled(course)
        item, cancelling = jacket(self.keeper), threading.Event()

        def cancel():
            with transaction.atomic():
                sessions.cancel_session(session, by=self.manager, reason=WIND)
                cancelling.set()
                time.sleep(1)

        def assign():
            cancelling.wait(20)
            try:
                assignments.assign_club(row, item, by=self.keeper, session=session)
            except ValidationError as error:
                return error.messages[0]

        _, answer = run_together([cancel, assign])
        assert answer == "Aquesta sessió està cancel·lada."
        assert not EquipmentAssignment.objects.exists()
