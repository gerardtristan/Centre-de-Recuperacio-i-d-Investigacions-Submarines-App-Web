"""ENC-122 (decisió 134, lot A): tot nom porta a la seva fitxa. Al llistat de llicències, la
secretaria clica el nom del titular i arriba a la seva fitxa de soci; el president, que veu les
llicències però no els socis (sense P4), hi troba el nom en text i cap enllaç. Pantalles a 1280,
390 i 320 px. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.licences.models import Licence, LicenceType, ValidityRule
from apps.members.tests.test_roster import make_member

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
NAME = "Soci Inventat, Pere"  # el llistat va per cognoms


def _open(page, live_server, username, role):
    member = make_member(1954, "Pere", "Soci Inventat")
    kind = LicenceType.objects.create(
        name="Aficionat anual (inventat)",
        category=LicenceType.Category.AMATEUR,
        validity_rule=ValidityRule.CALENDAR_YEAR,
    )
    Licence.objects.create(
        person=member.person, licence_type=kind, validity_rule=kind.validity_rule,
        status=Licence.Status.REQUESTED, origin=Licence.Origin.CLUB,
        starts_on=datetime.date(2027, 3, 15), expires_on=datetime.date(2027, 12, 31),
        price_kind="member", price_cents=9000,
    )  # fmt: skip
    login_admin(page, live_server.url, make_admin(username, role).login)
    page.goto(f"{live_server.url}{reverse('administration:licences')}")
    expect(page.get_by_role("table")).to_contain_text(NAME)
    return member


def test_the_name_opens_the_member_file(page, live_server, transactional_db, review):
    member = _open(page, live_server, "secretaria.prova", "secretary")
    review("llicencies-amb-enllac")
    page.get_by_role("table").get_by_role("link", name=NAME, exact=True).click()
    detail = reverse("administration:member_detail", args=[member.pk])
    expect(page).to_have_url(f"{live_server.url}{detail}")
    expect(page.get_by_role("heading", name="Pere Soci Inventat", level=1)).to_be_visible()


def test_without_the_members_permission_the_name_is_plain_text(
    page, live_server, transactional_db, review
):
    _open(page, live_server, "presidencia.prova", "president")
    expect(page.get_by_role("link", name=NAME, exact=True)).to_have_count(0)
    review("llicencies-sense-enllac")
