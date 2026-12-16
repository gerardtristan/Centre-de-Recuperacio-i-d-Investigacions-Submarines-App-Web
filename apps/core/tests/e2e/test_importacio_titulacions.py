"""Importació de titulacions des de Cluber al navegador (T-M02-31; RN-M02-32; AC29): la secretaria
previsualitza la mostra inventada, veu què casa i què queda a revisar, i importa. Pantalles a 1280,
390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import CertificationLevel, DiverCertification
from apps.activities.tests.test_certification_import import person, speciality
from apps.members.imports import cluber_sample as sample

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_secretary_previews_and_imports_titles(
    page, live_server, transactional_db, settings, review, tmp_path
):
    settings.CLUBER_CERTIFICATIONS_IMPORT_ALLOWED = True
    for i, name in enumerate(sample.SAMPLE_LEVELS):
        CertificationLevel.objects.create(name=name, rank=900 + i)
    for name in sample.SAMPLE_SPECIALITIES:
        speciality(name)
    for n in (1, 2, 3):
        person(n)
    export = tmp_path / "cluber-inventat.csv"
    export.write_bytes(sample.sample_file(10))

    login_admin(page, live_server.url, make_admin("secretaria.prova", "secretary").login)
    page.goto(f"{live_server.url}{reverse('administration:certification_import')}")
    expect(page.get_by_role("heading", name="Importació de titulacions de Cluber")).to_be_visible()
    review("importacio-titulacions")
    page.get_by_label("Fitxer de Cluber").set_input_files(export)
    page.get_by_role("button", name="Previsualitza").click()
    expect(page.get_by_text("Previsualització feta")).to_be_visible()
    table = page.get_by_role("table", name="Titulacions del fitxer")
    expect(table).to_contain_text("Especialitat Inexistent Inventada")
    expect(table).to_contain_text("Cap nivell ni especialitat del catàleg amb aquest nom.")
    review("importacio-titulacions-previsualitzacio")

    page.get_by_label("Fitxer de Cluber").set_input_files(export)
    page.get_by_role("button", name="Importa les titulacions").click()
    expect(page.get_by_role("heading", name="Titulacions importades")).to_be_visible()
    review("importacio-titulacions-feta")
    assert DiverCertification.objects.filter(source="imported", verified_at=None).count() == 6

    # P-445 i P-923: la importació feta surt a la llista i es desfà amb motiu.
    page.get_by_label("Motiu").fill("Fitxer inventat equivocat")
    page.get_by_role("button", name="Desfés la importació").click()
    expect(page.get_by_text("s'han esborrat 6 titulacions")).to_be_visible()
    expect(page.get_by_text("Desfeta", exact=True)).to_be_visible()
    review("importacio-titulacions-desfeta")
    assert not DiverCertification.objects.exists()
