"""Importació final de Cluber al navegador (ENC-001, T-M05a-20; CA-M01-23, CA-M01-108 i
CA-M05a-16): l'administrador fa la prova amb la mostra inventada, resol els registres que no
s'importen sols, confirma, veu el resum i la desfà amb motiu. Pantalles a 1280, 390 i 320 px.
Només dades inventades; la variable s'encén només dins la prova."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import ImportBatch
from apps.members.imports import cluber_sample as sample
from apps.members.models import Member

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_administrator_confirms_and_undoes_the_final_import(
    page, live_server, transactional_db, settings, review, tmp_path
):
    settings.CLUBER_FINAL_IMPORT_ALLOWED = True
    export = tmp_path / "cluber-inventat.csv"
    export.write_bytes(sample.sample_file(10))

    login_admin(page, live_server.url, make_admin("administracio.prova", "administrator").login)
    page.goto(f"{live_server.url}{reverse('administration:cluber_preview')}")
    page.get_by_label("Fitxer CSV de Cluber").set_input_files(export)
    page.get_by_role("button", name="Valida el fitxer (prova)").click()
    expect(page.get_by_role("heading", name="Confirma la importació")).to_be_visible()

    table = page.get_by_role("table", name="Registres que no s'importen sols")
    for row in table.locator("tbody tr").all():
        date = row.locator('input[type="date"]')
        if date.count():
            date.fill("2026-10-01")  # la secretaria posa la data que falta
        else:
            row.locator('input[name="exclou"]').check()
    review("cluber-confirma")

    page.get_by_label("El mateix fitxer de Cluber").set_input_files(export)
    page.get_by_role("button", name="Confirma la importació").click()
    expect(page.get_by_role("heading", name="Importació confirmada")).to_be_visible()
    expect(page.get_by_role("table", name="Registres no importats")).to_be_visible()
    review("cluber-importacio-feta")
    batch = ImportBatch.objects.get()
    assert Member.objects.filter(import_batch=batch).count() == batch.new_count > 0

    page.get_by_label("Motiu").fill("Fitxer inventat equivocat")
    page.get_by_role("button", name="Desfés la importació").click()
    expect(page.get_by_text("Importació desfeta")).to_be_visible()
    expect(page.get_by_text("Desfeta", exact=True)).to_be_visible()
    review("cluber-importacio-desfeta")
    batch.refresh_from_db()
    assert batch.status == ImportBatch.Status.UNDONE
