"""Inici del soci: un sol estat i un sol «Paga ara» (T-DX-222; auditoria de disseny P0-2, F2 i F11).

«Què has de fer ara» es calcula amb tots els càrrecs pendents o retornats (la mateixa regla que
«Esborra el compte») i les sol·licituds obertes. «Al dia» només surt si no hi ha res pendent. La
quota domiciliada no porta «Paga ara». Només dades inventades.
"""

from datetime import timedelta

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.core import charges
from apps.core.models import Charge, Department
from apps.members.fee_rules import local_today
from apps.members.models import AnnualFee, MemberRequest, MembershipType
from apps.members.tests.test_cards import SYSTEM, account_for, add_fee, paid_member, pay
from apps.members.tests.test_oleaje import summary, todo

pytestmark = pytest.mark.django_db
K, RS = MemberRequest.Kind, MemberRequest.Status


def in_main(html):
    """Només el contingut: el menú del soci té la seva entrada «Paga ara» (`_ramillete.html`)."""
    return html.split("<main", 1)[1]


def page(client, path="core:home"):
    return client.get(reverse(path)).content.decode()


@pytest.fixture
def member_client(login_as):
    def make():
        member = paid_member()
        return member, login_as(account_for(member), AREA_PERSONAL)

    return make


def supplement(member, due_on):
    charge = charges.create_charge(
        member.person,
        kind=Charge.Kind.FEE,
        amount_cents=5500,
        concept="Suplement de canvi a Ple dret",
        origin="members",
        by=SYSTEM,
    )
    fee = AnnualFee.objects.create(
        member=member,
        period=local_today().year,
        kind=AnnualFee.Kind.TYPE_CHANGE_SUPPLEMENT,
        charge=charge,
        due_on=due_on,
    )
    MemberRequest.objects.create(
        kind=K.CHANGE_TYPE,
        person=member.person,
        member=member,
        requested_type=MembershipType.objects.get(code="full"),
        channel=MemberRequest.Channel.WEB,
        status=RS.APPROVED,
        supplement_fee=fee,
    )
    return fee


def test_nothing_pending_is_up_to_date_without_the_block(member_client):
    _member, client = member_client()
    html = page(client)
    assert "Al dia" in summary(html) and "Què has de fer ara" not in html
    assert "Paga ara" not in in_main(html)


def test_a_pending_supplement_says_what_to_pay_and_by_when_with_one_pay_now(member_client):
    """El soci 510: la quota pagada i el suplement del canvi aprovat pendent."""
    member, client = member_client()
    due = local_today() + timedelta(days=5)
    fee = supplement(member, due)
    html = page(client)
    assert "Al dia" not in summary(html)
    strip = todo(html)
    assert (
        f"El canvi a ple dret és aprovat: paga el suplement de 55,00\xa0€ abans del "
        f"{due:%d/%m/%Y}." in strip
    )
    assert in_main(html).count("Paga ara") == 1
    assert reverse("payments:charge", args=[fee.charge_id]) in strip


def test_an_overdue_supplement_says_it_is_overdue(member_client):
    """El soci 511: el suplement ha vençut."""
    member, client = member_client()
    due = local_today() - timedelta(days=3)
    supplement(member, due)
    strip = todo(page(client))
    assert f"El suplement de 55,00\xa0€ del canvi a ple dret va vèncer el {due:%d/%m/%Y}." in strip


def test_a_pending_change_and_a_pending_leave_are_listed_without_pay_now(member_client):
    """El soci 509 (canvi pendent) i el 512 (baixa pendent): res a pagar, però no «Al dia»."""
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
    html = page(client)
    strip = todo(html)
    assert "Has demanat el canvi a" in strip and "Has demanat la baixa." in strip
    assert reverse("members:change_type") in strip and reverse("members:leave") in strip
    assert "Al dia" not in summary(html) and "Paga ara" not in in_main(html)


RETURNED_TEXT = (
    "Retornat pel banc. La tresoreria decidirà si el torna a passar pel banc o si t'envia un "
    "enllaç per pagar-lo."
)


def returned_fee(member, period):
    fee = add_fee(member, period=period)
    pay(fee)
    charges._transition(fee.charge, Charge.Status.RETURNED, by=SYSTEM, reason="Prova")
    return fee


def test_with_direct_debit_a_pending_fee_has_no_pay_now(member_client, monkeypatch):
    monkeypatch.setattr(
        "apps.payments.preferences.fee_payment_method", lambda member: "direct_debit"
    )
    member, client = member_client()
    add_fee(member, period=local_today().year + 1)
    strip = todo(page(client))
    assert "Es cobrarà per domiciliació" in strip and "Paga ara" not in strip


def test_a_returned_charge_has_no_pay_now_the_treasury_decides(member_client):
    """05b (P-M05b-F, passos 3 a 5; RN-M05b-14): el tresorer confirma el reintent o el pagament
    alternatiu, i només llavors el càrrec torna a «pendent». Fins aleshores, cap «Paga ara»."""
    member, client = member_client()
    returned = returned_fee(member, local_today().year + 1)
    html = page(client)
    strip = todo(html)
    assert RETURNED_TEXT in strip
    assert "Paga ara" not in in_main(html)
    assert reverse("payments:charge", args=[returned.charge_id]) not in strip


def test_the_primary_pay_now_is_the_first_charge_that_can_be_paid(member_client):
    member, client = member_client()
    returned_fee(member, local_today().year + 1)
    pending = add_fee(member, period=local_today().year + 2)
    strip = todo(page(client))
    assert strip.count("Paga ara") == 1
    # MILLORES A2: la fila sencera és l'enllaç, i «Paga ara» principal hi és a dins.
    link = strip.split(f'href="{reverse("payments:charge", args=[pending.charge_id])}"', 1)[1]
    assert 'class="boto boto-gran boto-principal"' in link.split("</a>", 1)[0]


def test_the_same_rule_as_erase_the_account_any_unpaid_charge_counts(member_client):
    """F11: «Esborra el compte» deia «Tens pagaments pendents» i l'inici, no. Un càrrec que no
    és una quota (una inscripció) també compta a tots dos llocs."""
    member, client = member_client()
    charge = charges.create_charge(
        member.person,
        kind=Charge.Kind.ENROLMENT,
        amount_cents=4000,
        concept="Inscripció de prova",
        origin="activities",
        department=Department.objects.get(name=Department.GENERAL),
        by=SYSTEM,
    )
    html = page(client)
    assert "Al dia" not in summary(html)
    strip = todo(html)
    assert "Inscripció de prova" in strip and "40,00" in strip
    assert reverse("payments:charge", args=[charge.pk]) in strip
    assert "Tens pagaments pendents." in page(client, "members:erase")
