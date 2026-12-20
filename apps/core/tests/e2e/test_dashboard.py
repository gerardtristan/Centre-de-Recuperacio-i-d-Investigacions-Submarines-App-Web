"""Dashboard al navegador (T-M08-09): el tresorer obre el panell general, canvia al panell econòmic
amb el trimestre, veu el panell de comunicació i obre la taula alternativa d'un gràfic del panell de
socis (T-M08-11, CA-M08-11). Pantalles a 1280, 390 i 320 px. Dades
inventades."""

import pytest
from django.core.cache import cache
from django.urls import reverse
from playwright.sync_api import expect

from apps.dashboard import panels
from apps.members.models import MembershipType
from apps.members.services import MemberStats

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_treasurer_opens_the_dashboard(page, live_server, transactional_db, review):
    cache.clear()
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:dashboard')}")
    expect(page.get_by_role("heading", name="Panell General")).to_be_visible()
    expect(page.get_by_text("Què vol dir?").first).to_be_visible()
    review("dashboard-general")
    # T-DX-242: «Què vol dir?» és plegat i la definició s'obre amb el resum (sense JavaScript).
    definition = page.get_by_text("Socis amb l'estat «actiu» el darrer dia del període.")
    expect(definition).to_be_hidden()
    page.locator("summary", has_text="Què vol dir?").first.click()
    expect(definition).to_be_visible()
    assert page.locator("summary", has_text="Què vol dir?").first.bounding_box()["height"] >= 44
    page.locator("main").get_by_role("link", name="Econòmic", exact=True).click()
    page.get_by_label("Període").select_option("quarter")
    page.get_by_role("button", name="Mostra").click()
    expect(page.get_by_role("heading", name="Panell Econòmic")).to_be_visible()
    review("dashboard-economic")
    page.locator("main").get_by_role("link", name="Comunicació", exact=True).click()
    # T-M08-08: el panell de comunicació ja té els blocs del 07 (cap subscriptor: «menys de 3»).
    expect(page.get_by_text("Subscriptors confirmats").first).to_be_visible()
    # T-M08-11: cada desglossament és un gràfic amb la taula alternativa. Sense socis, les xifres
    # són «menys de 3» i no tenen barra.
    page.locator("main").get_by_role("link", name="Socis", exact=True).click()
    chart = page.get_by_role("figure", name="Socis actius per tipus")
    expect(chart).to_be_visible()
    altes = page.get_by_role("figure", name="Altes", exact=True)
    expect(altes.locator(".grafic-fila").first).to_be_visible()
    expect(altes.locator(".grafic-barra")).to_have_count(0)
    altes.get_by_text("Veure-ho en una taula").click()
    table = altes.get_by_role("table")
    expect(table.get_by_role("columnheader", name="Mes")).to_be_visible()
    expect(table.get_by_role("rowheader", name="Total")).to_be_visible()
    review("dashboard-socis-grafics")


def test_p847_a_total_with_hidden_groups_is_rounded(
    page, live_server, transactional_db, review, monkeypatch
):
    """P-847 (decisió 111): «Socis actius per tipus» té un grup petit («menys de 3») i un d'amagat;
    el total, 162 de debò, surt «≈ 160» dins de `.grafic-total` i a la taula alternativa, i la
    targeta «Socis actius» del panell general, que n'és la suma, també. Recomptes inventats."""
    # Un tipus real sempre té nom (obligatori al model i al formulari dels ajustos); sense la fila
    # al catàleg, el panell mostraria el codi («youth»), en anglès.
    MembershipType.objects.create(code="youth", name="Juvenil", annual_fee_cents=3500)
    by_type = {("full", "active"): 120, ("supporter", "active"): 40, ("youth", "active"): 2}
    stats = MemberStats(by_type, 0, 0)
    monkeypatch.setattr(panels.members, "stats", lambda on: stats)
    cache.clear()
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    url = reverse("administration:dashboard_panel", args=["members"])
    page.goto(f"{live_server.url}{url}")
    chart = page.get_by_role("figure", name="Socis actius per tipus")
    expect(chart.locator(".grafic-valor")).to_have_text(["120", "amagat", "menys de 3"])
    expect(chart.locator(".grafic-total")).to_have_text("Total: ≈ 160")
    expect(chart.locator(".grafic-fila", has_text="Juvenil")).to_be_visible()
    expect(chart.get_by_text("youth")).to_have_count(0)
    chart.get_by_text("Veure-ho en una taula").click()
    expect(chart.locator("tbody td")).to_have_text(["120", "amagat", "menys de 3"])
    expect(chart.locator("tfoot td")).to_have_text("≈ 160")
    review("dashboard-total-aproximat")
    page.goto(f"{live_server.url}{reverse('administration:dashboard')}")
    card = page.locator(
        ".targeta", has=page.get_by_role("heading", name="Socis actius", exact=True)
    )
    expect(card.locator(".parrilla-xifra")).to_have_text("≈ 160")
    review("dashboard-total-aproximat-general")


def test_p870_a_total_of_4_with_a_hidden_group_says_less_than_5(
    page, live_server, transactional_db, review, monkeypatch
):
    """P-870 B (decisió 112): 3 + 1 actius; el 1 surt «menys de 3» i el 3, amagat. El total del
    gràfic, el de la taula i la targeta «Socis actius» diuen «menys de 5», mai «≈». Inventat."""
    MembershipType.objects.create(code="youth", name="Juvenil", annual_fee_cents=3500)
    stats = MemberStats({("full", "active"): 3, ("youth", "active"): 1}, 0, 0)
    monkeypatch.setattr(panels.members, "stats", lambda on: stats)
    cache.clear()
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    url = reverse("administration:dashboard_panel", args=["members"])
    page.goto(f"{live_server.url}{url}")
    chart = page.get_by_role("figure", name="Socis actius per tipus")
    expect(chart.locator(".grafic-total")).to_have_text("Total: menys de 5")
    chart.get_by_text("Veure-ho en una taula").click()
    expect(chart.locator("tfoot td")).to_have_text("menys de 5")
    review("dashboard-total-petit")
    page.goto(f"{live_server.url}{reverse('administration:dashboard')}")
    card = page.locator(
        ".targeta", has=page.get_by_role("heading", name="Socis actius", exact=True)
    )
    expect(card.locator(".parrilla-xifra")).to_have_text("menys de 5")
    expect(page.locator("main").get_by_text("≈")).to_have_count(0)


def test_p1122_the_board_finds_the_dashboard_in_its_menu(
    page, live_server, transactional_db, review
):
    """P-1122 A (19/12/2026): la Junta té DB1; l'entrada surt al menú i el dashboard s'obre en
    lectura, sense cap acció (DB2)."""
    cache.clear()
    board = make_admin("junta.prova", "board")
    login_admin(page, live_server.url, board.login)
    page.goto(f"{live_server.url}{reverse('administration:home')}")
    link = page.get_by_role("link", name="Dashboard", exact=True).first
    expect(link).to_be_visible()
    review("junta-inici")
    link.click()
    expect(page.get_by_role("heading", name="Panell General")).to_be_visible()
    review("junta-dashboard")
