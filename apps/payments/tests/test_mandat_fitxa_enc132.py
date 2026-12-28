# ruff: noqa: F811
"""ENC-132 (a) (decisió 134): de la fitxa del soci al seu mandat, només amb A4 i sempre amb l'IBAN
emmascarat (criteri 3). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.models import Member
from apps.payments.models import SepaMandate
from apps.payments.tests import test_mandates
from apps.payments.tests.test_mandates_list import (  # noqa: F401 (fixtures)
    URL,
    R,
    account,
    html,
    member,
    members,
    sign,
    text,
)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db


def detail(client, one):
    url = reverse("administration:member_detail", args=[one.pk])
    return main_of(client.get(url).content.decode())


def test_the_method_of_the_member_page_opens_only_its_row(make_admin, members, member):
    client = client_for(make_admin(R.ADMINISTRATOR))
    link = f'<a href="{URL}?soci={member.pk}">Domiciliació</a>'
    assert link in detail(client, member)
    page = html(client, soci=member.pk)
    assert "CRIS001287M01" in page and "1 de 4 socis actius" in page and "Jordi" not in page
    assert "ES … 0001" in page and test_mandates.IBAN not in page  # criteri 3
    assert f'href="{URL}">Treu els filtres' in page
    laia = Member.objects.get(member_number=502)
    assert f'<a href="{URL}?soci={laia.pk}">Sense resposta</a>' in detail(client, laia)


def test_a_mandate_that_no_longer_collects_says_so(make_admin, members, member):
    SepaMandate.objects.update(status=SepaMandate.Status.EXPIRED)
    page = detail(client_for(make_admin(R.TREASURER)), member)
    assert ">Domiciliació · mandat caducat</a>" in page


def test_a_made_up_member_filters_nothing_or_finds_nobody(make_admin, members):
    client = client_for(make_admin(R.TREASURER))
    assert "4 de 4 socis actius" in html(client, soci="1 OR 1") and "4 de 4" in html(
        client, soci="9" * 40
    )
    assert "0 de 4 socis actius" in html(client, soci=10**9)


def test_with_consultation_only_yes_or_no_and_without_a4_nothing(make_admin, members, member):
    secretary = make_admin(R.SECRETARY)  # A4, «Cons.» (P-193)
    page = detail(client_for(secretary), member)
    assert f'<a href="{URL}?soci={member.pk}">Sí</a>' in page and "Domiciliació" not in page
    RolePermission.objects.filter(
        role__code=R.SECRETARY, permission_code="payments.mandates.view"
    ).delete()
    page = detail(client_for(secretary), member)
    assert "Mètode de pagament" not in page and URL not in page


def test_a_member_who_left_has_no_row_to_open(make_admin, members):
    left = Member.objects.get(member_number=88)
    assert "Mètode de pagament" not in detail(client_for(make_admin(R.ADMINISTRATOR)), left)
