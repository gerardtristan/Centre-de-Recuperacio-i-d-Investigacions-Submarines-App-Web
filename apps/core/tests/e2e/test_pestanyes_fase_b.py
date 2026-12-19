"""Fase B del mapa de funcions per perfil (`docs/plans/mapa-funcions-per-perfil.md` §7.2): entrades
germanes que passen a ser pestanyes d'una sola entrada del menú (P-1120 A). Persones: «Altes i
sol·licituds» i «Llicències»; Cobraments: «Remeses i retornats» i «Mandats i campanya». Captures a
1280 i 390 px i, a 320 px, sense desbordament. Només dades inventades."""

import re

import pytest
from playwright.sync_api import expect

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def strip(page):
    return page.get_by_role("navigation", name="Pestanyes d'aquesta secció")


def test_the_requests_tabs_are_three_whole_pages(page, live_server, texts, review):
    """T-DX-331: de l'entrada «Altes i sol·licituds» a les tres pantalles, per pestanyes."""
    admin = make_admin("admin.faseb", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Altes i sol·licituds").click()
    expect(page).to_have_title(re.compile("^Altes pendents"))
    expect(strip(page).get_by_role("link")).to_have_text(
        ["Altes", "Canvis i baixes", "Alta presencial"]
    )
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Altes")
    review("pestanyes-altes")

    strip(page).get_by_role("link", name="Canvis i baixes").click()
    expect(page).to_have_title(re.compile("^Sol·licituds de canvi i baixa"))
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Canvis i baixes")
    expect(page.locator("#barra-lateral").locator('a[aria-current="page"]')).to_have_text(
        "Altes i sol·licituds"
    )
    review("pestanyes-canvis")

    strip(page).get_by_role("link", name="Alta presencial").click()
    expect(page).to_have_title(re.compile("^Alta presencial"))
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Alta presencial")
    review("pestanyes-alta-presencial")


def test_the_licence_tabs_are_three_whole_pages(page, live_server, texts, review):
    """T-DX-331: «Llicències» (el llistat, les per confirmar del 06 i les de la fitxa del 01)."""
    admin = make_admin("admin.faseb", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Llicències").click()
    expect(strip(page).get_by_role("link")).to_have_text(
        ["Llistat", "Per confirmar", "Registres de la fitxa"]
    )
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Llistat")
    review("pestanyes-llicencies")

    strip(page).get_by_role("link", name="Per confirmar").click()
    expect(page).to_have_title(re.compile("^Llicències per confirmar"))
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Per confirmar")
    review("pestanyes-llicencies-confirmar")

    strip(page).get_by_role("link", name="Registres de la fitxa").click()
    expect(page).to_have_title(re.compile("^Llicències per confirmar \\(fitxa\\)"))
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Registres de la fitxa")
    expect(page.locator("#barra-lateral").locator('a[aria-current="page"]')).to_have_text(
        "Llicències"
    )
    review("pestanyes-llicencies-fitxa")


def test_the_strip_is_reachable_with_the_keyboard(page, live_server, texts):
    """Les pestanyes són enllaços: es recorren amb Tab i s'activen amb Intro, sense JavaScript."""
    admin = make_admin("admin.faseb", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Altes i sol·licituds").click()
    strip(page).get_by_role("link", name="Altes").focus()
    page.keyboard.press("Tab")
    expect(strip(page).get_by_role("link", name="Canvis i baixes")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page).to_have_title(re.compile("^Sol·licituds de canvi i baixa"))


@pytest.mark.parametrize(
    ("entry", "tabs", "titles", "shot"),
    [
        (
            "Pàgines i destacades",
            ["Pàgines", "Activitats destacades"],
            ["^Pàgines de la web", "^Activitats destacades"],
            "web-pagines",
        ),
        (
            "Ajuda de la web",
            ["Preguntes freqüents", "Tutorials"],
            ["^Preguntes freqüents", "^Tutorials"],
            "web-ajuda",
        ),
        ("Contacte", ["Missatges", "Motius"], ["^Contacte", "^Motius de contacte"], "web-contacte"),
    ],
    ids=["pagines", "ajuda", "contacte"],  # ASCII: el nom de la carpeta de captures en surt
)
def test_the_web_tabs_are_whole_pages(page, live_server, texts, review, entry, tabs, titles, shot):
    """T-DX-333: les entrades germanes de la «Web pública» són pestanyes d'una sola entrada."""
    admin = make_admin("admin.faseb", "administrator")
    login_admin(page, live_server.url, admin.login)
    # El grup, pel seu nom: «Contacte» també és dins del text d'un altre grup.
    page.locator("#barra-lateral summary", has_text="Web pública").click()
    menu_entry(page, entry).click()
    expect(page).to_have_title(re.compile(titles[0]))
    expect(strip(page).get_by_role("link")).to_have_text(tabs)
    expect(strip(page).locator('[aria-current="page"]')).to_have_text(tabs[0])
    review(f"pestanyes-{shot}-1")

    strip(page).get_by_role("link", name=tabs[1], exact=True).click()
    expect(page).to_have_title(re.compile(titles[1]))
    expect(strip(page).locator('[aria-current="page"]')).to_have_text(tabs[1])
    expect(page.locator("#barra-lateral").locator('a[aria-current="page"]')).to_have_text(entry)
    review(f"pestanyes-{shot}-2")


def test_the_returns_tabs_are_two_whole_pages(page, live_server, texts, review):
    """T-DX-332: «Remeses i retornats» (la remesa i el retornat, abans només des de les remeses)."""
    admin = make_admin("admin.faseb", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Remeses i retornats").click()
    expect(page).to_have_title(re.compile("^Remeses"))
    tabs = strip(page).get_by_role("link")
    expect(tabs).to_have_text(["Remeses", "Retornats"])
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Remeses")
    review("pestanyes-remeses")

    strip(page).get_by_role("link", name="Retornats").click()
    expect(page).to_have_title(re.compile("^Retornats"))
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Retornats")
    expect(page.locator("#barra-lateral").locator('a[aria-current="page"]')).to_have_text(
        "Remeses i retornats"
    )
    review("pestanyes-retornats")


def test_the_mandate_tabs_are_two_whole_pages(page, live_server, texts, review):
    """T-DX-332: «Mandats i campanya» (els mandats dels socis i la campanya per demanar-los)."""
    admin = make_admin("admin.faseb", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Mandats i campanya").click()
    expect(page).to_have_title(re.compile("^Mètodes i mandats"))
    tabs = strip(page).get_by_role("link")
    expect(tabs).to_have_text(["Mètodes i mandats", "Campanya de mandats"])
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Mètodes i mandats")
    review("pestanyes-mandats")

    strip(page).get_by_role("link", name="Campanya de mandats").click()
    expect(page).to_have_title(re.compile("^Campanya de mandats"))
    expect(strip(page).locator('[aria-current="page"]')).to_have_text("Campanya de mandats")
    expect(page.locator("#barra-lateral").locator('a[aria-current="page"]')).to_have_text(
        "Mandats i campanya"
    )
    review("pestanyes-campanya")
