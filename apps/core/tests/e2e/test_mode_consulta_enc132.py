"""ENC-132 (c) (decisió 134): «Mode consulta» al navegador, amb els rols que hi poden fer canvis.
Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.treasury.tests.test_reconciliation import lines

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_who_only_looks_sees_it_and_who_can_act_does_not(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresoreria.consulta", "treasurer")
    lines(treasurer, (4200, "INGRES DESCONEGUT"))
    only_looks = make_admin(
        "admin.consulta",
        "administrator",
        without=["treasury.reconcile", "treasury.exclude", "core.bank_statement.import"],
    )
    badge = page.locator(".mode-consulta")
    url = f"{live_server.url}{reverse('administration:treasury_reconciliation')}"

    login_admin(page, live_server.url, only_looks.login)
    page.goto(url)
    expect(badge).to_contain_text("Hi poden fer canvis: Tresorer.")
    expect(page.locator("[data-passos]")).to_have_count(0)
    review("conciliacio-consulta")

    page.context.clear_cookies()
    login_admin(page, live_server.url, treasurer.login)
    page.goto(url)
    expect(page.get_by_role("link", name="Casa a mà")).to_be_visible()
    expect(badge).to_have_count(0)

    page.context.clear_cookies()
    login_admin(page, live_server.url, make_admin("junta.consulta", "board").login)
    page.goto(f"{live_server.url}{reverse('administration:licences_prices')}")
    expect(badge).to_contain_text("Administrador, President, Tresorer")
    review("preus-consulta")
