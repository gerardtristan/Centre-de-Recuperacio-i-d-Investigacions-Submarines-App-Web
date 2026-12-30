"""ENC-147 al navegador: les tres pestanyes de «Medi ambient», amb dades, buides i filtrades. La
junta filtra els resultats, en veu els totals per projecte i baixa el fitxer; la responsable puja un
document des de la fitxa del projecte. Només dades inventades."""

import csv
import datetime

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import catalogue, environment, research_documents
from apps.activities.models import Activity, EnvironmentalSubtype, OutingType
from apps.activities.tests.helpers import an_outing, general

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
PDF = b"%PDF-1.7\n%inventat\n"


def _data(manager):
    """Tres activitats fetes, dos projectes i dos documents de recerca."""
    port, posidonia = (
        catalogue.create_project(
            by=manager, name=name, objective="Objectiu inventat.", department=general()
        )
        for name in ("Port net inventat", "Seguiment inventat de la posidònia")
    )
    for title, project, subtype, day, grams, species in (
        ("Neteja inventada del port", port, "Neteja", (2026, 3, 10), 10000, "Nacra\nPop roquer"),
        ("Neteja inventada de la platja", port, "Neteja", (2026, 9, 10), 2500, "Nacra"),
        ("Cens inventat a la Llosa", posidonia, "Cens", (2027, 2, 10), None, ""),
    ):
        outing = an_outing(
            manager, title=title, project=project,
            outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
            subtype=EnvironmentalSubtype.objects.get_or_create(name=subtype)[0],
        )  # fmt: skip
        day = datetime.date(*day)
        Activity.objects.filter(pk=outing.pk).update(
            status=Activity.Status.DONE, starts_on=day, ends_on=day
        )
        outing.refresh_from_db()
        if grams is not None:
            environment.record_results(outing, by=manager, waste_grams=grams, species=species)
        research_documents.upload(
            SimpleUploadedFile("permis.pdf", PDF), title=f"Permís: {title}", activity=outing,
            by=manager,
        )  # fmt: skip
    for title in ("Estudi inventat de la posidònia", "Informe inventat de residus"):
        research_documents.upload(
            SimpleUploadedFile("estudi.pdf", PDF), title=title, department=general(), by=manager
        )


def _open(page, live_server, vista=None):
    kwargs = {"vista": vista} if vista else None
    page.goto(live_server.url + reverse("administration:environment_overview", kwargs=kwargs))


def test_the_board_looks_at_the_three_tabs(
    page, live_server, transactional_db, review, page_checks
):
    manager = make_admin("cursos.prova", "courses_manager")
    board = make_admin("junta.prova", "board")
    login_admin(page, live_server.url, board.login)
    for vista in (None, "projectes", "documents"):
        _open(page, live_server, vista)
        expect(page.get_by_text("Encara no hi ha cap")).to_be_visible()
        review(f"buida-{vista or 'resultats'}")
    _data(manager)

    _open(page, live_server)
    expect(page.locator("main dl")).to_contain_text("12,5 kg")
    review("resultats")
    page.get_by_label("Subtipus").select_option(label="Neteja")
    page.get_by_label("Activitat, lloc o espècie").fill("pop")
    page.get_by_role("button", name="Filtra").click()
    expect(page.get_by_role("link", name="Neteja inventada de la platja")).to_have_count(0)
    expect(page.locator("main dl")).to_contain_text("10 kg")
    review("resultats-filtrats")
    page_checks.expect_download(reverse("administration:environment_overview"))
    with page.expect_download() as download:
        page.get_by_role("button", name="Descarrega el CSV").click()
    with open(download.value.path(), encoding="utf-8-sig", newline="") as handle:
        assert [row[0] for row in csv.reader(handle, delimiter=";")] == [
            "Activitat", "Neteja inventada del port",
        ]  # fmt: skip

    page.get_by_role("link", name="Treu els filtres").click()
    page.get_by_label("Mostra").select_option(label="Els totals per projecte")
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("tfoot")).to_contain_text("12,5 kg")
    review("resultats-per-projecte")

    tabs = page.get_by_role("navigation", name="Apartats de medi ambient")
    tabs.get_by_role("link", name="Projectes").click()
    expect(page.get_by_role("link", name="Port net inventat")).to_be_visible()
    review("projectes")
    page.get_by_label("Projecte", exact=True).fill("posidonia")
    page.get_by_role("button", name="Filtra").click()
    expect(page.get_by_role("link", name="Port net inventat")).to_have_count(0)
    review("projectes-filtrats")

    tabs.get_by_role("link", name="Documents").click()
    expect(page.get_by_role("link", name="Informe inventat de residus")).to_be_visible()
    expect(page.get_by_role("link", name="Permís: Neteja inventada del port")).to_have_count(0)
    expect(page.get_by_role("button", name="Desa el document")).to_have_count(0)
    review("documents")
    page.get_by_label("Títol, departament o projecte").fill("posidonia")
    page.get_by_role("button", name="Filtra").click()
    expect(page.get_by_role("link", name="Informe inventat de residus")).to_have_count(0)
    review("documents-filtrats")


def test_the_manager_uploads_from_the_project(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    _data(manager)
    login_admin(page, live_server.url, manager.login)
    _open(page, live_server, "projectes")
    page.get_by_role("link", name="Port net inventat").click()
    expect(page.get_by_role("link", name="Permís: Neteja inventada del port")).to_be_visible()
    review("fitxa-projecte-amb-documents")
    page.get_by_label("Títol").fill("Memòria inventada del projecte")
    file = {"name": "memoria.pdf", "mimeType": "application/pdf", "buffer": PDF}
    page.get_by_label("Document (PDF)").set_input_files(file)
    page.get_by_role("button", name="Desa el document").click()
    expect(page.get_by_text("Document desat.")).to_be_visible()
    row = page.get_by_role("row", name="Memòria inventada del projecte")
    expect(row).to_be_visible()
    review("documents-amb-formulari")
    row.get_by_role("link", name="Port net inventat").click()  # ENC-180: ja sortia triat
    expect(
        page.get_by_role("link", name="Memòria inventada del projecte", exact=True)
    ).to_be_visible()
    review("fitxa-projecte-amb-document-propi")


def test_the_manager_changes_the_project_of_a_document(page, live_server, transactional_db, review):
    """ENC-181 (P-1373): posar i treure el projecte d'un document que ja hi és."""
    manager = make_admin("cursos.prova", "courses_manager")
    _data(manager)
    login_admin(page, live_server.url, manager.login)
    _open(page, live_server, "documents")
    row = page.get_by_role("row", name="Informe inventat de residus")
    review("documents-amb-canvia-projecte")
    row.get_by_role("link", name="Canvia el projecte").click()
    expect(page.get_by_role("heading", name="Projecte del document")).to_be_visible()
    page.get_by_label("Projecte").select_option(label="Port net inventat")
    review("canvia-projecte")
    page.get_by_role("button", name="Desa el projecte").click()
    expect(page.get_by_text("Projecte desat.")).to_be_visible()
    review("documents-projecte-canviat")
    row.get_by_role("link", name="Port net inventat").click()
    own = page.get_by_role("row", name="Informe inventat de residus")
    expect(own).to_be_visible()
    review("fitxa-projecte-canvia-projecte")
    own.get_by_role("link", name="Canvia el projecte").click()
    page.get_by_label("Projecte").select_option(label="Cap")
    page.get_by_role("button", name="Desa el projecte").click()
    expect(row.get_by_role("link", name="Port net inventat")).to_have_count(0)
