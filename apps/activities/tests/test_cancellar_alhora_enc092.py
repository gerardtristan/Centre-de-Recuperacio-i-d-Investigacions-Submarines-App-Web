"""ENC-092: cancel·lar una activitat mentre algú s'hi inscriu o paga. Cap inscripció no queda viva
ni cap pagament sense proposta de devolució (RN-M02-13 i RN-M02-37; P-M02-D, pas 4), i tothom
bloqueja primer l'activitat i després les inscripcions (RN-M02-07). Només dades inventades."""

import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext

from apps.activities import (
    cancellation,
    certificates,
    deadlines,
    enrolment,
    leave_requests,
    reinforcement,
    services,
    states,
    waitlist,
)
from apps.activities import charges as activity_charges
from apps.activities.models import Activity, CourseOutcome, Enrolment, RefundProposal
from apps.core import audit, charges, events
from apps.core.models import AuditEntry, Charge, Event, OutgoingEmail, Payment, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import CommittedDataTestCase, run_together

from . import test_reinforcement as reinforcements
from . import test_sollicituds_baixa_p1136 as leaves
from .helpers import BEFORE_DEADLINE, a_member, an_open_outing, moment
from .test_cancellation import enrol, fresh, provider  # noqa: F401 (provider: autouse)
from .test_certificates import course as finished_course  # noqa: F401 (fixture)
from .test_enrolment import _committed_manager
from .test_reinforcement import course as current_course  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
NOW = BEFORE_DEADLINE
S = Enrolment.Status
REASON = "Mala mar (inventat)."
SYSTEM = audit.system("proves-enc-092")
LATE = moment(2027, 6, 10, 19)  # el termini de pagament ja ha passat, la data límit no


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def record_payment(row):
    """El 05b confirma el pagament, i després la cua lliura l'esdeveniment."""
    charge = Charge.objects.get(pk=row.charge_id)
    charges.record_payment(charge, method=Payment.Method.CARD, origin="provider", by=SYSTEM)
    return Event.objects.get(name=events.CHARGE_PAID, payload__charge=charge.pk)


class TestCancellingTogether(CommittedDataTestCase):
    def test_an_enrolment_made_while_the_activity_is_cancelled_is_cancelled_too(self):
        manager = _committed_manager()
        outing, account = an_open_outing(manager), a_member("Primera")
        inside = threading.Event()

        def enrols():
            with transaction.atomic():
                enrolment.enrol(outing, account.person, channel="account", actor=account, now=NOW)
                inside.set()
                time.sleep(0.5)  # encara sense confirmar: qui cancel·la s'ha d'esperar

        def cancels():
            inside.wait(20)
            cancellation.cancel_activity(outing, by=manager, reason=REASON, now=NOW)

        run_together([enrols, cancels])

        row = Enrolment.objects.get()
        assert Activity.objects.get(pk=outing.pk).status == Activity.Status.CANCELLED
        assert (row.status, row.cancelled_reason) == (S.CANCELLED, REASON)
        assert row.charge.status == Charge.Status.CANCELLED  # ja no es pot pagar

    def test_whoever_wins_nobody_stays_enrolled(self):
        manager = _committed_manager()

        def enrols(outing, account):
            try:
                enrolment.enrol(outing, account.person, channel="account", actor=account, now=NOW)
            except enrolment.ActivityNotOpen:
                return "tancada"

        for _ in range(4):
            outing, accounts = an_open_outing(manager), [a_member(f"Sòcia{n}") for n in range(3)]
            run_together(
                [lambda o=outing, a=account: enrols(o, a) for account in accounts]
                + [
                    lambda o=outing: cancellation.cancel_activity(
                        o, by=manager, reason=REASON, now=NOW
                    )
                ]
            )
            assert not Enrolment.objects.filter(activity=outing, status__in=Enrolment.LIVE).exists()
        assert not Charge.objects.filter(status=Charge.Status.PENDING).exists()


# --- Un pagament que arriba mentre es cancel·la, o després ----------------------------------------


def test_a_payment_that_arrives_while_cancelling_leaves_a_proposal(manager, monkeypatch):
    """El càrrec es paga quan ja s'han llegit les inscripcions: abans s'anul·lava, pagat i tot."""
    outing = an_open_outing(manager)
    row, _account = enrol(outing)
    real = cancellation._emit_enrolment

    def paid_meanwhile(enrolment, **kwargs):
        record_payment(enrolment)
        real(enrolment, **kwargs)

    monkeypatch.setattr(cancellation, "_emit_enrolment", paid_meanwhile)
    (proposal,) = cancellation.cancel_activity(outing, by=manager, reason=REASON, now=NOW)

    (row,) = fresh(row)
    assert (row.status, row.charge.status) == (S.CANCELLED, Charge.Status.PAID)
    assert (proposal.enrolment, proposal.amount_cents) == (row, 4500)


def test_a_payment_that_arrives_while_expiring_is_not_cancelled(manager, monkeypatch):
    outing = an_open_outing(manager)
    rows = [enrol(outing)[0] for _ in range(2)]
    real, paid = deadlines.enrolments.change_status, []

    def other_pays(row, *args, **kwargs):
        if not paid:
            paid.append(next(r for r in rows if r.pk != row.pk))
            record_payment(paid[0])
        real(row, *args, **kwargs)

    monkeypatch.setattr(deadlines.enrolments, "change_status", other_pays)
    deadlines.run_deadlines(now=LATE)

    (row,) = fresh(*paid)
    assert (row.status, row.charge.status) == (S.PENDING_PAYMENT, Charge.Status.PAID)
    activity_charges.on_charge_paid(Event.objects.get(name=events.CHARGE_PAID))
    assert fresh(row)[0].status == S.CONFIRMED


