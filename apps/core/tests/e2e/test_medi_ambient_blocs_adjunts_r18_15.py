"""Sortida de medi ambient al navegador (R18-15; P-1111, RN-M02-68): la responsable omple els tres
blocs (residus, espècies observades, observacions) i adjunta un PDF privat; la junta consulta la
taula agregada, la filtra per projecte i any i en veu els totals. Pantalles a 1280, 390 i 320 px
(clar i fosc), sense desplaçar-se de costat. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import environment
from apps.activities.models import Activity, EnvironmentalSubtype, OutingType
from apps.activities.tests.helpers import a_project, an_outing

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def _outing(manager, title, project, year, month):
    outing = an_outing(
        manager, title=title, project=project,
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(
        status=Activity.Status.DONE, starts_on=datetime.date(year, month, 10)
    )
    return outing


def _no_sideways_scroll(page, width):
    page.set_viewport_size({"width": width, "height": 900})
    assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0


def test_the_manager_fills_the_three_blocks_and_attaches_a_pdf(
    page, live_server, transactional_db, review, tmp_path
):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = _outing(manager, "Neteja inventada del port", a_project(), 2027, 6)
    pdf = tmp_path / "permis.pdf"
    pdf.write_bytes(b"%PDF-1.7\n%permis inventat\n")

    login_admin(page, live_server.url, manager.login)
    page.goto(
        f"{live_server.url}{reverse('administration:activity_environment', args=[outing.pk])}"
    )
    for title in ("Residus", "Espècies observades", "Observacions"):
        expect(page.get_by_role("heading", name=title, level=3, exact=True)).to_be_visible()
    expect(page.get_by_text("Els quilos de residus recollits a la sortida")).to_be_visible()
    expect(page.get_by_text("Cap dada de salut.", exact=True)).to_be_visible()
    page.get_by_label("Residus recollits (kg)").fill("12,5")
    page.get_by_label("Espècies observades").fill("Nacra\nPop roquer")
    page.get_by_label("Observacions").fill("Nota inventada de la sortida.")
    review("resultats-tres-blocs")
    page.get_by_role("button", name="Desa els resultats").click()
    expect(page.get_by_text("Resultats desats.")).to_be_visible()

    expect(page.get_by_role("heading", name="Adjunts privats")).to_be_visible()
    expect(page.get_by_text("Encara no hi ha cap adjunt.")).to_be_visible()
    page.get_by_label("Títol").fill("Permís inventat de la neteja")
    page.get_by_label("Document (PDF)").set_input_files(str(pdf))
    page.get_by_role("button", name="Desa l'adjunt").click()
    expect(page.get_by_text("Adjunt desat.")).to_be_visible()
    expect(page.get_by_role("link", name="Permís inventat de la neteja")).to_be_visible()
    review("resultats-adjunts")


def test_the_board_filters_the_aggregate_table(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    posidonia, platges = a_project(), a_project()
    a = _outing(manager, "Neteja inventada A", posidonia, 2026, 3)
    b = _outing(manager, "Neteja inventada B", platges, 2026, 9)
    c = _outing(manager, "Neteja inventada C", platges, 2027, 2)
    environment.record_results(a, by=manager, waste_grams=10000, species="Nacra\nPop roquer")
    environment.record_results(b, by=manager, waste_grams=2500, species="Nacra")
    environment.record_results(c, by=manager, waste_grams=30000, species="Gamba")
    board = make_admin("junta.prova", "board")

    login_admin(page, live_server.url, board.login)
    page.goto(f"{live_server.url}{reverse('administration:environment_overview')}")
    expect(page.get_by_role("link", name="Neteja inventada A")).to_be_visible()
    expect(page.locator("tfoot")).to_contain_text("42,5 kg")
    review("taula-agregada")

    page.get_by_label("Projecte").select_option(label=platges.name)
    page.get_by_label("Any").select_option("2026")
    page.get_by_role("button", name="Filtra").click()
    expect(page.get_by_role("link", name="Neteja inventada B")).to_be_visible()
    expect(page.get_by_role("link", name="Neteja inventada A")).to_have_count(0)
    expect(page.get_by_role("link", name="Neteja inventada C")).to_have_count(0)
    expect(page.locator("tfoot")).to_contain_text("2,5 kg")
    expect(page.locator("main form[method='post']")).to_have_count(0)
    _no_sideways_scroll(page, 390)
    review("taula-filtrada")

    page.get_by_role("link", name="Treu els filtres").click()
    expect(page.get_by_role("link", name="Neteja inventada C")).to_be_visible()
