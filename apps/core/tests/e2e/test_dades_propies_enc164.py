"""ENC-164 al navegador: la responsable de cursos i sortides crea un camp nou al catàleg; els
resultats d'una activitat de medi ambient en demanen un de cada tipus, i la fitxa demana els del
subtipus triat; i «Medi ambient» en fa les sumes. Pantalles a 1280, 390 i 320 px (clar i fosc).
Només dades inventades."""

import re
from decimal import Decimal

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import services
from apps.activities.models import Activity
from apps.activities.tests.helpers import a_project, cleaning
from apps.activities.tests.test_environment import env_outing
from apps.activities.tests.test_valors_propis_enc164 import CARD, a_field, one_of_each, record

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_the_manager_defines_a_field(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    menu_entry(page, "Catàleg de cursos").click()
    page.get_by_role("link", name="Dades pròpies").click()
    expect(menu_entry(page, "Catàleg de cursos")).to_have_attribute("aria-current", "page")
    expect(page.get_by_text("Encara no hi ha cap camp.")).to_be_visible()
    page.get_by_label("Nom").fill("Superfície netejada")
    page.get_by_label("Tipus de dada").select_option(label="Nombre")
    page.get_by_label("Unitat").fill("m²")
    page.get_by_label("On surt").select_option("results")
    page.get_by_label("Neteja").check()
    page.evaluate("scrollTo(0, 0)")  # la capçalera de la taula és fixa i taparia la fila
    review("dades-propies-camp-nou")
    page.get_by_role("button", name="Crea el camp").click()
    row = page.get_by_role("row", name=re.compile("Superfície netejada"))
    expect(row).to_contain_text("Nombre (m²)")
    review("dades-propies-llista")
    row.get_by_role("link", name=re.compile("^Canvia")).click()
    expect(page.get_by_role("heading", name="Canvia «Superfície netejada»")).to_be_visible()
    review("dades-propies-canvia")


def test_the_results_ask_for_a_field_of_each_kind(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = env_outing(manager, title="Neteja inventada del port")
    one_of_each(manager)
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_environment", args=[outing.pk]))
    page.get_by_label("Superfície (m²)").fill("1234,5")
    page.get_by_label("Cost de la barca").fill("45,5")
    page.get_by_label("Zona").fill("Cala inventada")
    page.get_by_label("Hi havia xarxes").select_option(label="Sí")
    page.get_by_label("Dia del cens").fill("2027-06-14")
    page.get_by_label("Aigua").select_option(label="Bona")
    page.get_by_label("Tarda").check()
    review("resultats-formulari")
    page.get_by_role("button", name="Desa els resultats").click()
    expect(page.get_by_text("Resultats desats.")).to_be_visible()
    data = page.locator("dl", has_text="Superfície")
    for text in ("1.234,5 m²", "45,50 €", "Cala inventada", "14/06/2027", "Bona", "Tarda"):
        expect(data).to_contain_text(text)
    review("resultats-desats")


def test_who_saves_over_a_change_sees_it_and_loses_nothing(
    page, live_server, transactional_db, review
):
    """ENC-180 (P-1346 B): algú altre desa mentre el formulari és obert."""
    manager = make_admin("cursos.prova", "courses_manager")
    outing = env_outing(manager, title="Neteja inventada del port", status="open")
    surface = a_field(manager)
    zone = a_field(manager, name="Zona de trobada", unit="", kind="text", **CARD)
    login_admin(page, live_server.url, manager.login)

    page.goto(live_server.url + reverse("administration:activity_edit", args=[outing.pk]))
    page.get_by_label("Zona de trobada").fill("Moll inventat")
    services.update_activity(outing, by=manager, custom={zone.pk: "Platja inventada"})
    page.get_by_role("button", name="Desa l'activitat").click()
    expect(page.get_by_text("Algú ha canviat les dades pròpies")).to_be_visible()
    expect(page.get_by_text("Ara hi ha «Platja inventada».")).to_be_visible()
    expect(page.get_by_label("Zona de trobada")).to_have_value("Moll inventat")
    review("fitxa-canviada-mentrestant")
    page.get_by_role("button", name="Desa l'activitat").click()
    expect(page.locator("dl", has_text="Moll inventat")).to_be_visible()

    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.DONE)
    outing.refresh_from_db()
    page.goto(live_server.url + reverse("administration:activity_environment", args=[outing.pk]))
    page.get_by_label("Residus recollits (kg)").fill("2,5")
    record(outing, manager, {surface: Decimal("7")}, waste_grams=5000, species="Sípia")
    page.get_by_role("button", name="Desa els resultats").click()
    expect(page.get_by_text("Algú ha canviat els resultats")).to_be_visible()
    expect(page.locator("dl", has_text="Residus recollits")).to_contain_text("5 kg")
    expect(page.get_by_label("Residus recollits (kg)")).to_have_value("2,5")
    review("resultats-canviats-mentrestant")
    page.get_by_role("button", name="Desa els resultats").click()
    expect(page.get_by_text("Resultats desats.")).to_be_visible()


def test_the_subtype_brings_its_fields_without_losing_anything(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    a_field(manager, name="Bosses previstes", unit="", **CARD, subtypes=[cleaning()])
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_outing_add"))
    page.get_by_label("Tipus d'activitat").select_option(label="Sortida de medi ambient")
    page.get_by_label("Títol").fill("Neteja inventada")
    expect(page.get_by_label("Bosses previstes")).to_have_count(0)
    page.get_by_label("Subtipus").select_option(label="Neteja")
    page.get_by_label("Bosses previstes").fill("12")
    expect(page.get_by_label("Títol")).to_have_value("Neteja inventada")
    review("fitxa-formulari")


def test_each_unit_has_its_own_sum(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    metres = a_field(manager)
    hectares = a_field(manager, name="Praderia vista", unit="ha")
    cost = a_field(manager, name="Cost de la barca", kind="euros", unit="")
    for title, values in (
        ("Neteja inventada del port", {metres: Decimal("1000.5"), cost: 123450}),
        ("Neteja inventada de la platja", {metres: Decimal("20"), hectares: Decimal("2.5")}),
    ):
        outing = env_outing(manager, a_project(), title=title)
        record(outing, manager, values, waste_grams=12500)
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:environment_overview"))
    for text in ("1.020,5 m²", "2,5 ha", "1.234,50 €"):
        expect(page.locator("main dl")).to_contain_text(text)
    review("sumes")
    page.get_by_label("Mostra").select_option(label="Els totals per projecte")
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("tfoot")).to_contain_text("1.020,5 m²")
    review("sumes-per-projecte")