def test_a_paid_enrolment_of_a_cancelled_activity_is_never_confirmed(manager):
    """Si, malgrat tot, en queda una de viva, el pagament no la confirma en silenci."""
    outing = an_open_outing(manager)
    row, _account = enrol(outing)
    Person.objects.filter(pk=row.person_id).update(contact_email="socia@example.org")
    states.cancel(outing, by=manager, reason=REASON, now=NOW)  # sense les inscripcions
    event = record_payment(row)

    for _twice in range(2):
        assert activity_charges.on_charge_paid(event) is None

    (row,) = fresh(row)
    assert (row.status, row.cancelled_reason, row.cancelled_by) == (S.CANCELLED, REASON, None)
    proposal = RefundProposal.objects.get()
    assert (proposal.enrolment, proposal.amount_cents, proposal.reason) == (row, 4500, REASON)
    assert not AuditEntry.objects.filter(action=activity_charges.CONFIRMED).exists()
    sent = OutgoingEmail.objects.filter(to_address="socia@example.org", body_text__contains=REASON)
    assert sent.count() == 1


# --- El que es decideix després d'esperar l'activitat -------------------------------------------


def cancelled_while_waiting(monkeypatch, module, row):
    """La inscripció es cancel·la just abans que `module` aconsegueixi bloquejar l'activitat."""
    real = module.enrolments.lock

    def lock(activity):
        Enrolment.objects.filter(pk=row.pk).update(status=S.CANCELLED, cancelled_reason=REASON)
        return real(activity)

    monkeypatch.setattr(module.enrolments, "lock", lock)


def test_no_reinforcement_charge_for_an_enrolment_cancelled_meanwhile(
    current_course,  # noqa: F811
    monkeypatch,
):
    course, before = current_course, Charge.objects.count()
    proposal, data = reinforcements.propose(course), reinforcements.classes(course, 2)
    cancelled_while_waiting(monkeypatch, reinforcement, course.student)
    with pytest.raises(ValidationError, match="ja no és confirmada"):
        reinforcement.confirm(proposal, by=course.manager, sessions_data=data)
    assert Charge.objects.count() == before


def test_no_answer_to_a_leave_request_cancelled_meanwhile(make_admin, manager, monkeypatch):  # noqa: F811
    leave, _account = leaves.ask(manager)
    cancelled_while_waiting(monkeypatch, leave_requests, leave.enrolment)
    with pytest.raises(ValidationError, match="ja està tancada"):
        leaves.decide(leave, make_admin(Role.Code.SECRETARY), accept=False)


# --- Primer l'activitat, després les inscripcions -----------------------------------------------


def locked_tables(run):
    """Les taules `activity` i `enrolment` que `run` bloqueja, per ordre."""
    with CaptureQueriesContext(connection) as captured:
        run()
    found = []
    for sql in (query["sql"] for query in captured):
        for name in ("activity", "enrolment"):
            if "FOR UPDATE" in sql and f'FROM "activities_{name}"' in sql:
                found.append(name)
    return found


def waiting(manager):
    """Una sortida amb una plaça, pendent de pagament, i algú a la llista d'espera."""
    outing = an_open_outing(manager, max_places=1)
    return outing, enrol(outing)[0], enrol(outing)[0]


def offered(manager):
    outing, first, second = waiting(manager)
    cancellation.cancel_enrolment(first, by=manager, reason=REASON, now=NOW)
    return outing, fresh(second)[0]


def paying(manager, request):
    _outing, row, _second = waiting(manager)
    event = record_payment(row)
    return lambda: activity_charges.on_charge_paid(event)


def cancelling_activity(manager, request):
    outing, *_rows = waiting(manager)
    return lambda: cancellation.cancel_activity(outing, by=manager, reason=REASON, now=NOW)


def cancelling_enrolment(manager, request):
    _outing, row, _second = waiting(manager)
    return lambda: cancellation.cancel_enrolment(row, by=manager, reason=REASON, now=NOW)


def expiring(manager, request):
    waiting(manager)
    return lambda: deadlines.run_deadlines(now=LATE)


def accepting(manager, request):
    _outing, row = offered(manager)
    return lambda: deadlines.accept_offer(row, actor=manager, now=NOW)


def moving(manager, request):
    outing, _row, second = waiting(manager)
    enrol(outing)
    return lambda: waitlist.move(second, 2, by=manager, reason=REASON)


def answering(manager, request):
    leave, _account = leaves.ask(manager)
    secretary = request.getfixturevalue("make_admin")(Role.Code.SECRETARY)
    return lambda: leaves.decide(leave, secretary, accept=True)


def reinforcing(manager, request):
    course = request.getfixturevalue("current_course")
    proposal, data = reinforcements.propose(course), reinforcements.classes(course, 2)
    return lambda: reinforcement.confirm(proposal, by=course.manager, sessions_data=data)


def certifying(manager, request):
    course = request.getfixturevalue("finished_course")
    certificates.record_outcome(course.student, result=CourseOutcome.Result.PASS, by=course.teacher)
    return lambda: certificates.issue(course.student, by=course.manager)


@pytest.mark.parametrize(
    "case",
    [
        paying, cancelling_activity, cancelling_enrolment, expiring, accepting, moving, answering,
        reinforcing, certifying,
    ],
)  # fmt: skip
def test_the_activity_is_always_locked_before_its_enrolments(case, manager, request):
    order = locked_tables(case(manager, request))
    assert "enrolment" in order and order[0] == "activity"


def test_lowering_the_places_locks_the_activity(manager):
    outing, _row, _second = waiting(manager)
    order = locked_tables(lambda: services.update_activity(outing, by=manager, max_places=5))
    assert order[0] == "activity"
