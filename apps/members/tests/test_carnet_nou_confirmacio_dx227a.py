"""Carnet nou a petició del soci: avís i doble confirmació (T-DX-227a; decisió 119, punts 1 i 2).

Amb un carnet vigent, la pàgina diu que l'actual deixa de valer al moment i demana la casella
«Entenc que el carnet actual deixarà de valer» i el botó «Sí, demana el carnet nou». El servidor
rebutja la petició sense la casella. Sense carnet vigent no hi ha res a perdre i no cal. Només
dades inventades.
"""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import cards
from apps.members.models import MemberCard
from apps.members.tests.test_cards import SYSTEM, paid_member
from apps.members.tests.test_cards_079 import CARD, REASON, RENEW
from apps.members.tests.test_cards_079 import personal_client as client_for

pytestmark = pytest.mark.django_db
CHECKBOX = "Entenc que el carnet actual deixarà de valer"


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(Role.Code.SECRETARY)


def test_with_a_card_the_page_warns_and_asks_twice():
    member = paid_member()
    cards.issue_card(member, by=SYSTEM)
    client, _account = client_for(member)
    page = client.get(reverse(CARD)).content.decode()
    assert "deixarà de valer al moment" in page
    assert CHECKBOX in page and 'name="entenc"' in page and "required" in page
    assert "Sí, demana el carnet nou" in page


def test_the_server_refuses_without_the_confirmation():
    member = paid_member()
    token = cards.issue_card(member, by=SYSTEM)
    client, _account = client_for(member)
    response = client.post(reverse(RENEW), follow=True)
    assert MemberCard.objects.filter(member=member).count() == 1
    assert cards.valid_card_for_token(token) is not None
    assert CHECKBOX in response.content.decode()
    assert "Tens un carnet nou" not in response.content.decode()


def test_with_the_confirmation_the_new_card_is_issued_and_the_old_one_stops_working():
    member = paid_member()
    token = cards.issue_card(member, by=SYSTEM)
    client, _account = client_for(member)
    response = client.post(reverse(RENEW), {"entenc": "1"})
    assert response.status_code == 303
    assert cards.valid_card_for_token(token) is None
    assert MemberCard.objects.get(member=member, revoked_at__isnull=True).version == 2


def test_without_a_current_card_no_confirmation_is_needed(secretary):
    member = paid_member()
    cards.issue_card(member, by=SYSTEM)
    cards.revoke_by_admin(member, by=secretary, reason=REASON)
    client, _account = client_for(member)
    page = client.get(reverse(CARD)).content.decode()
    assert CHECKBOX not in page
    assert client.post(reverse(RENEW)).status_code == 303
    assert MemberCard.objects.filter(member=member, revoked_at__isnull=True).exists()
