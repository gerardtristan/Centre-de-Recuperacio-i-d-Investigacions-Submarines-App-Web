"""T-DX-301 (auditoria T-DX-220, P2, fila «pendents-antiguitat»): una fila per càrrec, del més antic
al més nou, amb l'import a la dreta, i els trams a la barra de filtres comuna; sense el metatext
del pla ni les cel·les «—». Dades inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_one_row_per_charge_oldest_first_with_bands_as_filters(
    page, live_server, builder, member, settings, review
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/en-construccio/pendents-antiguitat/")
    table = page.get_by_role("table")
    for column in ("Soci", "Concepte", "Import", "Dies", "Estat"):
        expect(table.get_by_role("columnheader", name=column)).to_be_attached()
    rows = table.locator("tbody tr")
    expect(rows).to_have_count(5)
    expect(rows.first).to_contain_text("74")
    expect(rows.last).to_contain_text("12")
    expect(page.locator("form.barra-filtres").get_by_label("Antiguitat")).to_be_attached()
    expect(page.locator("main")).not_to_contain_text("Pantalla proposada")
    expect(table).not_to_contain_text("—")
    amount = rows.first.locator(".cel-import").first
    expect(amount).to_have_css("text-align", "right")
    review("pendents-antiguitat")
