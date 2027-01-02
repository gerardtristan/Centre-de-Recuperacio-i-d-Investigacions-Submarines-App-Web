"""ENC-106 (P-531 B, decisió 132; RN-M03-20): en cancel·lar un lloguer ja pagat, en surt una
proposta de devolució per al tresorer, una sola per càrrec. Cap diner no torna sense ell. I el
càrrec que queda pendent no el pot pagar ningú (P-1258 A; RN-T19). Amb l'interruptor del lloguer
encès només a la prova. Només dades inventades."""

import html
import threading
import time
from unittest import mock
from uuid import uuid4

import pytest
from django.db import transaction

from apps.activities import cancellation, sessions
from apps.activities import closing as activities_closing
from apps.activities.models import RefundProposal
from apps.activities.tests.helpers import a_personal_account, an_open_course, an_open_outing
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.activities.tests.test_cancellation import enrol, provider  # noqa: F401 (autouse)
from apps.activities.tests.test_cancellation import pay as pay_enrolment
from apps.activities.tests.test_carrec_desfet_enc103 import WHY, match
from apps.activities.tests.test_passades_per_separat_enc183 import (  # noqa: F401 (fixture)
    breaks_the_first,
)
from apps.activities.tests.test_reforc_cancellat_enc097 import account_of, pay
from apps.core import charges, events
from apps.core.models import Charge, Event, Payment, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover, rental_charges, tasks
from apps.equipment.models import CentreRate, DiveCentre, EquipmentAssignment
from apps.payments import attempts, checkout, refunds, reviews
from apps.payments.models import PaymentAttempt, RefundRequest
from apps.payments.tests.test_processing import notify, run_queue
from apps.payments.tests.test_refund_screens import LIST, decision_url, fresh_code
from apps.payments.tests.test_under_review_enc102 import METHODS, review
from apps.treasury import reconciliation
from apps.treasury.tests.test_views import client_for
from conftest import CommittedDataTestCase, run_together

from .test_assignments import JUNE, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_blocked_piece_enc086 import _committed_admin
from .test_date_change_enc095 import DAY
from .test_rental_charges import centre, switch_on  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
A, C, P = EquipmentAssignment.Status, Charge.Status, RefundProposal.Status
WIND = "Vent fort (inventat)."
ONE = "Hi ha 1 proposta de devolució sense fer."


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(Role.Code.TREASURER)


@pytest.fixture
def rent(manager, keeper, centre, switch_on):  # noqa: F811
    """Un lloguer de 30 €, encara sense pagar, per a una classe d'un curs obert."""
    course = an_open_course(manager, starts_on=JUNE, ends_on=JUNE + 9 * DAY)
    who = enrolled(course)
    a_personal_account(who.person)
    session = a_session(manager, course, JUNE + 2 * DAY)
    return assignments.assign_rented(who, kind("Jaquet"), centre, by=keeper, session=session)


@pytest.fixture
def paid(rent):
    pay(rent.charge)
    return rent


def by_hand(row, _manager, keeper):  # noqa: F811
    handover.cancel(row, by=keeper, reason=WIND)


def enrolment_cancelled(row, manager, _keeper):  # noqa: F811
    cancellation.cancel_enrolment(row.enrolment, by=manager, reason=WIND)


def activity_cancelled(row, manager, _keeper):  # noqa: F811
    cancellation.cancel_activity(row.activity, by=manager, reason=WIND)


def session_cancelled(row, manager, _keeper):  # noqa: F811
    sessions.cancel_session(row.session, by=manager, reason=WIND)


WAYS = [by_hand, enrolment_cancelled, activity_cancelled, session_cancelled]


def state(row):
    row.refresh_from_db()
    return row.status, row.charge.status


def proposals():
    return list(RefundProposal.objects.values_list("charge", "amount_cents", "status"))


def redeliver(charge):
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=charge.pk):
        rental_charges.on_charge_paid(event)


