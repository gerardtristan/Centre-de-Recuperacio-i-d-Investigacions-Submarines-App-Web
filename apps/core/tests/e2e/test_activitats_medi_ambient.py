"""Resultats ambientals al navegador (T-M02-20b): la responsable registra els quilos i les espècies
d'una sortida de neteja feta i obre la fitxa del projecte des del catàleg. Pantalles a 1280, 390 i
320 px (clar i fosc). Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import catalogue
from apps.activities.models import Activity, EnvironmentalSubtype, OutingType
from apps.activities.tests.helpers import an_outing, general

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_manager_records_results_and_sees_the_project(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    project = catalogue.create_project(
        by=manager, name="Projecte inventat de neteja", objective="Objectiu inventat.",
        department=general(),
    )  # fmt: skip
    outing = an_outing(
        manager, title="Neteja inventada del port", project=project,
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.DONE)

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    # T-DX-213: el menú també té «Resultats ambientals» (tota la junta); aquí, el de la fitxa.
    page.get_by_role("main").get_by_role("link", name="Resultats ambientals").click()
    page.get_by_label("Residus recollits (kg)").fill("12,5")
    page.get_by_label("Espècies observades").fill("Nacra\nPop roquer")
    page.get_by_role("button", name="Desa els resultats").click()
    expect(page.get_by_text("Resultats desats.")).to_be_visible()
    review("resultats-ambientals")
    page.get_by_role("link", name="Projecte «Projecte inventat de neteja»").click()
    expect(page.get_by_text("12,5 kg")).to_be_visible()
    review("fitxa-projecte")


def test_the_board_reads_the_environmental_results(page, live_server, transactional_db, review):
    """T-M02-64 (P-545, decisió 115): la junta (AC14 «Cons.») consulta els resultats de totes les
    sortides, sense cap acció d'edició."""
    from apps.activities import environment

    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(
        manager, title="Neteja inventada del port",
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.DONE)
    environment.record_results(outing, by=manager, waste_grams=12500, species="Nacra\nPop roquer")
    board = make_admin("junta.prova", "board")

    login_admin(page, live_server.url, board.login)
    page.goto(f"{live_server.url}{reverse('administration:environment_overview')}")
    expect(page.get_by_role("heading", name="Resultats ambientals", level=1)).to_be_visible()
    expect(page.get_by_role("link", name="Neteja inventada del port")).to_be_visible()
    # R18-15: l'únic formulari és el de filtres, per GET; cap formulari d'edició.
    expect(page.locator("main form[method='post']")).to_have_count(0)
    review("resultats-ambientals-junta")


def test_a_research_document_is_uploaded_and_the_board_sees_it(
    page, live_server, transactional_db, review, tmp_path
):
    """P-545 (RN-M02-60): la responsable puja un PDF de recerca i la junta el veu a la consulta,
    sense cap persona."""
    manager = make_admin("cursos.prova", "courses_manager")
    pdf = tmp_path / "estudi.pdf"
    pdf.write_bytes(b"%PDF-1.7\n%estudi inventat\n")

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:research_document_upload')}")
    page.get_by_label("Títol").fill("Estudi inventat de la posidònia")
    page.get_by_label("Departament").select_option(label="General")
    page.get_by_label("Document (PDF)").set_input_files(pdf)
    review("document-de-recerca")
    page.get_by_role("button", name="Desa el document").click()
    expect(page.get_by_text("Document desat.")).to_be_visible()
    page.get_by_role("link", name="Torna a «Resultats ambientals»").click()
    expect(page.get_by_role("link", name="Estudi inventat de la posidònia")).to_be_visible()
    review("resultats-ambientals-amb-document")


def test_an_attachment_is_uploaded_before_the_outing_and_withdrawn_with_a_reason(
    page, live_server, transactional_db, review, tmp_path
):
    """ENC-078 (P-1133 C; RN-M02-68): un permís es puja amb la sortida encara oberta; retirar-lo
    demana un motiu i el treu de la llista."""
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(
        manager, title="Neteja inventada del port",
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.OPEN)
    pdf = tmp_path / "permis.pdf"
    pdf.write_bytes(b"%PDF-1.7\n%permis inventat\n")

    login_admin(page, live_server.url, manager.login)
    page.goto(
        f"{live_server.url}{reverse('administration:activity_environment', args=[outing.pk])}"
    )
    page.get_by_label("Títol").fill("Permís inventat de l'ajuntament")
    page.get_by_label("Document (PDF)").set_input_files(pdf)
    page.get_by_role("button", name="Desa l'adjunt").click()
    expect(page.get_by_text("Adjunt desat.")).to_be_visible()

    page.get_by_text("Retira el document").click()
    page.get_by_label("Motiu de la retirada").fill("És el permís de l'any passat (inventat).")
    review("adjunt-retira")
    page.get_by_role("button", name="Retira l'adjunt").click()
    expect(page.get_by_text("Adjunt retirat.")).to_be_visible()
    expect(page.get_by_text("Encara no hi ha cap adjunt.")).to_be_visible()
    review("adjunt-retirat")


def test_the_tab_of_an_activity_before_and_after_the_day(
    page, live_server, transactional_db, review
):
    """ENC-146 (a): la pestanya «Impacte ambiental». Abans del dia diu quan s'hi podran posar els
    resultats i ja s'hi pot adjuntar; després, els ensenya; la junta només els llegeix."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    from apps.activities import environment, research_documents

    manager = make_admin("cursos.prova", "courses_manager")
    day = timezone.localdate() + datetime.timedelta(days=20)
    outing = an_outing(
        manager, title="Cens inventat a la Llosa",
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    row = Activity.objects.filter(pk=outing.pk)
    row.update(status=Activity.Status.OPEN, starts_on=day, ends_on=day)
    outing.refresh_from_db()
    pdf = SimpleUploadedFile("transsecte.pdf", b"%PDF-1.7\n%inventat\n")
    research_documents.upload(pdf, title="Plànol inventat", activity=outing, by=manager)

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    tabs = page.get_by_role("navigation", name="Apartats de l’activitat")
    expect(tabs.locator("[aria-current=page]")).to_have_text("Resum")
    review("fitxa-amb-pestanyes")
    tabs.get_by_role("link", name="Impacte ambiental").click()
    expect(tabs.locator("[aria-current=page]")).to_have_text("Impacte ambiental")
    expect(page.get_by_text(f"a partir del {day:%d/%m/%Y}")).to_be_visible()
    expect(page.get_by_role("link", name="Plànol inventat")).to_be_visible()
    expect(page.get_by_role("button", name="Desa els resultats")).to_have_count(0)
    review("impacte-abans")

    done = timezone.localdate() - datetime.timedelta(days=2)
    row.update(status=Activity.Status.DONE, starts_on=done, ends_on=done)
    outing.refresh_from_db()
    environment.record_results(outing, by=manager, waste_grams=12500, species="Nacra\nPop roquer")
    page.reload()
    expect(page.locator("main dl")).to_contain_text("12,5 kg")
    review("impacte-amb-resultats")

    board = make_admin("junta.prova", "board")
    page.context.clear_cookies()
    login_admin(page, live_server.url, board.login)
    page.goto(
        f"{live_server.url}{reverse('administration:activity_environment', args=[outing.pk])}"
    )
    expect(page.locator("main dl")).to_contain_text("12,5 kg")
    expect(page.get_by_role("link", name="Plànol inventat")).to_be_visible()
    expect(page.locator("main form")).to_have_count(0)
    expect(tabs).to_have_count(0)
    review("impacte-nomes-lectura")
