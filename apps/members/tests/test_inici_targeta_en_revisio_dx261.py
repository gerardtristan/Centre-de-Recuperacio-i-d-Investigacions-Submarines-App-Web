"""Inici del soci amb una targeta sense confirmar (T-DX-261; auditoria P0-5, F3; P-982 A).

Amb l'interruptor `payments.card_unconfirmed_review_enabled` encès, un càrrec amb una targeta que
el banc no ha confirmat passats els minuts de l'ajust no porta «Paga ara» a «Què has de fer ara»:
diu el mateix que la pantalla de pagament, «No tornis a pagar». Apagat, com fins ara. Proveïdor
fals, sense xarxa. Només dades inventades.
"""

from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.core.models import Setting
from apps.members.tests.test_cards import account_for, add_fee, paid_member
from apps.members.tests.test_oleaje import todo
from apps.payments import checkout
from apps.payments.models import PaymentAttempt
from apps.payments.providers import fake
from apps.payments.tests.test_checkout import SITE

pytestmark = pytest.mark.django_db
DONT_PAY = "Tenim un pagament per comprovar. No tornis a pagar: ho revisem i t'avisem."


@pytest.fixture(autouse=True)
def clean_orders(settings):
    settings.PUBLIC_SITE_URL = SITE
    fake.reset()
    yield
    fake.reset()


def home_with_card_waiting(login_as, *, minutes):
    member = paid_member()
    fee = add_fee(member, period=2027)
    client = login_as(account_for(member), AREA_PERSONAL)
    client.post(reverse("payments:pay_card", args=[fee.charge_id]))
    attempt = PaymentAttempt.objects.get(charge=fee.charge)
    attempt.created_at -= timedelta(minutes=minutes)
    attempt.save(update_fields=["created_at"])
    html = unescape(client.get(reverse("core:home")).content.decode())
    return todo(html), reverse("payments:charge", args=[fee.charge_id])


def switch(on):
    Setting.objects.filter(key=checkout.CARD_REVIEW_ENABLED).update(initial_value=on)


def test_an_unconfirmed_card_says_dont_pay_again_without_pay_now(login_as):
    switch(True)
    strip, pay_url = home_with_card_waiting(login_as, minutes=31)
    assert DONT_PAY in strip
    assert "Paga ara" not in strip and pay_url not in strip


def test_before_the_minutes_pass_pay_now_stays(login_as):
    switch(True)
    strip, pay_url = home_with_card_waiting(login_as, minutes=5)
    assert DONT_PAY not in strip and pay_url in strip


def test_with_the_switch_off_nothing_changes(login_as):
    switch(False)
    strip, pay_url = home_with_card_waiting(login_as, minutes=31)
    assert DONT_PAY not in strip and pay_url in strip
