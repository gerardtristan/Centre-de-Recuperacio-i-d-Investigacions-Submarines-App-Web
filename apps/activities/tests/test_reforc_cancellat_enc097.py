"""ENC-097: els càrrecs de les classes de reforç segueixen la inscripció quan es cancel·la
(RN-M02-12, 13, 15 i 37; P-M02-D passos 3 i 4). Abans es quedaven pendents i es podien pagar, o
pagats sense cap proposta de devolució. Només dades inventades."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.accounts.models import Account
from apps.activities import cancellation, closing, leave_requests, reinforcement
from apps.activities.models import Enrolment, LeaveRequest, RefundProposal
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Charge, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.margins.services import activity_margin
from apps.payments import attempts, checkout
from apps.payments.models import PaymentAttempt, RefundRequest
from apps.payments.tests.test_processing import notify, run_queue
from apps.payments.tests.test_refund_screens import LIST
from apps.treasury.tests.test_views import client_for

from .helpers import BEFORE_DEADLINE, moment
from .test_cancellation import fresh, provider  # noqa: F401 (provider: autouse)
from .test_reinforcement import classes, confirmed, course, propose  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
C, P = Charge.Status, RefundProposal.Status
WIND = "Vent fort (inventat)."
DURING = moment(2027, 6, 21, 12)  # la primera classe de reforç ja s'ha fet; la segona, no


def account_of(charge):
    return Account.objects.get(person=charge.person, kind=Account.Kind.PERSONAL)


def pay(charge):
    checkout.start_payment(charge, PaymentAttempt.Method.CARD, account_of(charge))
    attempt = PaymentAttempt.objects.get(charge=charge)
    notify(attempt, event_id=f"ev-{attempt.pk}")
    run_queue()


@pytest.fixture
def extra(course):  # noqa: F811
    """El càrrec, de 30 €, del reforç confirmat d'un alumne que ja ha pagat el curs."""
    pay(course.student.charge)
    proposal = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    )
    return proposal.charge


def cancel_course(course, now=BEFORE_DEADLINE):  # noqa: F811
    return cancellation.cancel_activity(course.activity, by=course.manager, reason=WIND, now=now)


def leave(course, now, make_admin):  # noqa: F811
    """El club accepta la baixa que ha demanat l'alumne."""
    request = LeaveRequest.objects.create(enrolment=course.student, reason="Motiu inventat.")
    leave_requests.decide(
        request, accept=True, reason="D'acord.", by=make_admin(Role.Code.SECRETARY), now=now
    )


def proposed():
    return {p.charge_id: p.amount_cents for p in RefundProposal.objects.all()}


# --- El club cancel·la el curs --------------------------------------------------------------------


@pytest.mark.parametrize("now", [BEFORE_DEADLINE, DURING])  # amb una classe feta, també
def test_a_pending_reinforcement_is_voided_and_cannot_be_paid(course, extra, now):  # noqa: F811
    cancel_course(course, now)
    (extra,) = fresh(extra)
    assert (extra.status, extra.cancel_reason) == (C.CANCELLED, WIND)
    assert proposed() == {course.student.charge_id: course.student.charge.amount_cents}
    assert not any("reforç" in reason for reason in closing.closing_blockers(course.activity))
    with pytest.raises(attempts.ChargeNotPayable):
        checkout.start_payment(extra, PaymentAttempt.Method.CARD, account_of(extra))