def queue():
    """La tasca de cada 10 minuts."""
    assert ("equipment.retry_rental_voids", "") in tasks.app.periodic_registry.periodic_tasks
    tasks.retry_rental_voids.func(timestamp=0)


def nobody_pays(charge):
    for method in METHODS:
        with pytest.raises(attempts.ChargeNotPayable) as error:
            checkout.start_payment(charge, method, account_of(charge))
        assert type(error.value) is attempts.ChargeNotPayable
    return True


@pytest.mark.parametrize("cancel", WAYS)
def test_p_531_a_paid_rental_leaves_one_proposal(paid, manager, keeper, cancel):  # noqa: F811
    cancel(paid, manager, keeper)
    assert state(paid) == (A.CANCELLED, C.PAID)
    assert proposals() == [(paid.charge_id, 3000, P.PROPOSED)]
    assert RefundProposal.objects.get().enrolment_id == paid.enrolment_id
    assert ONE in activities_closing.closing_blockers(paid.activity)
    assert not RefundRequest.objects.exists()  # cap diner no torna sol


@pytest.mark.parametrize("cancel", WAYS)
def test_an_unpaid_rental_is_voided_and_leaves_nothing(rent, manager, keeper, cancel):  # noqa: F811
    cancel(rent, manager, keeper)
    assert state(rent) == (A.CANCELLED, C.CANCELLED) and proposals() == []


def test_the_enrolment_and_the_rental_have_one_proposal_each(
    manager, keeper, centre, switch_on, treasurer  # noqa: F811
):  # fmt: skip
    row, account = enrol(an_open_outing(manager, starts_on=JUNE, ends_on=JUNE + DAY))
    pay_enrolment(row, account)
    rented = assignments.assign_rented(row, kind("Jaquet"), centre, by=keeper)
    pay(rented.charge)
    cancellation.cancel_enrolment(row, by=account, reason=WIND)
    both = {row.charge_id: row.price_cents, rented.charge_id: 3000}
    assert {charge: amount for charge, amount, _status in proposals()} == both

    html = main_of(client_for(treasurer).get(LIST).content.decode())
    assert html.count(">Inscripció</td>") == 2 and "Lloguer de material: Jaquet" in html
    for proposal in RefundProposal.objects.all():
        client = client_for(treasurer)
        data = {"accio": "fes", "reason": WIND, "code": fresh_code(client)}
        response = client.post(decision_url("inscripcio", proposal), data)
        assert response.status_code == 302
    done = RefundRequest.objects.filter(status="done")
    assert dict(done.values_list("payment__charge", "amount_cents")) == both
    assert state(rented) == (A.CANCELLED, C.CANCELLED)


def test_only_what_is_left_is_proposed(paid, manager, keeper, treasurer):  # noqa: F811
    (payment,) = charges.active_payments(paid.charge)
    refunds.refund(payment, 1000, reason="Una part.", key=uuid4(), by=treasurer)
    by_hand(paid, manager, keeper)
    assert proposals() == [(paid.charge_id, 2000, P.PROPOSED)]


def test_a_discarded_proposal_does_not_come_back(paid, manager, keeper, treasurer):  # noqa: F811
    by_hand(paid, manager, keeper)
    cancellation.decide_refund(
        RefundProposal.objects.get(), approve=False, note="Ja està parlat.", by=treasurer
    )
    activity_cancelled(paid, manager, keeper)
    rental_charges.void_for(paid, WIND, by=keeper)
    assert proposals() == [(paid.charge_id, 3000, P.REJECTED)]


@pytest.mark.parametrize(
    "use",
    [
        [handover.deliver],
        [handover.deliver, handover.give_back],
        [handover.mark_not_used],
    ],
)
def test_what_was_not_released_leaves_no_proposal(paid, manager, keeper, treasurer, use):  # noqa: F811
    """El pla no diu què passa amb el lloguer ja lliurat, retornat o no fet servir."""
    for step in use:
        step(paid, by=keeper)
    activity_cancelled(paid, manager, keeper)
    assert paid.status != A.CANCELLED and state(paid)[1] == C.PAID
    assert proposals() == []


