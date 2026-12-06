"""Menú de la web pública al navegador (T-DX-170): un visitant obre una pàgina pública amb un menú
de vuit enllaços desat, amb el text de la capçalera i el peu (part 2) i el menú del peu (T-DX-176),
i obre «Més». Captures a 1280, 1024, 390 i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.website import menus
from apps.website.models import Menu, MenuItem

from .conftest import make_admin

pytestmark = pytest.mark.e2e

ETIQUETES = (
    "Inici",
    "Qui som",
    "Cursos",
    "Sortides",
    "Projectes",
    "Notícies",
    "Galeria",
    "Contacte",
)


def test_the_visitor_opens_more_in_the_public_menu(page, live_server, transactional_db, review):
    editor = make_admin("presidencia.prova", "president")
    MenuItem.objects.all().delete()  # la migració en sembra uns quants
    menu, _ = Menu.objects.get_or_create(code=menus.MAIN, defaults={"name": "Menú principal"})
    for n, label in enumerate(ETIQUETES, start=1):
        url = "/noticies/" if label == "Notícies" else "/ajuda/"
        menus.save_item(None, actor=editor, menu=menu, label=label, url=url, order=n)
    menus.save_chrome(
        actor=editor,
        header_text="Club de busseig de Barcelona (inventat)",
        footer_text="Carrer inventat, 1 · Barcelona\nTel. 000 000 000",
    )
    peu, _ = Menu.objects.get_or_create(code=menus.FOOTER, defaults={"name": "Menú del peu"})
    for n, label in enumerate(("Avís legal (inventat)", "Política de galetes (inventada)"), 1):
        menus.save_item(None, actor=editor, menu=peu, label=label, url="/ajuda/", order=n)
    page.goto(f"{live_server.url}{reverse('website:news_list')}")
    nav = page.get_by_role("navigation", name="Navegació principal")
    expect(nav.get_by_role("link", name="Inici")).to_be_visible()
    expect(page.get_by_text("Club de busseig de Barcelona (inventat)")).to_be_visible()
    expect(page.locator("footer.peu-public")).to_contain_text("Carrer inventat, 1")
    peu_nav = page.get_by_role("navigation", name="Enllaços del peu")
    expect(peu_nav.get_by_role("link", name="Avís legal (inventat)")).to_be_visible()
    review("menu-public")
    nav.locator("summary", has_text="Més").click()
    expect(nav.get_by_role("link", name="Contacte")).to_be_visible()
    review("menu-public-mes")


def test_more_stays_on_screen_and_labels_never_wrap(page, live_server, transactional_db):
    """T-DX-200: a 320 px el desplegable de «Més» no surt de la pantalla; a 1024 px la pastilla
    només porta els tres primers enllaços (la resta, a «Més») i cap etiqueta llarga es parteix.
    Etiquetes com les de cris1954.cat: tres de curtes i després de llargues."""
    editor = make_admin("presidencia.prova", "president")
    MenuItem.objects.all().delete()
    menu, _ = Menu.objects.get_or_create(code=menus.MAIN, defaults={"name": "Menú principal"})
    labels = ("Inici", "Qui som", "Serveis", "Breu història del club", "Coneix la teva federativa")
    labels += ("Galeria de cartells de les activitats",)
    for n, label in enumerate(labels, start=1):
        menus.save_item(None, actor=editor, menu=menu, label=label, url="/ajuda/", order=n)
    nav = page.get_by_role("navigation", name="Navegació principal")
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}{reverse('website:news_list')}")
    nav.locator("summary", has_text="Més").click()
    box = nav.locator(".nav-mes details > ul").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 320
    page.set_viewport_size({"width": 1024, "height": 800})
    pill = nav.locator("li.nav-escriptori a", has_text="Coneix la teva federativa")
    expect(pill).to_be_hidden()
    page.set_viewport_size({"width": 1280, "height": 800})
    expect(pill).to_be_visible()
    for label in labels[3:]:
        link = nav.locator("li.nav-escriptori a", has_text=label)
        assert link.bounding_box()["height"] < 48  # una sola línia