def test_a_paid_reinforcement_has_its_own_proposal_and_its_own_refund(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    pay(extra)
    main = course.student.charge
    assert len(cancel_course(course)) == 2
    assert proposed() == {main.pk: main.amount_cents, extra.pk: 3000}
    assert "Hi ha 2 propostes de devolució sense fer." in closing.closing_blockers(course.activity)

    treasurer = make_admin(Role.Code.TREASURER)
    html = main_of(client_for(treasurer).get(LIST).content.decode())
    assert "2 propostes de devolució" in html and extra.concept in html

    for proposal in RefundProposal.objects.all():
        cancellation.decide_refund(proposal, approve=True, note="Vent.", by=treasurer)
    done = RefundRequest.objects.values_list("payment__charge", "amount_cents")
    assert dict(done) == {main.pk: main.amount_cents, extra.pk: 3000}
    assert {charge.status for charge in fresh(main, extra)} == {C.CANCELLED}
    assert closing.closing_blockers(course.activity) == []


def test_all_the_charges_are_locked_at_once_and_in_order(course, extra):  # noqa: F811
    """Com qui casa una transferència de diversos càrrecs: no s'esperen l'un a l'altre."""
    other = confirmed(course.activity, "Una altra")
    with CaptureQueriesContext(connection) as queries:
        cancel_course(course)
    locks = [q["sql"] for q in queries if "FOR UPDATE" in q["sql"]]
    first = next(sql for sql in locks if 'FROM "core_charge"' in sql)
    assert 'ORDER BY "core_charge"."id"' in first
    assert all(str(pk) in first for pk in (course.student.charge_id, extra.pk, other.charge_id))


@pytest.mark.parametrize(
    ("result", "status", "amounts"), [("paid", C.PAID, [3000]), ("expired", C.CANCELLED, [])]
)
def test_rn_m02_37_a_reinforcement_being_paid_waits_for_its_attempt(
    course,  # noqa: F811
    extra,
    result,
    status,
    amounts,
):
    checkout.start_payment(extra, PaymentAttempt.Method.BIZUM, account_of(extra))
    attempt = PaymentAttempt.objects.get(charge=extra)
    cancel_course(course)
    (row, extra) = fresh(course.student, extra)
    assert (row.status, extra.status) == (Enrolment.Status.CANCELLED, C.PENDING)
    assert cancellation.retry_pending_voids() == 0  # encara en curs
    assert Enrolment.objects.get(pk=row.pk).void_pending_since == BEFORE_DEADLINE

    notify(attempt, status=result, event_id=f"ev-{attempt.pk}")
    run_queue()
    assert cancellation.retry_pending_voids() == 1
    assert cancellation.retry_pending_voids() == 0  # idempotent

    (row, extra) = fresh(row, extra)
    assert (row.void_pending_since, extra.status) == (None, status)
    rest = RefundProposal.objects.exclude(charge=row.charge)
    assert list(rest.values_list("amount_cents", flat=True)) == amounts


# --- L'alumne es dona de baixa ---------------------------------------------------------------


def test_leaving_before_any_class_voids_the_pending_reinforcement(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    leave(course, moment(2027, 6, 14, 12), make_admin)
    assert fresh(extra)[0].status == C.CANCELLED
    assert list(proposed()) == [course.student.charge_id]


def test_leaving_after_a_class_does_not_forgive_the_reinforcement(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    """P-1253: ningú no perd ni torna diners sense que ho decideixi una persona."""
    leave(course, DURING, make_admin)
    assert fresh(extra)[0].status == C.PENDING
    assert "Hi ha 1 càrrec de reforç sense pagar." in closing.closing_blockers(course.activity)
    assert course.student.charge_id in proposed() and extra.pk not in proposed()


def test_leaving_with_the_reinforcement_paid_asks_the_treasurer(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    pay(extra)
    leave(course, DURING, make_admin)
    assert proposed()[extra.pk] == 3000 and fresh(extra)[0].status == C.PAID
    assert set(RefundProposal.objects.values_list("status", flat=True)) == {P.PROPOSED}


def test_rn_m09_06_the_forecast_only_counts_the_reinforcement_of_who_is_in(course, extra):  # noqa: F811
    pay(extra)
    price = course.student.price_cents
    assert activity_margin(course.activity).income_enrolments_cents == price + 3000
    cancel_course(course)  # la devolució encara és per decidir
    assert activity_margin(course.activity).income_enrolments_cents == 0


# --- L'esborrat RGPD ------------------------------------------------------------------------


def test_the_reason_leaves_the_log_of_the_reinforcement_charge_too(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    """P-1138 B: el motiu de cancel·lar és text lliure, també al registre d'aquest càrrec."""
    cancel_course(course)
    entry = AuditEntry.objects.get(target_type="core.charge", target_id=extra.pk, reason=WIND)
    person = core_privacy.anonymise_person(
        course.student.person, by=make_admin(Role.Code.ADMINISTRATOR)
    )
    assert AuditEntry.objects.get(pk=entry.pk).reason == person.anonymous_ref