@pytest.mark.parametrize(
    ("result", "status", "expected"), [("paid", C.PAID, 1), ("expired", C.CANCELLED, 0)]
)
def test_a_rental_being_paid_when_it_is_cancelled(
    rent, manager, keeper, result, status, expected  # noqa: F811
):  # fmt: skip
    checkout.start_payment(rent.charge, PaymentAttempt.Method.BIZUM, account_of(rent.charge))
    by_hand(rent, manager, keeper)
    queue()  # encara es paga: s'espera
    assert state(rent) == (A.CANCELLED, C.PENDING) and proposals() == []

    notify(PaymentAttempt.objects.get(charge=rent.charge), status=result, event_id="ev-lloguer")
    run_queue()
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=rent.charge_id):
        events.deliver(event.pk)
    queue()
    assert state(rent) == (A.CANCELLED, status)
    assert proposals() == [(rent.charge_id, 3000, P.PROPOSED)] * expected


# --- El càrrec que queda pendent (P-1258 A) -------------------------------------------------------


@pytest.fixture(params=[by_hand, enrolment_cancelled])
def not_charged(request, rent, manager, keeper, treasurer):  # noqa: F811
    """Cancel·lat amb el pagament «a revisar», i el tresorer comprova que no es va cobrar."""
    attempt = review(rent.charge)
    request.param(rent, manager, keeper)
    queue()  # encara no se sap: s'espera
    assert not refunds.charges_to_void().exists()
    reviews.close(attempt, outcome="failed", note="No consta cobrat.", by=treasurer)
    assert state(rent) == (A.CANCELLED, C.PENDING)
    return rent


def test_a_rental_that_was_not_charged_is_not_paid_and_is_voided(not_charged):
    assert nobody_pays(not_charged.charge) and proposals() == []
    queue()
    assert state(not_charged) == (A.CANCELLED, C.CANCELLED) and proposals() == []


def test_the_error_of_one_does_not_stop_the_others(
    rent, keeper, centre, breaks_the_first, caplog  # noqa: F811
):  # fmt: skip
    """MAN-92 (ENC-183): cada càrrec d'un lloguer cancel·lat s'anul·la per separat."""
    who = enrolled(rent.activity, "Segona")
    assignments.assign_rented(who, kind("Jaquet"), centre, by=keeper, session=rent.session)
    EquipmentAssignment.objects.update(status=A.CANCELLED)  # el pagament en curs ja ha acabat
    broken = breaks_the_first(rental_charges, "void_for", lambda row: row.pk)
    with pytest.raises(RuntimeError, match="Error inventat"):
        rental_charges.retry_voids()
    left = dict(EquipmentAssignment.objects.values_list("pk", "charge__status"))
    assert left.pop(broken[0]) == C.PENDING and [*left.values()] == [C.CANCELLED]
    assert f"lloguer {broken[0]}" in caplog.text


def test_the_treasurer_does_not_have_to_wait_for_it(not_charged, treasurer):
    client, url = client_for(treasurer), decision_url("carrec", not_charged.charge)
    page = main_of(html.unescape(client.get(LIST).content.decode()))
    assert page.count(">Càrrec que ja no s'ha de pagar</td>") == 1
    assert "Lloguer de material: Jaquet" in page
    assert client.post(url, {"accio": "anulla", "reason": "No ha arribat."}).status_code == 302
    assert state(not_charged) == (A.CANCELLED, C.CANCELLED)


@pytest.fixture
def undone(rent, manager, keeper, treasurer):  # noqa: F811
    """Pagat amb una transferència mal casada, cancel·lat, i la conciliació desfeta després."""
    done = match(rent.charge, treasurer)
    by_hand(rent, manager, keeper)
    reconciliation.undo(done, reason=WHY, by=treasurer)
    return rent


