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
    # T-M08-08: el panell de comunicació ja té els blocs del 07 (cap subscriptor: «0», ENC-128).
    expect(page.get_by_text("Subscriptors confirmats").first).to_be_visible()
    # T-M08-11: cada desglossament és un gràfic amb la taula alternativa. Sense socis, les xifres
    # són «0» i la barra no té llargada.
    page.locator("main").get_by_role("link", name="Socis", exact=True).click()
    chart = page.get_by_role("figure", name="Socis actius per tipus")
    expect(chart).to_be_visible()
    altes = page.get_by_role("figure", name="Altes", exact=True)
    expect(altes.locator(".grafic-fila").first).to_be_visible()
    expect(altes.locator(".grafic-valor").first).to_have_text("0")
    altes.get_by_text("Veure-ho en una taula").click()
    table = altes.get_by_role("table")
    expect(table.get_by_role("columnheader", name="Mes")).to_be_visible()
    expect(table.get_by_role("rowheader", name="Total")).to_be_visible()
    review("dashboard-socis-grafics")


def test_enc128_small_groups_and_totals_are_exact(
    page, live_server, transactional_db, review, monkeypatch
):
    """ENC-128 (decisió 134; RN-M08-02): «Socis actius per tipus» amb 3 + 1 actius diu «3» i «1»,
    amb barra, i el total «4» al gràfic i a la taula alternativa; la targeta «Socis actius» del
    panell general, que n'és la suma, també «4», i «Socis impagats», amb un de sol, «1». Abans
    sortien «menys de 3», «amagat» i «menys de 5». Recomptes inventats."""
    # Un tipus real sempre té nom (obligatori al model i al formulari dels ajustos); sense la fila
    # al catàleg, el panell mostraria el codi («youth»), en anglès.
    MembershipType.objects.create(code="youth", name="Juvenil", annual_fee_cents=3500)
    by_type = {("full", "active"): 3, ("youth", "active"): 1, ("full", "unpaid"): 1}
    stats = MemberStats(by_type, 0, 0)
    monkeypatch.setattr(panels.members, "stats", lambda on: stats)
    cache.clear()
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    url = reverse("administration:dashboard_panel", args=["members"])
    page.goto(f"{live_server.url}{url}")
    chart = page.get_by_role("figure", name="Socis actius per tipus")
    expect(chart.locator(".grafic-valor")).to_have_text(["3", "1"])
    expect(chart.locator(".grafic-barra")).to_have_count(2)
    expect(chart.locator(".grafic-total")).to_have_text("Total: 4")
    expect(chart.locator(".grafic-fila", has_text="Juvenil")).to_be_visible()
    expect(chart.get_by_text("youth")).to_have_count(0)
    chart.get_by_text("Veure-ho en una taula").click()
    expect(chart.locator("tbody td")).to_have_text(["3", "1"])
    expect(chart.locator("tfoot td")).to_have_text("4")
    review("dashboard-xifres-exactes-socis")
    page.goto(f"{live_server.url}{reverse('administration:dashboard')}")
    for name, figure in (("Socis actius", "4"), ("Socis impagats", "1")):
        card = page.locator(".targeta", has=page.get_by_role("heading", name=name, exact=True))
        expect(card.locator(".parrilla-xifra")).to_have_text(figure)
    for gone in ("≈", "menys de"):
        expect(page.locator("main").get_by_text(gone)).to_have_count(0)
    expect(page.locator("main").get_by_text("amagat", exact=True)).to_have_count(0)
    review("dashboard-xifres-exactes-general")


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
