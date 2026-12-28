"""Probador a l'editor de la web (T-DX-114 i T-DX-160 part 2, design-system §6.28), al
navegador: a 1280 px la vista prèvia és a la dreta dels blocs; els botons de dispositiu la pinten
a 390 px (mòbil) o a 1280 px escalada perquè càpiga al marc; si la columna és estreta, comença pel
mòbil (ENC-159). Pantalles a 1280, 1024, 390 i
320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_president_previews_a_page_on_each_device(page, live_server, transactional_db, review):
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    page.get_by_label("Títol").fill("Sortides (inventada)")
    page.get_by_label("Adreça").fill("sortides-inventada")
    page.get_by_role("button", name="Crea l'esborrany").click()
    expect(page.get_by_role("heading", name="Editor: Sortides (inventada)")).to_be_visible()

    # T-DX-160: l'editor marca l'entrada «Web pública › Pàgines i destacades» del menú (T-DX-333).
    expect(page.locator("#barra-lateral a[aria-current=page]")).to_have_text("Pàgines i destacades")
    dispositius = page.get_by_role("group", name="Dispositiu")
    expect(dispositius).to_be_visible()  # el JavaScript l'ensenya
    # ENC-159: a 1280 px la columna és estreta (l'escriptori quedaria a menys de la meitat).
    expect(dispositius.get_by_label("Mòbil")).to_be_checked()
    finestra = page.locator("[data-vista-previa]")
    vista = page.locator("[data-probador-vista]")

    # A 1280 px, la vista prèvia és a la dreta de la llista de blocs.
    blocs = page.locator("section[aria-labelledby=titol-blocs]").bounding_box()
    previa = page.locator(".editor-previa").bounding_box()
    assert previa["x"] >= blocs["x"] + blocs["width"]
    # L'escriptori es pinta a 1280 px i s'escala fins a l'amplada del marc.
    dispositius.get_by_text("Escriptori").click()
    assert finestra.evaluate("e => getComputedStyle(e).width") == "1280px"
    assert finestra.bounding_box()["width"] <= vista.bounding_box()["width"] + 1
    review("probador-escriptori")

    dispositius.get_by_text("Mòbil").click()
    expect(dispositius.get_by_label("Mòbil")).to_be_checked()
    assert finestra.evaluate("e => getComputedStyle(e).width") == "390px"
    assert abs(finestra.bounding_box()["width"] - 390) <= 1  # hi cap sense escalar
    review("probador-mobil")

    # Amb la columna ampla, es comença per l'escriptori, com abans.
    page.set_viewport_size({"width": 1920, "height": 1000})
    page.reload()
    expect(dispositius.get_by_label("Escriptori")).to_be_checked()
