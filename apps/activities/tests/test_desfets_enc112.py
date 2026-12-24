# ruff: noqa: F811
"""ENC-112, segona part (RN-T19, RN-M05b-09): la cua no anul·la un càrrec que ha de decidir el
tresorer, i cap correu no demana pagar el que ja no es deu. Només dades inventades."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.activities import cancellation, reinforcement
from apps.activities.models import Enrolment, RefundProposal
from apps.core import events
from apps.core.models import Charge, Event, OutgoingEmail, Person
from apps.core.tests.conftest import make_admin  # noqa: F401
from apps.payments import checkout, refunds, reviews, transfer_reminders
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_under_review_enc102 import review
from apps.treasury import reconciliation

from .test_cancellation import fresh, provider  # noqa: F401 (provider: autouse)
from .test_carrec_desfet_enc103 import match, treasurer  # noqa: F401
from .test_reforc_cancellat_enc097 import account_of, cancel_course, extra  # noqa: F401
from .test_reinforcement import classes, course, propose  # noqa: F401

pytestmark = pytest.mark.django_db
C, M = Charge.Status, PaymentAttempt.Method


@pytest.fixture
def main_undone_while_the_reinforcement_waits(course, treasurer):
    """El curs, pagat per transferència; el reforç, «a revisar». El club cancel·la el curs i el
    tresorer desfà la conciliació del curs, que era d'una altra persona."""
    main = course.student.charge
    done = match(main, treasurer)
    extra = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    ).charge
    attempt = review(extra, "bizum")
    cancel_course(course)
    assert Enrolment.objects.get(pk=course.student.pk).void_pending_since is not None
    reconciliation.undo(done, reason="Era d'una altra persona (inventat).", by=treasurer)
    assert [c.status for c in fresh(main, extra)] == [C.PENDING, C.PENDING]
    return main, attempt


def test_the_queue_does_not_void_what_the_treasurer_has_to_decide(
    main_undone_while_the_reinforcement_waits, treasurer
):
    """RN-T19: hi casa la transferència bona o l'anul·la ell, amb un motiu."""
    main, _attempt = main_undone_while_the_reinforcement_waits
    cancellation.retry_pending_voids()  # la tasca de cada 10 minuts
    assert fresh(main)[0].status == C.PENDING


def test_and_the_good_transfer_can_still_be_matched(
    main_undone_while_the_reinforcement_waits, treasurer
):
    main, _attempt = main_undone_while_the_reinforcement_waits
    cancellation.retry_pending_voids()
    match(main, treasurer)
    assert fresh(main)[0].status == C.PAID
    assert RefundProposal.objects.get(charge=main).status == "proposed"


def test_nor_when_the_reinforcement_ends_up_paid(
    main_undone_while_the_reinforcement_waits, treasurer
):
    main, attempt = main_undone_while_the_reinforcement_waits
    reviews.close(attempt, outcome="paid", note="Consta cobrat.", by=treasurer)
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=attempt.charge_id):
        events.deliver(event.pk)
    assert fresh(main)[0].status == C.PENDING


def reminders(charge):
    return OutgoingEmail.objects.filter(person=charge.person, template=transfer_reminders.TEMPLATE)


def announce(charge, settings):
    settings.CLUB_IBAN_TRANSFERENCIES = "ES0000000000000000000000"
    Person.objects.filter(pk=charge.person_id).update(contact_email="alumne@example.org")
    checkout.start_payment(charge, M.TRANSFER, account_of(charge))
    assert PaymentAttempt.objects.get(charge=charge, method=M.TRANSFER).status == "in_progress"


def month_later():
    transfer_reminders.send_due(now=timezone.now() + timedelta(days=61))


def test_a_voided_reinforcement_is_not_asked_for_a_month_later(course, extra, treasurer, settings):
    """ENC-104: el tresorer l'anul·la, i la transferència que s'havia anunciat no arriba mai."""
    announce(extra, settings)
    refunds.void_charge(extra, reason="No hi va anar (inventat).", by=treasurer)
    assert fresh(extra)[0].status == C.CANCELLED
    month_later()
    assert not reminders(extra).exists()


def test_a_live_one_is_reminded(course, extra, settings):
    announce(extra, settings)
    month_later()
    assert reminders(extra).exists()


def test_nor_the_one_of_a_cancelled_enrolment(course, settings):
    main = course.student.charge
    announce(main, settings)
    cancel_course(course)
    assert fresh(main)[0].status == C.CANCELLED
    month_later()
    assert not reminders(main).exists()
