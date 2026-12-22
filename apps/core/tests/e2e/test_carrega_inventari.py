"""Càrrega inicial de l'inventari al navegador (ENC-034, T-M03-17; CA-M03-17; MT13): el
responsable de material puja el full, veu què entrarà, ho confirma i ho desfà. Pantalles a 1280 i
390 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.equipment.models import EquipmentItem, EquipmentType

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
SHEET = """Codi;Tipus;Talla o litres;Data de compra;Propera revisió
MAT-0007;Ampolla;12;03/02/2021;01/09/2027
ARM-03;Jaquet;M;;
VELL-1;Jaquet;L;;
;Jaquet;S;;
ARM-09;Trineu inventat;;;
ARM-10;Ampolla;15;;
"""


def test_the_keeper_loads_the_inventory_from_a_file(
    page, live_server, transactional_db, review, tmp_path
):
    jacket = EquipmentType.objects.get(name="Jaquet")
    EquipmentItem.objects.create(code="VELL-1", type=jacket, size="XL")
    sheet = tmp_path / "inventari-inventat.csv"
    sheet.write_bytes(SHEET.encode("cp1252"))

    login_admin(page, live_server.url, make_admin("material.prova", "equipment_manager").login)
    page.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    review("inventari-amb-carrega")
    page.get_by_role("link", name="Carrega l'inventari des d'un fitxer").click()
    expect(page.get_by_role("heading", name="Càrrega de l'inventari")).to_be_visible()
    review("carrega-inventari")
    page.get_by_label("Fitxer de l'inventari").set_input_files(sheet)
    page.get_by_role("button", name="Previsualitza").click()
    table = page.get_by_role("table", name="Files del fitxer")
    expect(table).to_contain_text("«Trineu inventat»")
    expect(table).to_contain_text("Ja hi és: no es toca")
    review("carrega-inventari-previsualitzacio")
    assert EquipmentItem.objects.count() == 1

    page.get_by_role("checkbox", name="Exclou les files amb error").check()
    page.get_by_role("button", name="Confirma la càrrega").click()
    expect(page.get_by_text("S'han afegit 3 peces a l'inventari.")).to_be_visible()
    review("carrega-inventari-feta")
    codes = EquipmentItem.objects.order_by("code").values_list("code", flat=True)
    assert list(codes) == ["ARM-03", "MAT-0007", "MAT-0008", "VELL-1"]

    # ENC-034 (b): la càrrega surt a la llista i es desfà amb motiu.
    page.get_by_label("Motiu per desfer-la").fill("Full inventat equivocat")
    page.get_by_role("button", name="Desfés").click()
    expect(page.get_by_text("s'han esborrat 3 peces de l'inventari")).to_be_visible()
    expect(page.get_by_role("table", name="Càrregues fetes")).to_contain_text("Desfeta")
    review("carrega-inventari-desfeta")
    assert EquipmentItem.objects.get().code == "VELL-1"
