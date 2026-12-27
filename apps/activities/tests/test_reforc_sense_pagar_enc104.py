# ruff: noqa: F811
"""ENC-104 (P-1256 A, decisió 132; RN-M02-15 i 22): el tresorer anul·la, amb un motiu, el càrrec
d'un reforç confirmat que l'alumne no paga, des del marge de l'activitat. Després, el curs es pot
tancar. Només dades inventades."""

import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import closing as activity_closing
from apps.activities import reinforcement
from apps.activities.models import Activity, ReinforcementRequest, Session
from apps.core.models import AuditEntry, Charge, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.margins import closing
from apps.margins.services import activity_margin
from apps.payments import attempts, checkout, refund_views, refunds
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_refund_screens import LIST, decision_url
from apps.payments.tests.test_under_review_enc102 import review
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_views import client_for

from .test_cancellation import fresh, provider  # noqa: F401 (provider: autouse)
from .test_reforc_cancellat_enc097 import (
    DURING,
    account_of,
    extra,  # noqa: F401 (fixture)
    leave,
    pay,
)
from .test_reinforcement import course, propose  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
C, S = Charge.Status, PaymentAttempt.Status
WHY = "L'alumne no hi va anar (inventat)."
TITLE = "Reforços sense pagar"


@pytest.fixture
def treasurer(make_admin):
    return make_admin(Role.Code.TREASURER)


def margin_url(course):
    return reverse("administration:activity_margin", args=[course.activity.pk])


def read(client, url):
    return main_of(html.unescape(client.get(url).text))


def test_the_treasurer_voids_it_from_the_margin_and_the_course_closes(
    course, extra, treasurer, login_as
):
    client = client_for(treasurer)
    url = decision_url("reforc", extra)
    page = read(client, margin_url(course))
    assert TITLE in page and str(extra.person) in page and url in page
    own = list(Session.objects.filter(reinforcement_for=course.student).values())
    before = activity_margin(course.activity).income_enrolments_cents

    assert margin_url(course) in read(client, url)
    answer = html.unescape(client.post(url, {"accio": "anulla", "reason": " "}).text)
    assert "Per anul·lar un càrrec cal un motiu." in main_of(answer)
    assert fresh(extra)[0].status == C.PENDING

    done = client.post(url, {"accio": "anulla", "reason": WHY})
    assert (done.status_code, done.url) == (302, margin_url(course))
    (extra,) = fresh(extra)
    assert (extra.status, extra.cancel_reason) == (C.CANCELLED, WHY)
    entry = AuditEntry.objects.filter(target_type="core.charge", target_id=str(extra.pk)).last()
    assert (entry.actor_account, entry.old_value, entry.new_value) == (
        treasurer, C.PENDING, C.CANCELLED,
    )  # fmt: skip

    # Les classes i la inscripció no canvien; el marge previst ja no compta aquell ingrés.
    assert list(Session.objects.filter(reinforcement_for=course.student).values()) == own
    assert ReinforcementRequest.objects.get().status == ReinforcementRequest.Status.CONFIRMED
    assert fresh(course.student)[0].status == "confirmed"
    assert activity_margin(course.activity).income_enrolments_cents == before - 3000

    # Un segon cop, res; i l'alumne ja no el pot pagar.
    assert client.post(url, {"accio": "anulla", "reason": "Un altre cop."}).status_code == 404
    with pytest.raises(attempts.ChargeNotPayable):
        checkout.start_payment(extra, PaymentAttempt.Method.CARD, account_of(extra))
    member = login_as(account_of(extra), AREA_PERSONAL)
    assert "No es pot pagar" in read(member, reverse("payments:charge", args=[extra.pk]))

    assert TITLE not in read(client, margin_url(course))
    Activity.objects.filter(pk=course.activity.pk).update(status=Activity.Status.DONE)
    closing.close_activity(fresh(course.activity)[0], by=treasurer)
    assert fresh(course.activity)[0].status == Activity.Status.CLOSED


def test_the_one_still_owed_by_who_left_can_be_voided_too(course, extra, treasurer, make_admin):
    """P-1253 (A): qui marxa a mig reforç el continua devent; el tresorer decideix."""
    leave(course, DURING, make_admin)
    page = client_for(treasurer).get(decision_url("reforc", extra))
    assert page.status_code == 200
    # ENC-169: «No l'anul·lis» torna al marge, d'on s'hi ve, i no a «Devolucions».
    assert f'<a class="boto" href="{margin_url(course)}" data-tanca>' in page.text
    refunds.void_charge(extra, reason=WHY, by=treasurer)
    blockers = activity_closing.closing_blockers(course.activity)
    assert not any("reforç" in reason for reason in blockers)


@pytest.mark.parametrize("role", [Role.Code.SECRETARY, Role.Code.COURSES_MANAGER, "president"])
def test_only_the_treasurer(course, extra, make_admin, role):
    client = client_for(make_admin(role))
    page = client.get(margin_url(course))
    assert page.status_code == 404 or TITLE not in html.unescape(page.text)
    url = decision_url("reforc", extra)
    assert client.get(url).status_code == 404
    assert client.post(url, {"accio": "anulla", "reason": WHY}).status_code == 404
    with pytest.raises(Http404):
        refunds.void_charge(extra, reason=WHY, by=make_admin(role))
    assert fresh(extra)[0].status == C.PENDING


@pytest.mark.parametrize("status", [S.IN_PROGRESS, S.TO_REVIEW])
def test_not_with_a_payment_in_progress_or_to_review(course, extra, treasurer, status):
    if status == S.TO_REVIEW:
        review(extra)
    else:
        checkout.start_payment(extra, PaymentAttempt.Method.CARD, account_of(extra))
    client = client_for(treasurer)
    answer = client.post(decision_url("reforc", extra), {"accio": "anulla", "reason": WHY})
    assert "té un pagament en curs, per revisar o per confirmar" in html.unescape(answer.text)
    assert fresh(extra)[0].status == C.PENDING


def test_not_with_a_transfer_to_confirm_nor_paid_meanwhile(course, extra, treasurer):
    stale = Charge.objects.get(pk=extra.pk)
    lines(treasurer, (extra.amount_cents, f"TRANSF {ref(extra)}"))
    with pytest.raises(ValidationError, match="per confirmar"):
        refunds.void_charge(extra, reason=WHY, by=treasurer)
    pay(extra)  # l'alumne paga mentre el tresorer té la pàgina oberta
    with pytest.raises(ValidationError, match="ja no està pendent"):
        refunds.void_charge(stale, reason=WHY, by=treasurer)
    url = decision_url("reforc", extra)
    assert client_for(treasurer).post(url, {"accio": "anulla", "reason": WHY}).status_code == 404
    assert fresh(extra)[0].status == C.PAID


def test_only_reinforcements_and_never_in_the_refunds_list(course, extra, treasurer):
    """Per aquesta adreça no s'anul·la cap altre càrrec, i «Devolucions» no canvia."""
    client = client_for(treasurer)
    main = course.student.charge
    Charge.objects.filter(pk=main.pk).update(status=C.PENDING)
    assert client.get(decision_url("reforc", main)).status_code == 404
    assert client.get(decision_url("carrec", extra)).status_code == 404
    assert extra.concept not in read(client, LIST)
    assert refund_views.waiting_count(treasurer) == 0


def test_a_proposal_not_confirmed_has_nothing_to_void(course, treasurer):
    propose(course)
    assert not reinforcement.unpaid_charges(course.activity).exists()
    assert TITLE not in read(client_for(treasurer), margin_url(course))
