"""Inici del soci: cada fila de «Què has de fer ara» és un sol enllaç sencer (MILLORES A2).

Tota la fila porta on es resol la cosa; a la dreta, «Paga ara» (un càrrec) o «Ves-hi» (una
sol·licitud), amb una fletxa. Un enllaç per fila, cap botó ni enllaç a dins. Una fila sense destí
(domiciliada, retornat, targeta sense confirmar) continua sent text. La lògica de pagament no
canvia: l'enllaç porta a la mateixa pantalla de pagament de sempre. Només dades inventades.
"""

from html.parser import HTMLParser

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.members.fee_rules import local_today
from apps.members.models import MemberRequest, MembershipType
from apps.members.tests.test_cards import account_for, add_fee, paid_member
from apps.members.tests.test_inici_que_has_de_fer_dx222 import K, page, returned_fee
from apps.members.tests.test_oleaje import todo

pytestmark = pytest.mark.django_db


@pytest.fixture
def member_client(login_as):
    def make():
        member = paid_member()
        return member, login_as(account_for(member), AREA_PERSONAL)

    return make


class Rows(HTMLParser):
    """Les files (`li`) de la franja: els seus enllaços i el que hi ha a dins d'un enllaç."""

    def __init__(self):
        super().__init__()
        self.rows, self.in_link, self.bad = [], False, []

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.rows.append({"links": [], "text": ""})
        elif tag == "a":
            self.rows[-1]["links"].append(dict(attrs)["href"])
            self.in_link = True
        elif self.in_link and tag in {"button", "form", "input", "select"}:
            self.bad.append(tag)

    def handle_endtag(self, tag):
        if tag == "a":
            self.in_link = False

    def handle_data(self, data):
        if self.rows:
            self.rows[-1]["text"] += data


def rows(html):
    parser = Rows()
    parser.feed(todo(html))
    assert not parser.bad
    return parser.rows


def test_a_pending_charge_is_one_link_to_the_payment_screen(member_client):
    member, client = member_client()
    fee = add_fee(member, period=local_today().year + 1)
    (row,) = rows(page(client))
    assert row["links"] == [reverse("payments:charge", args=[fee.charge_id])]
    assert "Paga ara" in row["text"] and "→" in row["text"]


def test_an_open_request_is_one_link_with_ves_hi(member_client):
    member, client = member_client()
    for kind, requested in ((K.CHANGE_TYPE, "supporter"), (K.LEAVE, None)):
        MemberRequest.objects.create(
            kind=kind,
            person=member.person,
            member=member,
            requested_type=MembershipType.objects.filter(code=requested).first(),
            channel=MemberRequest.Channel.WEB,
            request_reason="Motiu de prova" if kind == K.LEAVE else "",
        )
    change, leave = rows(page(client))
    assert change["links"] == [reverse("members:change_type")]
    assert leave["links"] == [reverse("members:leave")]
    assert all("Ves-hi" in r["text"] and "Mira-ho" not in r["text"] for r in (change, leave))


def test_a_row_without_a_destination_stays_plain_text(member_client):
    """Retornat: el decideix la tresoreria; la fila no és cap enllaç."""
    member, client = member_client()
    returned_fee(member, local_today().year + 1)
    (row,) = rows(page(client))
    assert row["links"] == [] and "Retornat pel banc" in row["text"]


def test_the_whole_row_is_the_link(member_client):
    """El text de la fila és dins l'enllaç: un sol element enfocable per fila."""
    member, client = member_client()
    add_fee(member, period=local_today().year + 1)
    html = todo(page(client))
    link = html.split('<a class="franja-fila"', 1)[1].split("</a>", 1)[0]
    assert "pendent" in link or "venç" in link
    assert html.count("<a ") == 1
