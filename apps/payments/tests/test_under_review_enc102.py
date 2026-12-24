"""ENC-102 (P-1249 A, decisió 132; RN-M05b-04): mentre un càrrec té un pagament «a revisar», de
targeta o de Bizum, ningú no el pot tornar a pagar amb cap mètode, i la pantalla diu «No tornis a
pagar: ho revisem». Val sempre: aquí l'interruptor de la P-982 (VC-70) és apagat, com ve de sèrie.
Proveïdor fals, sense xarxa. Només dades inventades."""

import datetime
from html import unescape

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import deadlines
from apps.activities.tests.test_deadlines import S as E
from apps.activities.tests.test_deadlines import (  # noqa: F401 (`manager`, fixture)
    a_member,
    an_open_outing,
    enrol,
    fresh,
    manager,
)
from apps.core.models import Charge, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments import attempts, checkout, processing, reviews
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.providers import base
from apps.payments.tests.test_guest_payment import (  # noqa: F401
    SCREEN,
    SYSTEM,
    charge,
    configured,
    guest,
    guest_charge,
    link,
)
from apps.payments.tests.test_processing import notify, run_queue

pytestmark = pytest.mark.django_db
S = Attempt.Status
DONT_PAY = "No tornis a pagar: ho revisem i t'avisem."
RETRY = "Torna-ho a provar"
METHODS = ("card", "bizum", "transfer")


@pytest.fixture
def own(personal_account):
    return guest_charge(lambda *args, **kwargs: personal_account.person)


@pytest.fixture
def member(login_as, personal_account):
    return login_as(personal_account, AREA_PERSONAL)


def review(payable, method="card"):
    """El proveïdor no diu si l'ha cobrat: la xarxa de seguretat el deixa «a revisar»."""
    attempt = attempts.create_attempt(payable, method)
    attempt = attempts.transition(attempt, S.IN_PROGRESS, by=SYSTEM)
    processing.mark_for_review(attempt, None, "Sense resposta clara (prova)")
    attempt.refresh_from_db()
    assert attempt.status == S.TO_REVIEW
    return attempt


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("reviewed", ["card", "bizum"])
def test_nobody_pays_it_again_with_any_method(member, own, reviewed, method):
    review(own, reviewed)
    screen = reverse("payments:charge", args=[own.pk])

    response = member.post(reverse(f"payments:pay_{method}", args=[own.pk]), follow=True)

    assert response.redirect_chain == [(screen, 302)]
    html = unescape(response.content.decode())
    assert DONT_PAY in html and "Paga " not in html and RETRY not in html
    assert Attempt.objects.count() == 1


@pytest.mark.parametrize("reviewed", ["card", "bizum"])
def test_the_home_page_says_it_without_pay_now(member, own, reviewed):
    assert "Paga ara" in member.get(reverse("core:home")).content.decode()
    review(own, reviewed)
    html = unescape(member.get(reverse("core:home")).content.decode())
    assert DONT_PAY in html and "Paga ara" not in html


@pytest.mark.parametrize("method", METHODS)
def test_a_guest_neither(guest, link, method):  # noqa: F811
    review(link.charge, "bizum")
    page = guest.post(reverse(f"payments:guest_pay_{method}"), follow=True)
    html = unescape(page.content.decode())
    assert DONT_PAY in html and "Paga " not in html
    assert Attempt.objects.count() == 1
    assert DONT_PAY in unescape(guest.get(SCREEN).content.decode())


def test_a_later_attempt_does_not_hide_it(member, own):
    """La primera targeta falla, el soci en comença una altra i llavors arriba la confirmació de la
    primera: la segona no es pot continuar."""
    pay = reverse("payments:pay_card", args=[own.pk])
    member.post(pay)
    first = Attempt.objects.get()
    notify(first, base.DENIED)
    run_queue()
    member.post(pay)
    notify(first, base.PAID, event_id="tard")
    run_queue()
    first.refresh_from_db()
    assert first.status == S.TO_REVIEW

    assert checkout.payment_status(own) == checkout.PaymentStatus(checkout.CARD_REVIEW, first)
    html = unescape(member.post(pay, follow=True).content.decode())
    assert DONT_PAY in html and "Continua el pagament" not in html


def test_once_decided_as_not_charged_it_can_be_paid(member, own, make_admin):  # noqa: F811
    attempt = review(own)
    treasurer = make_admin(Role.Code.TREASURER)
    reviews.close(attempt, outcome="failed", note="No consta al proveïdor.", by=treasurer)

    member.post(reverse("payments:pay_card", args=[own.pk]))
    assert Attempt.objects.latest("pk").status == S.IN_PROGRESS


@pytest.mark.parametrize("reviewed", ["card", "bizum"])
def test_the_place_waits_while_it_is_reviewed(manager, reviewed):  # noqa: F811
    """RN-M02-08: no es perd la plaça ni s'anul·la un càrrec que potser ja s'ha cobrat."""
    row = enrol(an_open_outing(manager), a_member("Revisada"))
    review(row.charge, reviewed)
    deadlines.run_deadlines(now=row.payment_due_at + datetime.timedelta(hours=1))
    (row,) = fresh(row)
    assert (row.status, row.charge.status) == (E.PENDING_PAYMENT, Charge.Status.PENDING)
