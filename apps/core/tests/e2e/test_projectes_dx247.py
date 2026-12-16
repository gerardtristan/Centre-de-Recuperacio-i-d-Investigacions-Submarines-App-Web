"""T-DX-247 (auditoria T-DX-220, P2): els projectes del Departament d'Història en una taula per
gestionar-los (estat amb símbol, responsable i darrera actualització), sense la imatge que només
sortia en passar-hi el ratolí (Vistazo, retirat). Contingut inventat."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_projects_are_a_table_with_status_owner_and_update(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    page.goto(f"{live_server.url}/en-construccio/projectes/")
    table = page.get_by_role("table")
    for column in ("Projecte", "Tipus", "Estat", "Responsable", "Darrera actualització"):
        expect(table.get_by_role("columnheader", name=column)).to_be_attached()
    expect(table.locator("tbody tr")).to_have_count(4)
    row = table.get_by_role("row").filter(has_text="Veus del club")
    expect(row.locator(".estat")).to_have_text("‖ Aturat")  # el símbol, no només el color
    expect(row).to_contain_text("Martina Roca Inventada")
    expect(row).to_contain_text("05/06/2026")
    expect(page.locator("main img, .vistazo-finestra")).to_have_count(0)
    expect(row.locator(".cel-nom .text-2")).to_have_css("font-weight", "400")  # la nota, no negreta
    review("projectes-taula")

    # al mòbil, la taula apilada: cada valor amb la seva etiqueta
    page.set_viewport_size({"width": 390, "height": 900})
    owner = row.get_by_role("cell", name="Martina Roca Inventada")
    assert "Responsable" in owner.evaluate("c => getComputedStyle(c, '::before').content")
