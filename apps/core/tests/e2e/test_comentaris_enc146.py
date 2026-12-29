"""ENC-146 (b) (decisió 134; RN-M02-68): els comentaris amb fitxers a la pestanya «Impacte
ambiental», abans del dia. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Activity, EnvironmentalSubtype, OutingType
from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_card_photos import JPEG
from apps.core.tests.test_office_files_enc146 import EXE, ooxml

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


@pytest.fixture
def outing(transactional_db):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(
        manager, title="Cens inventat a la Llosa",
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    day = timezone.localdate() + datetime.timedelta(days=20)
    Activity.objects.filter(pk=outing.pk).update(
        status=Activity.Status.OPEN, starts_on=day, ends_on=day
    )
    return outing


def open_tab(page, live_server, outing, login):
    page.context.clear_cookies()
    login_admin(page, live_server.url, login)
    url = reverse("administration:activity_environment", args=[outing.pk])
    page.goto(f"{live_server.url}{url}")


def test_comments_with_files_before_the_day(
    page, live_server, outing, review, page_checks, tmp_path
):
    for name, content in {
        "transsecte.pdf": b"%PDF-1.7\n%inventat\n", "fitxa-especies.docx": ooxml(),
        "entrada.jpg": JPEG, "programa.docx": EXE,
    }.items():  # fmt: skip
        (tmp_path / name).write_bytes(content)
    open_tab(page, live_server, outing, "cursos.prova")
    thread = page.locator(".fil")
    expect(thread.get_by_text("Encara no hi ha cap comentari.")).to_be_visible()
    review("abans-buida")

    text = "Plànol inventat del transsecte i fitxa per apuntar les espècies."
    thread.get_by_label("Escriu un comentari").fill(text)
    thread.get_by_label("Adjunta fitxers").set_input_files(
        [tmp_path / "transsecte.pdf", tmp_path / "programa.docx"]
    )
    thread.get_by_role("button", name="Publica").click()
    expect(thread.get_by_role("alert")).to_contain_text("«programa.docx»: ")
    expect(thread.get_by_label("Escriu un comentari")).to_have_value(text)
    review("fitxer-rebutjat")

    thread.get_by_label("Adjunta fitxers").set_input_files(
        [tmp_path / "transsecte.pdf", tmp_path / "fitxa-especies.docx"]
    )
    thread.get_by_role("button", name="Publica").click()
    expect(page.get_by_text("Comentari publicat.")).to_be_visible()
    thread.get_by_label("Escriu un comentari").fill("Foto inventada del punt d'entrada.")
    thread.get_by_label("Adjunta fitxers").set_input_files(tmp_path / "entrada.jpg")
    thread.get_by_role("button", name="Publica").click()
    expect(thread.get_by_role("listitem").filter(has_text="Foto inventada")).to_be_visible()
    review("amb-comentaris")

    link = thread.get_by_role("link", name="transsecte.pdf")
    page_checks.expect_download(link.get_attribute("href"))
    with page.expect_download() as download:
        link.click()
    assert download.value.suggested_filename.endswith("-1.pdf")

    thread.get_by_text("Retira el comentari").last.click()
    reason = page.get_by_role("textbox", name="Motiu")
    reason.fill("x" * 301)
    page.get_by_role("button", name="Retira'l").click()
    expect(thread.get_by_role("alert")).to_contain_text("de 300 caràcters com a màxim")
    expect(reason).to_have_value("x" * 301)  # obert a la pàgina, sense perdre el text
    review("motiu-massa-llarg")
    page.goto(page.url.split("comentaris/")[0])
    thread.get_by_text("Retira el comentari").last.click()
    reason.fill("La foto és d'una altra cala (inventat).")
    review("retira")
    page.get_by_role("button", name="Retira'l").click()
    expect(page.get_by_text("Comentari retirat.")).to_be_visible()
    expect(thread.get_by_text("Foto inventada")).to_have_count(0)

    make_admin("junta.prova", "board")
    open_tab(page, live_server, outing, "junta.prova")
    expect(thread.get_by_text(text)).to_be_visible()
    expect(page.locator("main form")).to_have_count(0)
    review("nomes-lectura")

    make_admin("tresoreria.prova", "treasurer")  # AC7 sense AC14: el fil, sense els resultats
    open_tab(page, live_server, outing, "tresoreria.prova")
    expect(thread.get_by_role("button", name="Publica")).to_be_visible()
    expect(page.get_by_role("heading", name="Resultats")).to_have_count(0)
    review("nomes-fil")
