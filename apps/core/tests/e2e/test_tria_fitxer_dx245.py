"""T-DX-245 (auditoria T-DX-220, P2 «Formularis», CF3d): els camps de fitxer de la importació de
Cluber i de dues pantalles en construcció diuen «Tria un fitxer» en català (zona-magnetica amb
data-tria, T-DX-120) i no «Choose File» en la llengua del navegador. El servidor ho torna a
comprovar tot; un camp desactivat no rep cap fitxer arrossegat."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from conftest import PASSWORD

from .conftest import login_admin

pytestmark = pytest.mark.e2e

DROP_JS = """(zona) => {
  const dt = new DataTransfer();
  dt.items.add(new File(["x"], "comprovant.pdf", { type: "application/pdf" }));
  zona.dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
  return zona.querySelector('input[type="file"]').files.length;
}"""


def test_cluber_import_says_choose_a_file_in_catalan(page, live_server, texts, tmp_path, review):
    login_admin(page, live_server.url, texts.login)
    page.goto(f"{live_server.url}{reverse('administration:cluber_preview')}")
    zone = page.locator("[data-zona-magnetica]")
    expect(zone.locator(".zm-tria-fitxer .boto")).to_have_text("Tria un fitxer")
    field = page.get_by_label("Fitxer CSV de Cluber")
    note = tmp_path / "nota.txt"
    note.write_text("no és un CSV")
    field.set_input_files(note)
    expect(zone).to_have_class(re.compile("te-error"))
    expect(zone.locator(".zm-error")).to_contain_text("no és un CSV ni un Excel")
    csv = tmp_path / "socis-inventats.csv"
    csv.write_text("Nom;Cognoms\nPersona;Inventada\n", encoding="utf-8")
    field.set_input_files(csv)
    expect(zone).to_have_class(re.compile("te-fitxer"))
    expect(zone.locator(".zm-resum")).to_contain_text("socis-inventats.csv")
    review("cluber-tria-un-fitxer")


def test_previews_say_choose_a_file_and_a_disabled_field_takes_no_drop(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/comprovant-transferencia/")
    zone = page.locator("[data-zona-magnetica]")
    expect(zone.locator(".zm-tria-fitxer .boto")).to_have_text("Tria un fitxer")
    # el formulari de la pantalla és desactivat: arrossegar-hi un fitxer no l'omple
    assert zone.evaluate(DROP_JS) == 0
    expect(zone).not_to_have_class(re.compile("te-fitxer"))
    # i el botó es veu desactivat, com els altres botons desactivats (vora discontínua)
    expect(zone.locator(".zm-tria-fitxer .boto")).to_have_css("border-top-style", "dashed")
    review("comprovant-tria-un-fitxer")

    page.goto(f"{live_server.url}/en-construccio/publicar-activitat/")
    zone = page.locator("[data-zona-magnetica]")
    expect(zone.locator(".zm-tria-fitxer .boto")).to_have_text("Tria un fitxer")
    review("publicar-tria-un-fitxer")
