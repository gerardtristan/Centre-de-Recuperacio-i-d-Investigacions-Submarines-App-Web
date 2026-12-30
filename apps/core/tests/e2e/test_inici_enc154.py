"""ENC-154 (§6.52): la pàgina d'inici, al mostrari. El camp gran porta el text a la finestra de la
cerca i no en queda res; les dreceres s'afegeixen, s'ordenen (arrossegant i amb el teclat) i es
treuen enviant el formulari al servidor, aquí simulat."""

import re
from datetime import date
from urllib.parse import parse_qs

import pytest
from django.conf import settings as django_settings
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Person
from apps.members.models import Member, MembershipType

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_home_page_search_and_shortcuts(
    page, live_server, transactional_db, settings, review, page_checks
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_admin(page, live_server.url, make_admin("inici.prova", "equipment_manager").login)

    sent = []

    def save(route):
        if route.request.method != "POST":
            return route.continue_()
        sent.append(parse_qs(route.request.post_data))
        route.fulfill(status=200, content_type="text/html", body="<!doctype html><title>.</title>")

    preview = f"/{django_settings.ADMIN_URL_PATH}/en-construccio/inici-admin/"
    page.route(f"**{preview}", save)
    page.route(
        "**/inici-admin/resultats/",
        lambda route: route.fulfill(status=200, content_type="text/html", body=""),
    )
    page.goto(f"{live_server.url}{preview}")
    page_checks.ignore("inici-admin/resultats/ (net::ERR_ABORTED)")

    # El cercador, amb el cursor a dins; el que s'hi escriu passa a la finestra i no hi queda.
    field = page.locator("[data-cerca-inici] input")
    expect(field).to_be_focused()
    page.keyboard.type("llosa")
    dialog = page.get_by_role("dialog", name="Cerca-ho tot")
    expect(dialog.get_by_role("combobox")).to_have_value("llosa")
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(field).to_be_focused()
    expect(field).to_have_value("")
    review("inici")

    # Afegir: el formulari s'obre en una finestra i avisa de no posar dades de ningú.
    first = page.locator(".dreceres").first
    first.locator("summary.drecera-nova").press("Enter")
    add = page.get_by_role("dialog", name="Afegeix una drecera")
    expect(add).to_contain_text("No hi posis dades de ningú.")
    add.get_by_label("Adreça").fill("/gestio/socis/?estat=impagat")
    add.get_by_label("Nom").fill("Impagats")
    add.get_by_role("radio", name="Carpeta").check()
    review("inici-afegeix")
    page.keyboard.press("Escape")

    # Al màxim no hi ha botó d'afegir i es diu per què.
    full = page.locator(".dreceres").nth(2)
    expect(full.locator(".drecera-nova")).to_have_count(0)
    expect(full).to_contain_text("Ja en tens 24, el màxim.")

    # Ordenar arrossegant: s'envia l'ordre sencer.
    tiles = first.locator("li[data-id]")
    tiles.nth(0).drag_to(tiles.nth(1), target_position={"x": 100, "y": 40})
    page.wait_for_function("document.title === '.'")
    assert sent[-1]["id"] == ["2", "1", "3", "4", "5"]

    # Amb el teclat: «Avall» a la primera.
    page.goto(f"{live_server.url}{preview}")
    first.get_by_text("Ordena o treu dreceres").press("Enter")
    # El lector hi posa un espai davant dels dos punts (text amagat a part)
    first.get_by_role("button", name=re.compile(r"^Avall ?: Socis impagats$")).press("Enter")
    page.wait_for_function("document.title === '.'")
    assert sent[-1]["id"] == ["1"] and sent[-1]["move"] == ["down"]


def test_the_home_page_on_a_phone_does_not_steal_the_keyboard(
    browser, live_server, transactional_db, settings
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    try:
        page = context.new_page()
        login_admin(page, live_server.url, make_admin("inici.mobil", "equipment_manager").login)
        page.goto(f"{live_server.url}/{django_settings.ADMIN_URL_PATH}/en-construccio/inici-admin/")
        field = page.locator("[data-cerca-inici] input")
        expect(field).to_be_visible()
        expect(field).not_to_be_focused()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    finally:
        context.close()


def test_the_shortcuts_with_the_real_server(page, live_server, transactional_db, review):
    """Del menú a l'inici: fer-ne una, enganxar un enllaç, un que no val, ordenar i treure. Una
    fitxa no proposa cap nom, i una pantalla que no pot ser drecera no ho ofereix."""
    member = Member.objects.create(
        person=Person.objects.create(first_name="Aina", last_name="Inventada", origin="in_person"),
        type=MembershipType.objects.get(code="full"),
        member_number=42,
        status="active",
        joined_on=date(2026, 1, 10),
    )
    login_admin(page, live_server.url, make_admin("inici.real", "administrator").login)
    site, sidebar = live_server.url, page.locator(".lateral-drecera summary")
    roster = reverse("administration:members_list") + "?estat=unpaid"

    def names():
        return page.locator(".dreceres-llista li[data-id]").all_inner_texts()

    page.goto(site + roster)
    sidebar.press("Enter")
    dialog = page.get_by_role("dialog", name="Fes-ne una drecera")
    expect(dialog.get_by_label("Nom")).to_have_value("Llistat de socis")
    expect(dialog).to_contain_text("No hi posis dades de ningú.")
    dialog.get_by_label("Nom").fill("Socis impagats")
    review("fes-drecera")
    dialog.get_by_role("button", name="Desa la drecera").click()
    expect(page.get_by_text("Fet: hem desat la drecera.")).to_be_visible()
    assert page.url == site + roster  # torna on era
    review("drecera-desada")

    page.goto(site + reverse("administration:member_detail", args=[member.pk]))
    sidebar.press("Enter")
    expect(dialog.get_by_label("Nom")).to_have_value("")
    page.goto(site + reverse("administration:member_edit", args=[member.pk]))
    expect(page.locator(".lateral-compte")).to_be_visible()
    expect(sidebar).to_have_count(0)

    home = site + reverse("administration:home")
    movements = site + reverse("administration:treasury_movements")
    page.goto(home)
    for url, name, icon, said in [
        ("https://example.org/", "De fora", "Llista", "no pot ser una drecera"),
        (movements + "?q=Aina", "Moviments", "Diners", "hem desat la drecera"),
        (site + reverse("administration:activity_calendar"), "Calendari", "Calendari", "hem desat"),
        (site + reverse("administration:audit_log"), "Documents", "Carpeta", "hem desat"),
    ]:
        page.locator("summary.drecera-nova").press("Enter")
        add = page.get_by_role("dialog", name="Afegeix una drecera")
        add.get_by_label("Adreça").fill(url)
        add.get_by_label("Nom").fill(name)
        add.get_by_role("radio", name=icon).check()
        add.get_by_role("button", name="Desa la drecera").click()
        expect(page.get_by_text(said)).to_be_visible()
        assert page.url == home
    assert names() == ["Socis impagats", "Moviments", "Calendari", "Documents"]
    expect(page.locator(".solapa a").first).not_to_have_text("…")  # el títol ha arribat
    review("inici-real")
    page.evaluate("scrollTo(0, 0)")
    # Sota la barra, a la vista i al DOM.
    said = page.locator("main > .missatges-pagina:first-child")
    assert page.locator(".solapes").bounding_box()["y"] < said.bounding_box()["y"]
    heights = page.locator(".dreceres-llista .drecera").evaluate_all(
        "cards => cards.map(card => card.getBoundingClientRect().height)"
    )
    assert len(set(heights)) == 1, heights  # «Afegeix una drecera», com les altres
    expect(page.locator(".inici-cerca kbd")).to_have_css("border-top-style", "solid")

    tiles = page.locator(".dreceres-llista li[data-id]")
    with page.expect_navigation():
        tiles.nth(0).drag_to(tiles.nth(1), target_position={"x": 100, "y": 40})
    assert names() == ["Moviments", "Socis impagats", "Calendari", "Documents"]
    for button in (r"^Avall ?: Moviments$", r"^Treu ?: Documents$"):
        page.get_by_text("Ordena o treu dreceres").press("Enter")
        with page.expect_navigation():
            page.get_by_role("button", name=re.compile(button)).press("Enter")
    assert names() == ["Socis impagats", "Moviments", "Calendari"]
    page.get_by_role("link", name="Moviments").last.click()
    assert page.url == movements  # el text de la cerca no s'ha desat
