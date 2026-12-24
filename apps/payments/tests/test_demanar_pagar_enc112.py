# ruff: noqa: F811
"""ENC-112, tercera part (RN-M05b-04 i 09): cap avís ni correu no demana pagar mentre un altre
cobrament és en curs o «a revisar». Només dades inventades."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.activities.tests.test_cancellation import provider  # noqa: F401 (autouse)
from apps.core import audit, guest_links
from apps.core.models import Notice, OutgoingEmail
from apps.core.tests.conftest import make_admin  # noqa: F401
from apps.payments import checkout, transfer_reminders
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.models import ReviewCode
from apps.payments.providers import base
from apps.payments.tests.test_guest_payment import charge, configured, link  # noqa: F401
from apps.payments.tests.test_no_double_charge_enc091 import build, club, fee, signer, text  # noqa: F401
from apps.payments.tests.test_processing import notify, run_queue, transit  # noqa: F401
from apps.payments.tests.test_review_closed_enc112 import (  # noqa: F401
    AGAIN,
    S,
    card,
    close,
    treasurer,
    with_address,
)
from apps.payments.tests.test_under_review_enc102 import member, own  # noqa: F401

pytestmark = pytest.mark.django_db
SYSTEM = audit.system("proves-revisio")


# --- A qui s'avisa quan es tanca com a «Fallit» -----------------------------------------------


def late_card(link, between):
    """La targeta falla, comença un altre cobrament (`between`) i llavors el banc la confirma."""
    checkout.start_payment(link.charge, "card", link)
    first = Attempt.objects.get(charge=link.charge)
    notify(first, base.DENIED)
    run_queue()
    between()
    notify(first, base.PAID, event_id="tard")
    run_queue()
    first.refresh_from_db()
    assert (first.status, first.review_code) == (S.TO_REVIEW, ReviewCode.IN_FLIGHT)
    return first


def test_nobody_is_told_to_pay_with_a_debit_at_the_bank(fee, club, treasurer, transit):
    """La quota ha entrat en una remesa: el banc la cobrarà d'aquí a uns dies."""
    own_link = guest_links.create(fee.charge.person, fee.charge, by=SYSTEM)
    first = late_card(own_link, lambda: build(treasurer))
    before = OutgoingEmail.objects.filter(template="enllac-convidat").count()
    close(first, treasurer)
    assert Attempt.objects.get(method="direct_debit").status == S.SENT_TO_BANK
    assert not Notice.objects.filter(title=AGAIN).exists()
    assert OutgoingEmail.objects.filter(template="enllac-convidat").count() == before


def test_nor_with_a_bizum_in_progress(member, own, transit, treasurer):
    member.post(reverse("payments:pay_card", args=[own.pk]))
    first = Attempt.objects.get()
    notify(first, base.DENIED)
    run_queue()
    member.post(reverse("payments:pay_bizum", args=[own.pk]))
    notify(first, base.PAID, event_id="tard")
    run_queue()
    first.refresh_from_db()
    assert first.status == S.TO_REVIEW
    close(first, treasurer)
    assert checkout.payment_status(own).state == checkout.IN_PROGRESS
    assert not Notice.objects.filter(title=AGAIN).exists()


def test_nor_a_guest_with_a_bizum_in_progress(link, treasurer, transit):
    def bizum():
        checkout.start_payment(link.charge, "bizum", link)

    first = late_card(link, bizum)
    before = OutgoingEmail.objects.count()
    close(first, treasurer)
    assert checkout.payment_status(link.charge).state == checkout.IN_PROGRESS
    assert OutgoingEmail.objects.count() == before


# --- El recordatori de la transferència, mentre es revisa la targeta ----------------------------


def test_no_reminder_asks_to_pay_while_it_is_under_review(card, own, settings):
    """RN-M05b-04: «No tornis a pagar: ho revisem»."""
    with_address(own.person)
    transfer_reminders.send_due(now=timezone.now() + timedelta(days=61))
    assert checkout.payment_status(own).state == checkout.CARD_REVIEW
    assert not OutgoingEmail.objects.filter(template=transfer_reminders.TEMPLATE).exists()
