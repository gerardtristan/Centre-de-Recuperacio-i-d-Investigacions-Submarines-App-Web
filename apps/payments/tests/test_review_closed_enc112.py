# ruff: noqa: F811
"""ENC-112 (decisió 132; RN-M05b-04, RN-M02-08): quan el tresorer tanca un pagament «a revisar», el
cobrat es pot apuntar encara que hi hagi una transferència anunciada, i amb el no cobrat el pagador
rep l'avís i torna a tenir tot el termini per pagar. Proveïdor fals. Només dades inventades."""

import datetime
import html

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.activities import cancellation, deadlines
from apps.activities.tests.test_deadlines import (  # noqa: F401 (`manager`, fixture)
    a_member,
    an_open_outing,
    enrol,
    fresh,
    manager,
)
from apps.core.models import Charge, Notice, OutgoingEmail, Payment, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members.fee_rules import local_today
from apps.members.tests.test_inici_que_has_de_fer_dx222 import (  # noqa: F401
    member_client,
    page,
    supplement,
    todo,
)
from apps.payments import checkout, reviews
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.models import ReviewClosure, ReviewCode
from apps.payments.providers import base
from apps.payments.tests.test_guest_payment import (  # noqa: F401
    EMAIL,
    charge,
    configured,
    guest,
    guest_charge,
    link,
)
from apps.payments.tests.test_processing import notify, run_queue, transit  # noqa: F401
from apps.payments.tests.test_under_review_enc102 import DONT_PAY, member, own, review  # noqa: F401
from apps.treasury import reconciliation
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
S, C = Attempt.Status, Charge.Status
NOTE = "Comprovat al proveïdor (prova)."
AGAIN = "Ja pots tornar a pagar"
HOUR = datetime.timedelta(hours=1)


@pytest.fixture
def treasurer(make_admin):
    return make_admin(Role.Code.TREASURER)


def with_address(person):
    person.contact_email = EMAIL
    person.save()


def close(attempt, treasurer, outcome="failed"):
    return reviews.close(attempt, outcome=outcome, note=NOTE, by=treasurer)


@pytest.fixture
def card(member, own, transit):
    """La targeta falla, el soci tria la transferència i llavors el banc confirma la targeta."""
    member.post(reverse("payments:pay_card", args=[own.pk]))
    attempt = Attempt.objects.get()
    notify(attempt, base.DENIED)
    run_queue()
    member.post(reverse("payments:pay_transfer", args=[own.pk]))
    notify(attempt, base.PAID, event_id="tard")
    run_queue()
    attempt.refresh_from_db()
    assert (attempt.status, transfer().status) == (S.TO_REVIEW, S.IN_PROGRESS)
    return attempt


def transfer():
    return Attempt.objects.get(method="transfer")


# --- 1. El que s'ha cobrat es pot apuntar ---------------------------------------------------------


def test_the_charged_card_is_recorded_and_the_announced_transfer_is_left(card, own, treasurer):
    close(card, treasurer, "paid")
    assert fresh(own)[0].status == C.PAID
    assert Payment.objects.get().method == "card"
    assert transfer().status == S.ABANDONED
    assert not Notice.objects.filter(title=AGAIN).exists()


def test_not_if_the_bank_already_brings_that_transfer(card, own, treasurer):
    """Potser han entrat els dos: primer es decideix la línia, i no es toca res."""
    (line,) = lines(treasurer, (own.amount_cents, f"TRANSF {ref(own)}"))
    url = reverse("administration:payments_review_close", args=[card.pk])
    answer = client_for(treasurer).post(url, {"outcome": "paid", "note": NOTE})
    assert "El banc ja porta una transferència d'aquest càrrec" in html.unescape(answer.text)
    assert (fresh(own, card)[0].status, card.status) == (C.PENDING, S.TO_REVIEW)
    assert transfer().status == S.IN_PROGRESS and not ReviewClosure.objects.exists()

    reconciliation.confirm(line, by=treasurer)  # la transferència paga; la targeta sobra
    close(card, treasurer)
    assert Payment.objects.get().method == "transfer"
    assert not Notice.objects.filter(title=AGAIN).exists()


def test_not_charged_the_member_can_leave_the_transfer(card, own, member, treasurer):
    close(card, treasurer)
    assert transfer().status == S.IN_PROGRESS  # encara es pot fer
    member.post(reverse("payments:pay_card", args=[own.pk]))
    assert transfer().status == S.ABANDONED
    assert Attempt.objects.latest("pk").status == S.IN_PROGRESS


def test_two_attempts_under_review_are_decided_one_by_one(own, treasurer, transit):
    first, second = review(own, "card"), review(own, "bizum")
    with pytest.raises(reviews.PaidRefused, match="per revisar"):
        close(first, treasurer, "paid")
    close(second, treasurer)
    assert checkout.payment_status(own).state == checkout.CARD_REVIEW
    assert not Notice.objects.exists()  # encara no pot pagar
    close(first, treasurer, "paid")
    assert fresh(own)[0].status == C.PAID and Payment.objects.count() == 1


