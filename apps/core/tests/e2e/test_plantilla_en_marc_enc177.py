"""ENC-177, al navegador: l'exemple d'una plantilla es pinta dins d'un marc de la pantalla
«Pàgines» (mateix origen), a l'amplada que es demani. Sense el panell de DISSENY, el marc el posa
la prova. Pantalles a 1280, 390 i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_a_template_example_opens_in_a_frame_of_the_pages_screen(
    page, live_server, transactional_db, review
):
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_pages')}")
    address = reverse("administration:website_template_preview", args=["portada"])
    page.evaluate(
        """src => { const f = document.createElement("iframe");
                    f.title = "Portada"; f.src = src;
                    document.querySelector("main").append(f); }""",
        address,
    )
    frame = page.frame_locator("iframe[title=Portada]")
    expect(frame.get_by_role("heading", name="Portada", level=1)).to_be_visible()
    expect(frame.locator("article.pagina-lletra-club [data-bloc]").first).to_be_visible()
    page.goto(f"{live_server.url}{address}")
    review("plantilla-exemple")
