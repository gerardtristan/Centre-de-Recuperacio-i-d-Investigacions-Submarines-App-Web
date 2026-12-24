"""P0-5 de l'auditoria del disseny (F3; P-982, opció A, decisió 117): el pagament amb targeta que
no es confirma. Darrere de l'interruptor `payments.card_unconfirmed_review_enabled`, apagat a tot
arreu: aquí l'encén un fixture. Proveïdor fals, sense xarxa. Només dades inventades. Un pagament que
ja és «a revisar» atura el soci amb l'interruptor encès o apagat: `test_under_review_enc102`.

Encès: passats els minuts de l'ajust sense confirmació, l'intent passa a «a revisar» amb el motiu i
l'avís al tresorer, i la pantalla diu al soci que no torni a pagar, sense cap botó. Apagat: com
fins ara (l'intent «en curs» s'espera)."""

from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import deadlines
from apps.core.models import Charge, OutgoingEmail, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments import checkout, processing, tasks
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.models import ReviewCode
from apps.payments.providers import base, fake
from apps.payments.tests.test_checkout import SITE, new_charge
from apps.payments.tests.test_payment_screen import CONFIRMING, PAY, screen
from apps.payments.tests.test_processing import notify, run_queue

pytestmark = pytest.mark.django_db
S = Attempt.Status
DONT_PAY = "Tenim un pagament per comprovar. No tornis a pagar: ho revisem i t'avisem"
TEMPLATE = processing.REVIEW_TEMPLATE


@pytest.fixture(autouse=True)
def clean_orders(settings):
    settings.PUBLIC_SITE_URL = SITE
    fake.reset()
    yield
    fake.reset()


@pytest.fixture
def switch_on():
    Setting.objects.filter(key=checkout.CARD_REVIEW_ENABLED).update(initial_value=True)


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    account = make_admin(Role.Code.TREASURER)
    account.notification_email = "tresoreria@example.org"
    account.save()
    return account


@pytest.fixture
def charge(personal_account):
    return new_charge(personal_account.person)


@pytest.fixture
def member(login_as, personal_account):
    return login_as(personal_account, AREA_PERSONAL)


def pay(member, charge, method="card"):
    return member.post(reverse(f"payments:pay_{method}", args=[charge.pk]))


def minutes_pass(attempt, minutes):
    attempt.created_at -= timedelta(minutes=minutes)
    attempt.save(update_fields=["created_at"])


def started(member, charge, minutes, method="card"):
    pay(member, charge, method)
    attempt = Attempt.objects.get()
    minutes_pass(attempt, minutes)
    return attempt


def status_of(attempt):
    attempt.refresh_from_db()
    return attempt.status


def emails():
    return OutgoingEmail.objects.filter(template=TEMPLATE)


def test_under_review_the_same_order_is_not_offered_again(switch_on, member, charge):
    """P-982 mana sobre la P-83: fins que el tresorer ho decideixi, ningú no hi torna."""
    attempt = started(member, charge, 31)
    assert "Continua el pagament" not in member.get(screen(charge)).content.decode()
    assert pay(member, charge)["Location"] == screen(charge)
    assert status_of(attempt) == S.IN_PROGRESS and Attempt.objects.count() == 1


def test_the_setting_is_off_out_of_the_box():
    assert Setting.objects.get(key=checkout.CARD_REVIEW_ENABLED).initial_value is False
    assert Setting.objects.get(key=checkout.CARD_REVIEW_MINUTES).initial_value == 30


class TestSwitchOff:
    """Apagat, res no canvia: l'intent «en curs» s'espera com fins ara."""

    def test_a_card_attempt_past_the_minutes_stays_in_progress(self, member, charge, treasurer):
        attempt = started(member, charge, 31)

        assert checkout.review_unconfirmed_cards() == 0
        assert status_of(attempt) == S.IN_PROGRESS and not emails().exists()
        assert checkout.payment_status(charge).state == checkout.IN_PROGRESS
        html = unescape(member.get(screen(charge)).content.decode())
        assert CONFIRMING in html and DONT_PAY not in html


