"""T-DX-248 (auditoria T-DX-220, P2, files «avaries-material» i «publicar-activitat»): a les
pantalles en construcció, el botó principal es veu principal encara que sigui desactivat;
«Comunicar una avaria» sense el metatext i amb «Tria un fitxer»; a «Publicar una activitat», les
comprovacions just damunt de «Publica»."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_previews_keep_the_primary_and_the_checks_by_it(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/avaries-material/")
    expect(page.get_by_text("Pantalla proposada")).to_have_count(0)
    send = page.get_by_role("button", name="Envia l'avaria")
    expect(send).to_be_disabled()  # continua sense fer res
    expect(send).to_have_css("border-top-style", "solid")
    expect(send).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
    expect(page.locator("[data-zona-magnetica] .zm-tria-fitxer .boto")).to_have_text(
        "Tria un fitxer"
    )
    review("avaries-material")

    page.goto(f"{live_server.url}/en-construccio/publicar-activitat/")
    publish = page.get_by_role("button", name="Publica")
    expect(publish).to_be_disabled()
    expect(publish).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
    # les comprovacions, just abans dels botons, dins del mateix formulari
    expect(page.locator("fieldset .pregon-comprovacions + .averia-accions")).to_have_count(1)
    expect(page.locator("aside .pregon-comprovacions")).to_have_count(0)
    review("publicar-activitat")
