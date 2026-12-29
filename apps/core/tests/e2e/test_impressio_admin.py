"""En imprimir una pantalla (rebuts, informes, certificats), cap navegació: ni la barra lateral, ni
les pestanyes, ni la barra del mòbil, i el contingut fa servir tota l'amplada."""

import pytest
from playwright.sync_api import expect

from .conftest import login_admin, settle

pytestmark = pytest.mark.e2e


def test_printing_leaves_out_the_navigation(page, live_server, secretary):
    login_admin(page, live_server.url, secretary.login)
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 900})
        page.emulate_media(media="print")
        settle(page)
        for chrome in (".barra-lateral", ".solapes", ".ramillete", ".capcalera-compte"):
            for found in page.locator(chrome).all():
                expect(found).to_be_hidden()
        assert page.locator("main").bounding_box()["x"] < 100  # sense la columna de la barra