@pytest.mark.usefixtures("switch_on")
class TestSwitchOn:
    def test_f3_a_card_attempt_past_the_minutes_goes_to_review(self, member, charge, treasurer):
        """F3: abans, un intent amb targeta «en curs» no caducava mai."""
        attempt = started(member, charge, 31)

        assert checkout.review_unconfirmed_cards() == 1

        attempt.refresh_from_db()
        assert attempt.status == S.TO_REVIEW and attempt.review_code == ReviewCode.OTHER
        assert "30 minuts" in attempt.review_reason and "No tornis" not in attempt.review_reason
        (email,) = emails()
        assert email.to_address == "tresoreria@example.org"
        assert str(attempt.pk) in email.body_text
        charge.refresh_from_db()
        assert charge.status == Charge.Status.PENDING  # cap diner es mou

    def test_an_error_in_one_attempt_does_not_stop_the_others(
        self, member, personal_account, monkeypatch
    ):
        charges = [new_charge(personal_account.person) for _ in range(2)]
        for charge in charges:
            pay(member, charge)
        for attempt in Attempt.objects.all():
            minutes_pass(attempt, 31)
        first = Attempt.objects.order_by("pk").first()
        real = processing.mark_for_review

        def fails_once(attempt, *args):
            if attempt.pk == first.pk:
                raise RuntimeError("inventat")
            return real(attempt, *args)

        monkeypatch.setattr(processing, "mark_for_review", fails_once)
        assert checkout.review_unconfirmed_cards() == 1
        assert status_of(first) == S.IN_PROGRESS  # es torna a provar a la volta següent

    def test_before_the_minutes_nothing_changes(self, member, charge, treasurer):
        attempt = started(member, charge, 29)

        assert checkout.review_unconfirmed_cards() == 0
        assert status_of(attempt) == S.IN_PROGRESS and not emails().exists()
        html = unescape(member.get(screen(charge)).content.decode())
        assert CONFIRMING in html and DONT_PAY not in html

    def test_the_minutes_are_a_setting(self, member, charge):
        Setting.objects.filter(key=checkout.CARD_REVIEW_MINUTES).update(initial_value=60)
        attempt = started(member, charge, 45)
        assert checkout.review_unconfirmed_cards() == 0
        minutes_pass(attempt, 20)
        assert checkout.review_unconfirmed_cards() == 1
        assert "60 minuts" in Attempt.objects.get().review_reason

    def test_twice_is_one_review_and_one_email(self, member, charge, treasurer):
        started(member, charge, 31)
        checkout.review_unconfirmed_cards()
        assert checkout.review_unconfirmed_cards() == 0
        assert emails().count() == 1

    def test_the_screen_says_do_not_pay_again_without_any_button(self, member, charge):
        started(member, charge, 31)
        checkout.review_unconfirmed_cards()

        html = unescape(member.get(screen(charge)).content.decode())
        assert DONT_PAY in html
        assert "Paga amb" not in html and CONFIRMING not in html
        assert "hx-trigger" not in html  # ja no es torna a demanar

    def test_past_the_minutes_the_screen_says_it_before_the_sweep(self, member, charge):
        attempt = started(member, charge, 31)

        assert checkout.payment_status(charge).state == checkout.CARD_REVIEW
        html = unescape(member.get(screen(charge)).content.decode())
        assert DONT_PAY in html and PAY not in html
        assert status_of(attempt) == S.IN_PROGRESS  # la pantalla no canvia res

    @pytest.mark.parametrize("method", ["card", "bizum", "transfer"])
    def test_no_new_payment_while_it_is_reviewed(self, member, charge, method, settings):
        settings.CLUB_IBAN_TRANSFERENCIES = "ES9121000418450200051332"  # inventat
        started(member, charge, 31)
        checkout.review_unconfirmed_cards()

        assert pay(member, charge, method)["Location"] == screen(charge)
        assert Attempt.objects.count() == 1

    def test_after_the_treasurer_decides_failed_it_can_be_paid_again(
        self, member, charge, treasurer
    ):
        from apps.payments import reviews

        attempt = started(member, charge, 31)
        checkout.review_unconfirmed_cards()
        reviews.close(attempt, outcome="failed", note="No consta al proveïdor.", by=treasurer)

        assert checkout.payment_status(charge).state == checkout.FAILED
        assert PAY in member.get(screen(charge)).content.decode()

    def test_a_late_confirmation_is_processed_as_any_other_and_never_pays_alone(
        self, member, charge, treasurer
    ):
        """Verificada i idempotent: l'intent «a revisar» no es paga sol; el tresorer decideix."""
        attempt = started(member, charge, 31)
        checkout.review_unconfirmed_cards()

        notify(attempt, base.PAID)
        notify(attempt, base.PAID)  # la mateixa notificació, repetida: no es torna a posar a la cua
        assert run_queue() == ["to_review"]
        notify(attempt, base.PAID, event_id="e-2")  # un altre avís del mateix cobrament
        run_queue()

        attempt.refresh_from_db()
        assert attempt.status == S.TO_REVIEW and attempt.review_code == ReviewCode.CONFIRMED
        charge.refresh_from_db()
        assert charge.status == Charge.Status.PENDING
        assert emails().count() == 2  # l'avís del termini i el de la confirmació
        assert DONT_PAY in unescape(member.get(screen(charge)).content.decode())

    def test_a_late_denial_changes_nothing(self, member, charge):
        attempt = started(member, charge, 31)
        checkout.review_unconfirmed_cards()
        notify(attempt, base.DENIED)
        run_queue()
        assert status_of(attempt) == S.TO_REVIEW

    def test_bizum_keeps_its_own_timeout(self, member, charge):
        attempt = started(member, charge, 31, method="bizum")
        assert checkout.review_unconfirmed_cards() == 0
        assert status_of(attempt) == S.IN_PROGRESS
        assert checkout.payment_status(charge).state == checkout.TIMED_OUT

    def test_an_activity_place_is_kept_while_it_is_reviewed(self, member, charge):
        """RN-M02-08: l'intent potser cobrat allarga el termini; no s'anul·la el càrrec."""
        started(member, charge, 31)
        assert deadlines.paying(charge)
        checkout.review_unconfirmed_cards()
        assert deadlines.paying(charge)


def test_the_queue_sweeps_every_few_minutes(monkeypatch):
    called = []
    monkeypatch.setattr(checkout, "review_unconfirmed_cards", lambda: called.append(True))
    tasks.review_unconfirmed_cards(timestamp=0)
    assert called == [True]
