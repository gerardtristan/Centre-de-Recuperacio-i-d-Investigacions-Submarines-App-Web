"""T-DX-246 (auditoria T-DX-220, P2): els blocs de la web i el selector de persones són mostraris,
no pantalles: l'índex els posa a part i l'etiqueta diu «Mostrari». Les fotos dels blocs es carreguen
quan s'hi arriba (`loading="lazy"`, correcte a la web pública): a la captura de pàgina sencera de
l'auditoria sortien buides, però hi són."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e

# Una diapositiva que s'amaga mentre la prova avança no ha de carregar la foto (lazy).
LOADED_JS = "img => !img.checkVisibility() || (img.complete && img.naturalWidth > 0)"


def test_showcases_are_apart_and_their_photos_load(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/")
    showcases = page.get_by_role("heading", name="Mostrari del sistema de disseny")
    expect(showcases).to_be_visible()
    after = page.locator("h2 ~ ul")
    expect(after.get_by_role("link", name="Blocs de la web")).to_be_visible()
    expect(after.get_by_role("link", name="Selector de persones")).to_be_visible()
    expect(page.locator("h1 ~ ul").first.get_by_role("link", name="Blocs de la web")).to_have_count(
        0
    )
    review("index-amb-mostrari")

    after.get_by_role("link", name="Blocs de la web").click()
    expect(page.locator(".en-construccio")).to_have_text("Mostrari")
    # les amagades (una altra diapositiva) no es carreguen fins que es mostren
    # Les visibles es prenen una sola vegada: `:visible` amb `nth` es tornava a calcular a cada
    # foto i, si canviava la diapositiva, l'índex ja no existia (CI de la #776).
    photos = page.locator("main img:visible").element_handles()
    assert photos
    for photo in photos:
        photo.evaluate("img => img.scrollIntoView({block: 'center'})")
        page.wait_for_function(LOADED_JS, arg=photo)

    page.goto(f"{live_server.url}/en-construccio/selector-persones/")
    expect(page.locator(".en-construccio")).to_have_text("Mostrari")
    expect(page.get_by_text("Persona inventada 0", exact=True)).to_have_count(0)
    review("selector-persones-mostrari")
