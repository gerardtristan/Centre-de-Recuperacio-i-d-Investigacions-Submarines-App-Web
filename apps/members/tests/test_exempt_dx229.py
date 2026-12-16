"""Un soci exempt de quota per edat no pot demanar el ple dret (T-DX-229; auditoria de disseny
F7; P-993, opció A). Va darrere de l'interruptor `members.exempt_full_rights_blocked`, apagat per
defecte: apagat, no canvia res; encès, la pantalla diu per què i qui ho pot fer, i el servei no
deixa demanar-lo ni aprovar-lo. Només dades inventades.
"""

from datetime import date

import pytest
from django.urls import reverse

from apps.core.models import Setting
from apps.members import member_requests as mr
from apps.members import settings as values
from apps.members.fee_rules import local_today
from apps.members.models import AnnualFee, MemberRequest

from .test_member_requests import (
    account_for,
    change_request,
    make_admin,  # noqa: F401 (fixture)
    make_member,
    personal_client,
)

CHANGE = "members:change_type"
BLOCKED = "exempt de quota per edat"


@pytest.fixture
def biel(db):
    """Soci simpatitzant actiu de 14 anys, sense cap quota: exempt per edat (Q-002)."""
    member = make_member("Biel")
    member.person.birth_date = date(local_today().year - 14, 1, 1)
    member.person.save(update_fields=["birth_date"])
    return member, account_for(member)


def switch(on):
    Setting.objects.filter(key=values.EXEMPT_FULL_RIGHTS_BLOCKED).update(initial_value=on)


def test_the_switch_is_off_by_default(db):
    assert Setting.objects.get(key=values.EXEMPT_FULL_RIGHTS_BLOCKED).initial_value is False
    assert values.exempt_full_rights_blocked() is False


def test_switched_off_nothing_changes(biel):
    member, account = biel
    assert mr.type_change_problem(member) == ""
    page = personal_client(account).get(reverse(CHANGE)).content.decode()
    assert "Envia la sol·licitud" in page and BLOCKED not in page


def test_switched_on_the_page_says_why_and_who(biel):
    member, account = biel
    switch(True)
    page = personal_client(account).get(reverse(CHANGE)).content.decode()
    assert BLOCKED in page and "secretaria" in page
    assert "Envia la sol·licitud" not in page
    response = personal_client(account).post(reverse(CHANGE))
    assert BLOCKED in response.content.decode()
    assert not MemberRequest.objects.filter(member=member).exists()


def test_switched_on_an_earlier_request_cannot_be_approved(biel, make_admin):  # noqa: F811
    member, _account = biel
    request = change_request(member)
    switch(True)
    with pytest.raises(mr.RequestNotAllowed):
        mr.approve_type_change(request, by=make_admin("secretary"))
    assert not AnnualFee.objects.filter(member=member).exists()  # cap suplement


def test_switched_on_a_member_who_is_not_exempt_still_can(db):
    member = make_member("Laia")  # sense data de naixement: no és exempt
    switch(True)
    assert mr.type_change_problem(member) == ""
