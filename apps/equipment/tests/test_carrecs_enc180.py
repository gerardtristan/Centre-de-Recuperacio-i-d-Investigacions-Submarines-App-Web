"""ENC-180 (c), decisió 140: el material del club d'un curs ja va inclòs al preu (P-1371), una peça
del club que no s'ha fet servir no es paga (P-1390) i el tresorer pot anul·lar el càrrec del
material d'una inscripció cancel·lada (P-1396). Amb l'interruptor encès només a la prova. Només
dades inventades."""

import html
import threading
import time
from unittest import mock

import pytest
from django.db import transaction
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import cancellation
from apps.activities import closing as activities_closing
from apps.activities.models import Enrolment, RefundProposal
from apps.activities.tests.helpers import a_personal_account, an_open_course
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.activities.tests.test_cancellation import provider  # noqa: F401 (autouse)
from apps.activities.tests.test_reforc_cancellat_enc097 import account_of, pay
from apps.core import charges, events
from apps.core.models import AuditEntry, Charge, Event, OutgoingEmail, Payment, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, bulk, handover, prices, rental_charges, tasks
from apps.equipment.models import EquipmentAssignment, EquipmentNeed, UsagePrice
from apps.payments import checkout, refunds
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_processing import notify, run_queue
from apps.payments.tests.test_refund_screens import LIST, decision_url
from apps.payments.tests.test_under_review_enc102 import review
from conftest import CommittedDataTestCase, run_together

from .test_assignments import JUNE, jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_blocked_piece_enc086 import _committed_admin
from .test_date_change_enc095 import DAY
from .test_rental_charges import centre, switch_on  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
A, C, P = EquipmentAssignment.Status, Charge.Status, RefundProposal.Status
WHY = "No el tornarà a fer servir (inventat)."
HINT = "Hi ha material d'una inscripció cancel·lada per cobrar"


def priced(cents=500):
    UsagePrice.objects.create(
        equipment_type=kind("Jaquet"), member_price_cents=cents, non_member_price_cents=cents,
        valid_from=JUNE - 30 * DAY,
    )  # fmt: skip


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(Role.Code.TREASURER)


@pytest.fixture
def lent(manager, keeper, switch_on):  # noqa: F811
    """Una peça del club amb un càrrec de 10 € (dos dies) pendent, d'una sortida."""
    priced()
    who = enrolled(outing(manager))
    a_personal_account(who.person)
    return assignments.assign_club(who, jacket(keeper), by=keeper)


@pytest.fixture
def rented(manager, keeper, centre, switch_on):  # noqa: F811
    who = enrolled(outing(manager))
    a_personal_account(who.person)
    return assignments.assign_rented(who, kind("Jaquet"), centre, by=keeper)


def state(row):
    row.refresh_from_db()
    row.charge.refresh_from_db()
    return row.status, row.charge.status


def proposals():
    return list(RefundProposal.objects.values_list("charge", "amount_cents", "status"))


# --- P-1371: als cursos, el material del club va inclòs -------------------------------------------


@pytest.fixture
def student(manager, switch_on):  # noqa: F811
    priced()
    who = enrolled(an_open_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY))
    a_personal_account(who.person)
    EquipmentNeed.objects.create(
        enrolment=who, equipment_type=kind("Jaquet"), brings_own=False, size="M"
    )
    return who


def test_p_1371_by_hand_or_by_class_there_is_no_charge(student, manager, keeper):  # noqa: F811
    session = a_session(manager, student.activity, JUNE + 2 * DAY)
    assert assignments.charge_ahead(student, item=jacket(keeper)) == 0
    for on in (None, session):
        row = assignments.assign_club(student, jacket(keeper), by=keeper, session=on)
        assert (row.charge, row.participant_price_cents) == (None, 0)
    assert not Charge.objects.filter(origin=rental_charges.ORIGIN).exists()
    assert not OutgoingEmail.objects.filter(template=rental_charges.NOTICE_TEMPLATE).exists()


