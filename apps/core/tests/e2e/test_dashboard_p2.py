"""Auditoria de disseny, P2 del dashboard (T-DX-220) al navegador: /gestio/dashboard/general/ porta
a /gestio/dashboard/; «Què vol dir?» plegat; «Inscripcions per mes» amb una sola línia quan totes
les files són amagades; els missatges de contacte enllacen a la safata; un saldo negatiu ho diu en
text. Captures a 1280 i 390 px. Només dades inventades."""

from datetime import date
from types import SimpleNamespace

import pytest
from django.core.cache import cache
from django.urls import reverse
from playwright.sync_api import expect

from apps.dashboard import panels

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_p2_dashboard(page, live_server, transactional_db, capture, monkeypatch):
    accounts = [
        SimpleNamespace(name="Caixa", active=True, balance_cents=-1250),
        SimpleNamespace(name="Banc", active=True, balance_cents=50000),
    ]
    monkeypatch.setattr(panels.treasury, "balances", lambda on: accounts)
    counts = {"confirmed_subscribers": 0, "pending_contact_messages": 2}
    monkeypatch.setattr(panels.website, "counts", lambda: counts)
    stats = SimpleNamespace(
        weekly={i: 0 for i in range(53)}, monthly={date(2026, m, 1): 1 for m in range(1, 13)},
        free_places=0, occupancy_percent=None, attendance_percent=None, confirmed=0, attended=0,
    )  # fmt: skip
    monkeypatch.setattr(panels.activity_stats, "stats", lambda *a, **k: stats)
    cache.clear()
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)

    general = reverse("administration:dashboard_panel", args=["general"])
    page.goto(f"{live_server.url}{general}?periode=year")
    assert page.url == f"{live_server.url}{reverse('administration:dashboard')}?periode=year"
    what = page.locator("summary", has_text="Què vol dir?").first
    expect(what).to_be_visible()
    expect(page.get_by_text("Socis amb l'estat «actiu»")).to_be_hidden()  # plegat
    expect(page.get_by_role("heading", name="Socis actius", exact=True)).to_be_visible()
    capture("general")

    page.locator("main").get_by_role("link", name="Econòmic", exact=True).click()
    card = page.locator(".targeta", has=page.get_by_role("heading", name="Saldos de tresoreria"))
    expect(card.locator(".grafic-valor").first).to_have_text("-12,50 € (en negatiu)")
    expect(
        card.get_by_role("link", name="Veure el detall de «Saldos de tresoreria»")
    ).to_be_visible()
    capture("economic")

    page.locator("main").get_by_role("link", name="Activitat", exact=True).click()
    card = page.locator(".targeta", has=page.get_by_role("heading", name="Inscripcions per mes"))
    expect(card).to_contain_text("Massa poques inscripcions per mostrar-les.")
    expect(card.locator(".grafic-fila")).to_have_count(0)
    expect(page.get_by_role("heading", name="Inscripcions per setmana")).to_have_count(0)
    capture("activitat")

    page.locator("main").get_by_role("link", name="Comunicació", exact=True).click()
    link = page.get_by_role("link", name="Veure el detall de «Missatges de contacte pendents»")
    expect(link).to_have_attribute("href", reverse("administration:website_contact"))
    capture("comunicacio")