# --- 2. El que no s'ha cobrat es pot tornar a pagar -----------------------------------------------


def test_the_member_is_told(own, treasurer, personal_account):
    close(review(own), treasurer)
    [notice] = Notice.objects.all()
    assert (notice.account, notice.title) == (personal_account, AGAIN)
    assert own.concept in notice.text and "no s'ha cobrat" in notice.text
    assert notice.url == reverse("payments:charge", args=[own.pk])


def test_a_guest_gets_a_link_that_works(link, treasurer):
    before = OutgoingEmail.objects.count()
    close(review(link.charge), treasurer)
    mail = OutgoingEmail.objects.latest("pk")
    assert OutgoingEmail.objects.count() == before + 1
    assert (mail.template, mail.to_address) == ("enllac-convidat", EMAIL)
    link.refresh_from_db()
    assert link.replaced_by.is_live()


def test_a_guest_without_an_address_does_not_stop_the_decision(charge, treasurer):
    attempt = review(charge)
    charge.person.contact_email = ""
    charge.person.save()
    close(attempt, treasurer)
    assert fresh(attempt)[0].status == S.FAILED


def test_the_saved_card_uses_its_own_email(own, treasurer):
    with_address(own.person)
    close(review(own, "saved_card"), treasurer)
    mail = OutgoingEmail.objects.filter(template="alternativa-pagament").get()
    assert "amb la teva targeta guardada" in mail.body_text
    assert Notice.objects.get().title == AGAIN


def test_with_another_amount_charged_the_member_is_told_too(own, treasurer):
    """MAN-64 (decisió 133): el tresorer ja els ha tornat o apuntat, com li diu la pantalla. El
    text: `test_revisions_enc118`."""
    attempt = review(own)
    attempt.review_code = ReviewCode.AMOUNT
    attempt.save(update_fields=["review_code"])
    close(attempt, treasurer)
    [notice] = Notice.objects.all()
    assert notice.title == AGAIN and "no s'ha cobrat" not in notice.text


def test_of_a_cancelled_enrolment_nobody_is_told_to_pay(manager, treasurer):
    row = enrol(an_open_outing(manager), a_member("Cancel·lada"))
    attempt = review(row.charge)
    cancellation.cancel_activity(row.activity, by=manager, reason="Vent (inventat).")
    OutgoingEmail.objects.all().delete()
    Notice.objects.all().delete()
    close(attempt, treasurer)
    assert not Notice.objects.exists() and not OutgoingEmail.objects.exists()
    assert cancellation.retry_pending_voids() == 1
    assert fresh(row.charge)[0].status == C.CANCELLED


@pytest.fixture
def overdue(manager):
    """Una inscripció amb el termini passat mentre el tresorer revisava el pagament."""
    row = enrol(an_open_outing(manager), a_member("Revisada"))
    with_address(row.person)
    attempt = review(row.charge)
    row.payment_due_at = timezone.now() - HOUR
    row.save()
    deadlines.run_deadlines(now=timezone.now())
    assert fresh(row)[0].status == "pending_payment"
    return row, attempt


def test_the_whole_deadline_starts_again_and_the_email_says_it(overdue, treasurer):
    row, attempt = overdue
    OutgoingEmail.objects.all().delete()
    close(attempt, treasurer)
    closed = ReviewClosure.objects.get().closed_at
    window = datetime.timedelta(hours=row.activity.payment_window_hours)
    assert abs(fresh(row)[0].payment_due_at - (closed + window)) < datetime.timedelta(minutes=1)
    mail = OutgoingEmail.objects.get()
    due = timezone.localtime(row.payment_due_at)
    assert mail.template == "termini-pagament" and f"{due:%d/%m/%Y %H:%M}" in mail.body_text

    deadlines.run_deadlines(now=closed + window - HOUR)
    assert fresh(row)[0].status == "pending_payment"
    deadlines.run_deadlines(now=closed + window + HOUR)  # però no per sempre
    assert fresh(row, row.charge)[0].status == "expired" and row.charge.status == C.CANCELLED


def test_the_enrolment_is_locked_before_the_charge(overdue, treasurer):
    """En l'ordre de la cua dels terminis: no s'esperen l'un a l'altre."""
    _row, attempt = overdue
    with CaptureQueriesContext(connection) as queries:
        close(attempt, treasurer)
    locks = [q["sql"] for q in queries if "FOR UPDATE" in q["sql"]]
    tables = ['FROM "activities_enrolment"' in sql for sql in locks]
    assert tables[0] and 'FROM "core_charge"' in locks[1]


# --- 3. L'inici -----------------------------------------------------------------------------------


def test_the_home_page_does_not_ask_to_pay_a_supplement_under_review(member_client):
    who, client = member_client()
    fee = supplement(who, local_today() + datetime.timedelta(days=5))
    assert "paga el suplement" in todo(page(client))
    review(fee.charge)
    strip = todo(page(client))
    assert DONT_PAY in html.unescape(strip) and "paga el suplement" not in strip