def test_p_1371_in_bulk_there_is_no_charge(student, keeper):  # noqa: F811
    jacket(keeper)
    plan = bulk.plan(student.activity, bulk.CLUB)
    assert [line.price_cents for line in plan.lines] == [0] and plan.charged == 0
    assert bulk.confirm(student.activity, bulk.CLUB, plan.token, by=keeper) == 1
    row = EquipmentAssignment.objects.get()
    assert row.charge is None and row.participant_price_cents == 0


def test_p_1371_a_price_that_goes_up_makes_no_charge(student, keeper, make_admin):  # noqa: F811
    """Ni enviant el preu a mà a «Costos i preus», ni si l'assignació ja en tenia un."""
    row = assignments.assign_club(student, jacket(keeper), by=keeper)
    chief = make_admin(Role.Code.ADMINISTRATOR, Role.Code.TREASURER)
    shown = prices.screen(student.activity, by=chief)
    (line,) = shown.lines
    assert line.price_lock and "Va inclòs al preu del curs" in line.note
    data = {f"preu_{line.key}": "12,00", f"cost_{line.key}": "3,00", "motiu": "Prova"}
    prices.save(student.activity, data, by=chief, token=shown.token)
    row.refresh_from_db()
    assert (row.participant_price_cents, row.proposed_price_cents, row.charge) == (0, None, None)
    row.participant_price_cents = 1200
    assert rental_charges.charge_for(row, by=keeper) is None and row.charge is None


def test_p_1371_the_rental_of_a_course_is_still_charged(student, keeper, centre):  # noqa: F811
    row = assignments.assign_rented(student, kind("Jaquet"), centre, by=keeper)
    assert row.charge.amount_cents == row.participant_price_cents == 3000


def test_p_1371_the_grid_says_so_only_in_a_course(login_as, student, manager, keeper):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    text = "En un curs, el material del club va inclòs al preu"
    for activity, says in ((student.activity, True), (outing(manager), False)):
        url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
        assert (text in html.unescape(client.get(url).content.decode())) is says


# --- P-1390: una peça del club que no s'ha fet servir ---------------------------------------------


@pytest.mark.parametrize("delivered", [True, False])
def test_p_1390_an_unpaid_piece_not_used_is_not_owed(lent, keeper, delivered):  # noqa: F811
    if delivered:
        handover.deliver(lent, by=keeper)
    handover.mark_not_used(lent, by=keeper)
    assert state(lent) == (A.NOT_USED, C.CANCELLED) and proposals() == []
    entry = AuditEntry.objects.get(target_id=str(lent.charge_id), new_value=C.CANCELLED.value)
    assert entry.reason == "El material no s'ha fet servir." and entry.actor_account == keeper


def test_p_1390_a_paid_one_leaves_one_proposal(lent, keeper):  # noqa: F811
    pay(lent.charge)
    handover.mark_not_used(lent, by=keeper)
    with pytest.raises(Exception, match="no és permès"):  # no es torna a marcar ni es desmarca
        handover.mark_not_used(lent, by=keeper)
    rental_charges.void_for(lent, WHY, by=keeper)
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=lent.charge_id):
        rental_charges.on_charge_paid(event)
    assert state(lent) == (A.NOT_USED, C.PAID)
    assert proposals() == [(lent.charge_id, 1000, P.PROPOSED)]


@pytest.mark.parametrize(
    ("result", "status", "expected"), [("paid", C.PAID, 1), ("expired", C.CANCELLED, 0)]
)
def test_p_1390_with_a_payment_in_progress_it_waits(lent, keeper, result, status, expected):  # noqa: F811
    checkout.start_payment(lent.charge, PaymentAttempt.Method.BIZUM, account_of(lent.charge))
    handover.mark_not_used(lent, by=keeper)
    assert state(lent) == (A.NOT_USED, C.PENDING) and proposals() == []
    notify(PaymentAttempt.objects.get(charge=lent.charge), status=result, event_id="ev-club")
    run_queue()
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=lent.charge_id):
        events.deliver(event.pk)
    tasks.retry_rental_voids.func(timestamp=0)
    assert state(lent) == (A.NOT_USED, status)
    assert proposals() == [(lent.charge_id, 1000, P.PROPOSED)] * expected


