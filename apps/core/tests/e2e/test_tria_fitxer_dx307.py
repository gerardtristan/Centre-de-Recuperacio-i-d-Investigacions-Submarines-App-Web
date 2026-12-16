"""T-DX-307 (auditoria T-DX-220, CF3d; T-DX-245): la importació de titulacions de Cluber i pujar un
document de recerca diuen «Tria un fitxer» en català, i «Desfés la importació», que esborra
titulacions i no es pot desfer, és un botó de perill (T-DX-237). El servidor ho torna a comprovar
tot. Només dades inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import CertificationLevel
from apps.activities.tests.test_certification_import import person, speciality
from apps.members.imports import cluber_sample as sample

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_title_import_says_choose_a_file_and_undo_is_a_danger_button(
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
    zone = page.locator("[data-zona-magnetica]")
    expect(zone.locator(".zm-tria-fitxer .boto")).to_have_text("Tria un fitxer")
    page.get_by_label("Fitxer de Cluber").set_input_files(export)
    page.get_by_role("button", name="Previsualitza").click()
    page.get_by_label("Fitxer de Cluber").set_input_files(export)
    page.get_by_role("button", name="Importa les titulacions").click()
    expect(page.get_by_role("heading", name="Titulacions importades")).to_be_visible()
    undo = page.get_by_role("button", name="Desfés la importació")
    expect(undo).to_have_class(re.compile(r"\bboto-perill\b"))
    review("importacio-titulacions-dx307")


def test_the_research_upload_says_choose_a_file(page, live_server, transactional_db, review):
    login_admin(page, live_server.url, make_admin("cursos.prova", "courses_manager").login)
    page.goto(f"{live_server.url}{reverse('administration:research_document_upload')}")
    zone = page.locator("[data-zona-magnetica]")
    expect(zone.locator(".zm-tria-fitxer .boto")).to_have_text("Tria un fitxer")
    expect(page.get_by_label("Document (PDF)")).to_have_count(1)
    review("document-de-recerca-dx307")
