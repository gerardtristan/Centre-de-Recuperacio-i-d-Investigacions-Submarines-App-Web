"""P1-2b (1a part) al navegador: el dashboard, els pagaments, les remeses i el registre sense codis
interns ni valors tècnics. Captures a 1280 i 390 px. Només dades inventades."""

import re

import pytest
from django.core.cache import cache
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import AuditEntry
from apps.payments.models import ProviderEvent

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
CODE = re.compile(r"\b(RN-M?\d|VC-\d|CA-M\d|P-\d|Q-\d|T-M\d|T-DX)")


def no_codes(page):
    assert not CODE.search(page.locator("main").inner_text())


def test_tresorer_dashboard_pagaments_i_remeses(page, live_server, transactional_db, capture):
    cache.clear()
    ProviderEvent.objects.create(
        provider_code="fake",
        payload_hash="3" * 64,
        event_type="paid",
        order_id="ORD-PROVA-3",
        amount_cents=3500,
        result=ProviderEvent.Result.TO_REVIEW,
    )
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:dashboard')}")
    expect(page.get_by_text("Què vol dir?").first).to_be_visible()
    no_codes(page)
    capture("dashboard")

    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    events = page.locator("#notificacions-sense-intent")
    expect(events).to_contain_text("Proveïdor de proves")
    expect(events.get_by_role("cell", name="Pagat", exact=True)).to_be_visible()
    no_codes(page)
    capture("pagaments")

    page.goto(f"{live_server.url}{reverse('administration:payments_remittances')}")
    expect(page.get_by_text("Una etiqueta per trobar-la, per exemple «2026-12».")).to_be_visible()
    no_codes(page)
    capture("remeses")


def test_administrador_registre_llegible(page, live_server, transactional_db, capture):
    admin = make_admin("admin.prova", "administrator")
    AuditEntry.objects.create(
        actor_kind="account",
        actor_account=admin,
        action="settings.changed",
        target_type="core.setting",
        target_id="111",
        field="website.contact_enabled",
        old_value=False,
        new_value=True,
        reason="Pàgines inicials",
    )
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:audit_log')}")
    table = page.get_by_role("table")
    expect(table.get_by_role("cell", name="Ha entrat").first).to_be_visible()
    expect(table.get_by_role("cell", name="Ajust canviat")).to_be_visible()
    expect(table.get_by_role("cell", name="Sí", exact=True)).to_be_visible()
    expect(table.get_by_role("cell", name="No", exact=True)).to_be_visible()
    expect(table).not_to_contain_text("auth.login_succeeded")
    no_codes(page)
    capture("registre")
