"""Estats del soci, primera part (T-DX-224a; auditoria de disseny P1-6, errors F6 i F10, i el text
de F8 que és d'aquest carril). Només dades inventades.

- F6: amb la baixa pendent o programada, el soci no pot demanar el pas a simpatitzant.
- F10: «Les meves quotes» diu què es fa amb una quota retornada, i una pendent hi té «Paga ara».
  Una retornada no té cap «Paga ara», tampoc al ventall (P-M05b-F i RN-M05b-14).
- La baixa i el canvi de tipus mostren el seu estat: la baixa demanada, amb el títol «La teva
  baixa», i abans de demanar-la, els pagaments pendents i el canvi de tipus obert; el canvi pendent
  diu quin canvi és i quin suplement tindrà.
"""

import re

from django.template import Context, Template
from django.urls import reverse

from apps.core.models import Charge
from apps.members import member_requests as mr
from apps.members.models import AnnualFee

from .test_downgrade_073 import downgrade_request, pere  # noqa: F401 (fixture)
from .test_member_requests import (
    add_unpaid_fee,
    change_request,
    leave_request,
    make_admin,  # noqa: F401 (fixture)
    marta,  # noqa: F401 (fixture)
    personal_client,
)

CHANGE = "members:change_type"
LEAVE = "members:leave"
FEES = "members:fees"


def returned(member):
    add_unpaid_fee(member)
    fee = AnnualFee.objects.get(member=member)
    Charge.objects.filter(pk=fee.charge_id).update(status=Charge.Status.RETURNED)
    return fee


# --- F6: pas a simpatitzant amb la baixa oberta -----------------------------------------------


def test_downgrade_is_blocked_with_a_pending_leave(pere):  # noqa: F811
    member, account = pere
    leave_request(member)
    assert "baixa" in mr.downgrade_problem(member)
    page = personal_client(account).get(reverse(CHANGE)).content.decode()
    assert "Envia la sol·licitud" not in page
    response = personal_client(account).post(reverse(CHANGE), {"direction": "downgrade"})
    assert "baixa" in response.content.decode()
    assert not mr.downgrades(member).exists()


# --- F10: quota retornada ----------------------------------------------------------------------


def test_a_returned_fee_has_no_pay_now_in_the_menu(marta):  # noqa: F811
    """P-M05b-F i RN-M05b-14: una retornada no es pot pagar fins que la tresoreria envia
    l'alternativa i el càrrec torna a «pendent». El «Paga ara» del ventall només per a una de
    pendent; la retornada l'explica «Les meves quotes»."""
    member, account = marta
    fee = returned(member)
    tag = Template("{% load member_nav %}{% has_pending_fee %}")
    assert tag.render(Context({"user": account})) == "False"
    home = personal_client(account).get(reverse("core:home")).content.decode()
    nav = re.search(r'<nav class="ramillete".*?</nav>', home, re.S).group(0)
    assert "Paga ara" not in nav
    Charge.objects.filter(pk=fee.charge_id).update(status=Charge.Status.PENDING)
    assert tag.render(Context({"user": account})) == "True"


def test_fees_list_offers_pay_now_for_pending_and_explains_returned(marta):  # noqa: F811
    member, account = marta
    fee = returned(member)
    page = personal_client(account).get(reverse(FEES)).content.decode()
    assert "El banc ha retornat el rebut" in page
    assert reverse("payments:charge", args=[fee.charge_id]) not in page  # retornada: no es paga
    Charge.objects.filter(pk=fee.charge_id).update(status=Charge.Status.PENDING)
    page = personal_client(account).get(reverse(FEES)).content.decode()
    assert re.search(r"Paga ara", page)
    assert reverse("payments:charge", args=[fee.charge_id]) in page


# --- La baixa i el canvi mostren el seu estat --------------------------------------------------


def test_pending_leave_is_titled_as_the_members_leave(marta):  # noqa: F811
    member, account = marta
    leave_request(member)
    page = personal_client(account).get(reverse(LEAVE)).content.decode()
    assert "<h1>La teva baixa</h1>" in page
    assert "Sol·licita la baixa</h1>" not in page
    assert "Em trasllado a una altra ciutat" in page  # el motiu que va escriure


def test_leave_page_warns_of_pending_payments_and_the_open_change(marta):  # noqa: F811
    member, account = marta
    change_request(member)
    add_unpaid_fee(member)
    page = personal_client(account).get(reverse(LEAVE)).content.decode()
    assert "Tens pagaments pendents." in page
    assert "canvi de tipus pendent" in page


def test_leave_page_without_pending_payments_does_not_warn(marta):  # noqa: F811
    page = personal_client(marta[1]).get(reverse(LEAVE)).content.decode()
    assert "Tens pagaments pendents." not in page


def test_pending_change_says_which_change_and_supplement(marta):  # noqa: F811
    member, account = marta
    change_request(member)
    page = personal_client(account).get(reverse(CHANGE)).content.decode()
    assert "De simpatitzant a ple dret." in page
    assert "55,00 €" in page
