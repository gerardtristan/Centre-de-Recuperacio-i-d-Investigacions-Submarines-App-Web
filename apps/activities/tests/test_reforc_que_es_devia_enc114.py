# ruff: noqa: F811
"""ENC-114 b (MAN-69; RN-M02-15 i RN-M02-37): qui es dona de baixa devent un reforç ja començat,
amb un altre «a revisar», i després paga el que deu, no en rep cap proposta de devolució. Les
altres propostes surten com sempre. Només dades inventades."""

import datetime

import pytest
from django.utils import timezone

from apps.activities import cancellation, reinforcement
from apps.activities.models import Enrolment, RefundProposal
from apps.core.models import Charge
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments import reviews
from apps.payments.tests.test_processing import run_queue
from apps.payments.tests.test_under_review_enc102 import review

from .test_cancellation import fresh, provider  # noqa: F401 (provider: autouse)
from .test_carrec_desfet_enc103 import match, treasurer  # noqa: F401 (fixture)
from .test_reforc_cancellat_enc097 import extra, leave, pay, proposed  # noqa: F401 (fixture)
from .test_reinforcement import classes, course, propose  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
C = Charge.Status


@pytest.fixture
def started(course, extra):
    """El reforç que l'alumne ja ha començat, amb el rellotge de debò: la primera classe, ahir."""
    first = course.student.reinforcement_sessions.order_by("starts_at").first()
    start = timezone.now() - datetime.timedelta(days=1)
    course.student.reinforcement_sessions.filter(pk=first.pk).update(
        starts_at=start, ends_at=start + datetime.timedelta(hours=1)
    )
    return extra


@pytest.fixture
def other(course, started):
    """Un segon reforç, encara per començar, amb el pagament «a revisar»."""
    data = classes(course, 6)[5:]
    charge = reinforcement.confirm(propose(course, 1), by=course.manager, sessions_data=data).charge
    return review(charge, "bizum")


def pay_by(how, charge, treasurer):
    pay(charge) if how == "card" else match(charge, treasurer)


def close(attempt, outcome, treasurer):
    reviews.close(attempt, outcome=outcome, note="Consta al proveïdor (inventat).", by=treasurer)
    run_queue()
    cancellation.retry_pending_voids()


HOW = pytest.mark.parametrize("how", ["card", "transfer"])


@HOW
@pytest.mark.parametrize(("outcome", "status"), [("paid", C.PAID), ("failed", C.CANCELLED)])
def test_what_was_owed_and_is_paid_later_is_not_proposed(
    course, started, other, make_admin, treasurer, how, outcome, status
):
    leave(course, timezone.now(), make_admin)
    main = course.student.charge
    assert proposed() == {main.pk: main.amount_cents}
    assert fresh(started)[0].status == C.PENDING  # es continua devent (P-1253)

    pay_by(how, started, treasurer)
    cancellation.retry_pending_voids()  # la tasca de la cua, amb l'altre encara «a revisar»
    assert fresh(started)[0].status == C.PAID
    assert Enrolment.objects.get(pk=course.student.pk).void_pending_since is not None
    assert started.pk not in proposed()

    close(other, outcome, treasurer)
    assert fresh(other.charge)[0].status == status
    assert Enrolment.objects.get(pk=course.student.pk).void_pending_since is None
    expected = {main.pk: main.amount_cents}
    if outcome == "paid":  # el que no havia començat sí que es proposa (RN-M02-37)
        expected[other.charge_id] = 3000
    assert proposed() == expected


@HOW
def test_paid_before_leaving_is_proposed_once(course, started, other, make_admin, treasurer, how):
    pay_by(how, started, treasurer)
    leave(course, timezone.now(), make_admin)
    assert proposed()[started.pk] == 3000
    proposal = RefundProposal.objects.get(charge=started)
    cancellation.decide_refund(proposal, approve=False, note="Ho deixa al club.", by=treasurer)
    close(other, "failed", treasurer)
    assert fresh(proposal)[0].status == RefundProposal.Status.REJECTED


def test_being_paid_when_leaving_is_proposed(course, started, other, make_admin, treasurer):
    """RN-M02-37: aquell pagament ja era en curs, com el que ja és pagat."""
    attempt = review(started, "card")
    leave(course, timezone.now(), make_admin)
    assert started.pk not in proposed()
    close(attempt, "paid", treasurer)
    assert proposed()[started.pk] == 3000


def test_a_failed_one_that_is_paid_later_is_not_proposed(
    course, started, other, make_admin, treasurer
):
    attempt = review(started, "card")
    leave(course, timezone.now(), make_admin)
    close(attempt, "failed", treasurer)
    assert fresh(started)[0].status == C.PENDING
    match(started, treasurer)
    cancellation.retry_pending_voids()
    assert fresh(started)[0].status == C.PAID and started.pk not in proposed()


def test_if_the_club_cancels_the_course_later_what_was_paid_is_proposed(
    course, started, other, make_admin, treasurer
):
    """RN-M02-13: si el curs es cancel·la, ningú no deu cap reforç."""
    leave(course, timezone.now(), make_admin)
    cancellation.cancel_activity(course.activity, by=course.manager, reason="Vent (inventat).")
    match(started, treasurer)
    assert proposed()[started.pk] == 3000