def test_p_1390_a_rental_not_used_is_still_owed(rented, keeper):  # noqa: F811
    handover.mark_not_used(rented, by=keeper)
    assert state(rented) == (A.NOT_USED, C.PENDING) and proposals() == []


def test_p_1390_switched_off_nothing_happens(manager, keeper):  # noqa: F811
    priced()
    row = assignments.assign_club(enrolled(outing(manager)), jacket(keeper), by=keeper)
    handover.mark_not_used(row, by=keeper)
    assert not Charge.objects.exists() and proposals() == []
    assert not OutgoingEmail.objects.filter(template=rental_charges.NOTICE_TEMPLATE).exists()


# --- P-1396: el material ja lliurat d'una inscripció cancel·lada ----------------------------------


@pytest.fixture(params=["lent", "rented"])
def left(request, manager, keeper):  # noqa: F811
    """Lliurat i sense pagar, i després la inscripció es cancel·la."""
    row = request.getfixturevalue(request.param)
    handover.deliver(row, by=keeper)
    cancellation.cancel_enrolment(row.enrolment, by=manager, reason="No pot venir (inventat).")
    assert state(row) == (A.DELIVERED, C.PENDING)
    return row


def says(activity):
    return any(HINT in text for text in activities_closing.closing_blockers(activity))


def test_p_1396_the_treasurer_voids_it_and_it_stops_blocking(login_as, left, treasurer):
    assert says(left.activity)
    client, url = login_as(treasurer, AREA_ADMIN), decision_url("material", left.charge)
    page = main_of(html.unescape(client.get(LIST).content.decode()))
    assert page.count(">Material d'una inscripció cancel·lada</td>") == 1 and url in page
    assert "s'ha de recollir igualment" in html.unescape(client.get(url).content.decode())

    assert client.post(url, {"accio": "anulla", "reason": " "}).status_code == 200  # cal el motiu
    assert state(left) == (A.DELIVERED, C.PENDING)
    assert client.post(url, {"accio": "anulla", "reason": WHY}).status_code == 302
    assert state(left) == (A.DELIVERED, C.CANCELLED) and proposals() == []
    entry = AuditEntry.objects.get(target_id=str(left.charge_id), new_value=C.CANCELLED.value)
    assert (entry.reason, entry.actor_account) == (WHY, treasurer)
    blockers = " ".join(activities_closing.closing_blockers(left.activity))
    assert not says(left.activity) and "sense pagar" not in blockers
    assert client.get(url).status_code == 404  # ja no hi és


@pytest.mark.parametrize(
    "role", [Role.Code.PRESIDENT, Role.Code.EQUIPMENT_MANAGER, Role.Code.COURSES_MANAGER]
)
def test_p_1396_without_the_permission_it_is_not_found(login_as, left, make_admin, role):  # noqa: F811
    account = make_admin(role)
    url = decision_url("material", left.charge)
    client = login_as(account, AREA_ADMIN)
    assert client.get(url).status_code == 404
    assert client.post(url, {"accio": "anulla", "reason": WHY}).status_code == 404
    with pytest.raises(Http404):
        refunds.void_charge(left.charge, reason=WHY, by=account)
    assert state(left) == (A.DELIVERED, C.PENDING)


def test_p_1396_never_with_a_live_enrolment(login_as, lent, keeper, treasurer):  # noqa: F811
    client, url = login_as(treasurer, AREA_ADMIN), decision_url("material", lent.charge)
    for step in (None, handover.deliver, handover.give_back):
        if step:
            step(lent, by=keeper)
        assert client.post(url, {"accio": "anulla", "reason": WHY}).status_code == 404
    assert lent.enrolment.status == Enrolment.Status.CONFIRMED and state(lent)[1] == C.PENDING


