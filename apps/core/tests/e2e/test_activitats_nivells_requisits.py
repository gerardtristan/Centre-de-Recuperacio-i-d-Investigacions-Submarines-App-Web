"""Nivells i requisits de la fitxa del catàleg al navegador (R18-07; P-1103; RN-M02-64): el
responsable de cursos i sortides afegeix nivells a la llista, crea una fitxa que en tria un i hi
posa els requisits (edat mínima, titulació prèvia i llicència) i el curs nou en copia els requisits.
Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import Activity, CertificationLevel, TrainingCatalogueEntry

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_levels_list_entry_requirements_and_copy_to_the_course(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:catalogue"))
    for name, rank in (("Bussejador inventat 1", "10"), ("Bussejador inventat 2", "20")):
        page.locator("#id_nivell-name").fill(name)
        page.locator("#id_nivell-rank").fill(rank)
        page.get_by_role("button", name="Crea el nivell").click()
        expect(page.get_by_role("rowheader", name=name)).to_be_visible()
    page.locator("#id_nivell-name").fill("Bussejador inventat 1")
    page.locator("#id_nivell-rank").fill("30")
    page.get_by_role("button", name="Crea el nivell").click()
    expect(page.get_by_text("Ja n'hi ha un amb aquest nom.")).to_be_visible()  # error visible
    page.locator("#nivells").scroll_into_view_if_needed()
    review("cataleg-nivells")

    page.get_by_role("link", name="Fitxa nova").click()
    page.get_by_label("Catàleg").select_option(label="Curs")
    page.get_by_label("Nom", exact=True).fill("Curs inventat amb requisits")
    page.get_by_label("Preu de soci").fill("45")
    page.get_by_label("Preu de no soci").fill("60")
    page.get_by_label("Places per defecte").fill("6")
    page.get_by_label("Departament").select_option(index=1)
    page.get_by_label("Nivell", exact=True).select_option(label="Bussejador inventat 2")
    page.get_by_label("Edat mínima").fill("16")
    page.get_by_label("Titulació prèvia (nivell mínim)").select_option(
        label="Bussejador inventat 1"
    )
    page.get_by_label("Cal llicència vigent").check()
    page.get_by_label("Altres requisits (nota)").fill("Certificat d'aptitud (nota inventada).")
    review("fitxa-nova-requisits")
    page.get_by_role("button", name="Crea la fitxa").click()
    expect(page.get_by_text("Fitxa creada.")).to_be_visible()
    expect(page.get_by_label("Edat mínima")).to_have_value("16")
    expect(page.get_by_label("Cal llicència vigent")).to_be_checked()
    review("fitxa-amb-requisits")

    entry = TrainingCatalogueEntry.objects.get()
    assert entry.level == CertificationLevel.objects.get(rank=20)
    assert (entry.min_age, entry.min_level.rank, entry.licence_required) == (16, 10, True)

    # El curs nou, amb els requisits en blanc, els copia de la fitxa.
    page.goto(live_server.url + reverse("administration:activity_course_add"))
    page.get_by_label("Fitxa del catàleg").select_option(label=f"Curs: {entry.name}")
    page.get_by_label("Títol").fill("Curs inventat de pantalla")
    page.get_by_label("Data d'inici").fill("2027-06-14")
    page.get_by_label("Data de final").fill("2027-06-15")
    page.get_by_label("Data límit d'inscripció").fill("2027-06-10T20:00")
    hint = page.get_by_text("Si no hi poses res, es copia de la fitxa del catàleg.")
    expect(hint.first).to_be_visible()
    review("curs-nou-requisits")
    page.get_by_role("button", name="Desa l'activitat").click()
    expect(page.get_by_role("heading", name="Curs inventat de pantalla")).to_be_visible()
    course = Activity.objects.get()
    assert (course.min_age, course.min_level.rank, course.licence_required) == (16, 10, True)
