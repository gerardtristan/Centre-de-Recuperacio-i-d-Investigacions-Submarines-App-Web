"""ENC-016 (decisió 125): un soci impagat no compta com a soci per al preu, però continua sent
soci per a la seva àrea: entra, veu el que deu i ho paga. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.members.models import Member
from apps.members.tests.test_cards import account_for, add_fee, make_member
from apps.members.tests.test_oleaje import todo

pytestmark = pytest.mark.django_db


def test_an_unpaid_member_still_sees_and_pays_their_fees(login_as):
    member = make_member(status=Member.Status.UNPAID)
    fee = add_fee(member)
    client = login_as(account_for(member), AREA_PERSONAL)
    block = todo(client.get(reverse("core:home")).content.decode())
    assert "Paga ara" in block and reverse("payments:charge", args=[fee.charge.pk]) in block
    assert client.get(reverse("members:fees")).status_code == 200
    assert client.get(reverse("payments:charge", args=[fee.charge.pk])).status_code == 200