def test_p_1396_never_a_paid_one(login_as, left, treasurer):
    pay(left.charge)
    client, url = login_as(treasurer, AREA_ADMIN), decision_url("material", left.charge)
    assert client.post(url, {"accio": "anulla", "reason": WHY}).status_code == 404
    with pytest.raises(refunds.RefundRejected):
        refunds.void_charge(left.charge, reason=WHY, by=treasurer)
    assert state(left) == (A.DELIVERED, C.PAID)


@pytest.mark.parametrize("how", ["going", "review"])
def test_p_1396_never_with_a_payment_in_progress(login_as, left, treasurer, how):
    if how == "review":
        review(left.charge)
    else:
        method = PaymentAttempt.Method.BIZUM
        checkout.start_payment(left.charge, method, account_of(left.charge))
    client, url = login_as(treasurer, AREA_ADMIN), decision_url("material", left.charge)
    assert client.post(url, {"accio": "anulla", "reason": WHY}).status_code == 404
    with pytest.raises(refunds.RefundRejected):
        refunds.void_charge(left.charge, reason=WHY, by=treasurer)
    assert state(left) == (A.DELIVERED, C.PENDING)


def test_p_1396_a_charge_shared_with_a_live_enrolment_stays(left, manager):  # noqa: F811
    """Avui cada assignació té el seu càrrec; si mai en comparteixen un, mana la viva."""
    live = EquipmentAssignment.objects.get(pk=left.pk)
    live.pk, live.item, live.centre, live.rate = None, None, None, None
    live.origin, live.enrolment = "own", enrolled(left.activity, "Biel")
    live.save(force_insert=True)
    assert not rental_charges.left_by_ended().exists()


def test_p_1396_closing_an_activity_only_looks_at_its_own_material(left, manager):  # noqa: F811
    """Sense càrrecs, ni ho pregunta: mirava el material de tot el club a cada tancament."""
    other = outing(manager)
    assert says(left.activity)
    with mock.patch.object(rental_charges, "left_by_ended") as asked:
        assert not says(other)
    asked.assert_not_called()


# --- Alhora ---------------------------------------------------------------------------------------


class TestSimultaneous(CommittedDataTestCase):
    def setUp(self):
        self.courses, self.gear, self.treasurer = (
            _committed_admin(role)
            for role in (
                Role.Code.COURSES_MANAGER, Role.Code.EQUIPMENT_MANAGER, Role.Code.TREASURER,
            )
        )  # fmt: skip
        priced()
        with mock.patch.object(rental_charges, "enabled", return_value=True):
            who = enrolled(outing(self.courses))
            self.row = assignments.assign_club(who, jacket(self.gear), by=self.gear)

    def payment_and(self, other):
        """Un pagament que entra i, abans que es confirmi, `other`."""
        arriving, result = threading.Event(), []

        def payment():
            with transaction.atomic():
                charges.record_payment(
                    self.row.charge, method=Payment.Method.TRANSFER, origin="reconciliation",
                    by=self.treasurer,
                )  # fmt: skip
                arriving.set()
                time.sleep(1)

        def then():
            arriving.wait(20)
            try:
                other()
            except refunds.RefundRejected as error:
                result.append(str(error))

        run_together([payment, then])
        return result

    def test_p_1390_a_payment_that_arrives_while_it_is_marked_is_proposed(self):
        self.payment_and(lambda: handover.mark_not_used(self.row, by=self.gear))
        assert state(self.row) == (A.NOT_USED, C.PAID)
        assert proposals() == [(self.row.charge_id, 1000, P.PROPOSED)]

    def test_p_1396_a_payment_that_arrives_first_is_not_voided(self):
        handover.deliver(self.row, by=self.gear)
        Enrolment.objects.filter(pk=self.row.enrolment_id).update(
            status="cancelled", cancelled_reason="Inventat."
        )
        rejected = self.payment_and(
            lambda: refunds.void_charge(self.row.charge, reason=WHY, by=self.treasurer)
        )
        assert rejected and state(self.row) == (A.DELIVERED, C.PAID)