def test_once_undone_only_the_treasurer_decides(undone, treasurer):
    queue()
    redeliver(undone.charge)  # l'avís del pagament desfet, repetit o tard
    assert state(undone) == (A.CANCELLED, C.PENDING) and nobody_pays(undone.charge)
    assert list(refunds.charges_to_void()) == [undone.charge]
    refunds.void_charge(undone.charge, reason="No ha arribat.", by=treasurer)
    assert state(undone) == (A.CANCELLED, C.CANCELLED)


@pytest.mark.parametrize("discarded", [True, False])
def test_the_right_transfer_leaves_one_proposal(undone, treasurer, discarded):
    if discarded:
        cancellation.decide_refund(
            RefundProposal.objects.get(), approve=False, note="Desfet.", by=treasurer
        )
    match(undone.charge, treasurer)
    redeliver(undone.charge)
    assert state(undone) == (A.CANCELLED, C.PAID)
    assert proposals() == [(undone.charge_id, 3000, P.PROPOSED)]
    cancellation.decide_refund(
        RefundProposal.objects.get(), approve=True, note="Cancel·lat.", by=treasurer
    )
    redeliver(undone.charge)
    assert RefundRequest.objects.filter(payment__charge=undone.charge, status="done").count() == 1
    assert state(undone) == (A.CANCELLED, C.CANCELLED)


def test_a_charge_that_also_pays_a_rental_in_use_is_still_owed(rent, keeper):  # noqa: F811
    """Avui cada lloguer té el seu càrrec; si mai en comparteixen un, mana el que es fa servir."""
    in_use = EquipmentAssignment.objects.get(pk=rent.pk)
    in_use.pk = None
    in_use.save(force_insert=True)
    handover.cancel(rent, by=keeper, reason=WIND)
    queue()
    assert state(rent) == (A.CANCELLED, C.PENDING) and not charges.unpayable([rent.charge_id])
    pay(rent.charge)
    redeliver(rent.charge)
    assert proposals() == []


def test_paying_a_rental_in_use_proposes_nothing(paid):
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=paid.charge_id):
        events.deliver(event.pk)
    assert state(paid) == (A.PLANNED, C.PAID) and proposals() == []


class TestSimultaneous(CommittedDataTestCase):
    def test_a_payment_that_arrives_while_it_is_cancelled_is_not_lost(self):
        """Qui cancel·la espera el pagament i en deixa la proposta, en lloc de fallar."""
        courses, gear, treasurer = (
            _committed_admin(role)
            for role in (
                Role.Code.COURSES_MANAGER, Role.Code.EQUIPMENT_MANAGER, Role.Code.TREASURER,
            )
        )  # fmt: skip
        place = DiveCentre.objects.create(name="Centre inventat")
        CentreRate.objects.create(
            centre=place, label="Jaquet", equipment_type=kind("Jaquet"), cost_cents=2500,
            member_price_cents=3000, valid_from=JUNE, created_by=gear,
        )  # fmt: skip
        with mock.patch.object(rental_charges, "enabled", return_value=True):
            row = assignments.assign_rented(
                enrolled(outing(courses)), kind("Jaquet"), place, by=gear
            )
        arriving = threading.Event()

        def payment():
            with transaction.atomic():
                charges.record_payment(
                    row.charge, method=Payment.Method.TRANSFER, origin="reconciliation",
                    by=treasurer,
                )  # fmt: skip
                arriving.set()
                time.sleep(1)

        def cancel():
            arriving.wait(20)
            handover.cancel(row, by=gear, reason=WIND)

        run_together([payment, cancel])
        assert state(row) == (A.CANCELLED, C.PAID)
        assert proposals() == [(row.charge_id, 3000, P.PROPOSED)]
