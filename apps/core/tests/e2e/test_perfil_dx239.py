"""El perfil sense la columna d'ajuda (T-DX-239; auditoria T-DX-220, P1-3; P-985 A): l'ajuda és
al menú («Més» > «Ajuda») i les dues respostes editables queden al costat del que expliquen, a
«Dades personals» i a «Llicència». A 1280 i 390 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e

NAME_HELP = "Per canviar el nom o el document, adreça't a la secretaria."
LICENCE_HELP = "El tipus i la data d'alta els porta la secretaria."
MAIN_WIDTH = """() => document.querySelector('.columna-principal').getBoundingClientRect().width"""


def test_the_profile_has_no_help_column_and_the_help_sits_in_context(
    page, live_server, builder, member, review
):
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}{reverse('members:profile')}")
    expect(page.locator(".columna-lateral")).to_have_count(0)
    expect(page.get_by_role("heading", name="Ajuda")).to_have_count(0)
    data = page.locator("section", has=page.get_by_role("heading", name="Dades personals"))
    expect(data.get_by_text(NAME_HELP)).to_be_visible()
    licence = page.locator("section", has=page.get_by_role("heading", name="Llicència"))
    expect(licence.get_by_text(LICENCE_HELP)).to_be_visible()
    review("perfil-sense-columna")
    page.set_viewport_size({"width": 1280, "height": 900})
    assert page.evaluate(MAIN_WIDTH) <= 40 * 16 + 1  # --amplada-formulari, com abans
