"""«Finances per àmbit» al navegador (ENC-166 a; MG8): el tresorer reparteix el període per
projecte, treu un àmbit de la suma i es queda amb un de sol. Pantalles a 1280, 390 i 320 px. Només
dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.money import euros
from apps.margins.tests.test_scopes_enc166 import build_world, query

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_treasurer_turns_the_scopes_on_and_off(page, live_server, transactional_db, review):
    treasurer = make_admin("tresorer.prova", "treasurer")
    world = build_world(make_admin("cursos.prova", "courses_manager"), treasurer)
    login_admin(page, live_server.url, treasurer.login)

    page.goto(live_server.url + reverse("administration:margin_scopes"))
    for name, value in query().items():
        field = page.locator(f'main [name="{name}"]')
        if name in ("departament", "agrupacio"):
            field.select_option(value)
        else:
            field.fill(value)
    page.get_by_role("button", name="Mostra les finances").click()
    total = page.get_by_role("row", name="Suma dels àmbits marcats")
    expect(total).to_contain_text(euros(12000 - 5500 + 300000 - 4300 + 11970))
    expect(page.get_by_text("Àmbits sumats: 4 de 4.")).to_be_visible()
    review("finances-tots")

    page.get_by_role("checkbox", name="Ajuts").uncheck()
    # Se suma sol en marcar o desmarcar, i el focus no es mou de la casella.
    expect(page.get_by_role("checkbox", name="Ajuts")).to_be_focused()
    expect(page.get_by_text("Àmbits sumats: 3 de 4.")).to_be_visible()
    expect(total).to_contain_text(euros(12000 - 5500 - 4300 + 11970))

    page.get_by_role("row", name=world.minka.name).get_by_role("link").click()
    expect(page.get_by_text("Àmbits sumats: 1 de 4.")).to_be_visible()
    expect(total).to_contain_text(euros(6500))
    review("finances-nomes-un")
