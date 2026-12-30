"""«Pendents per antiguitat» al navegador (ENC-166 b; T1): el tresorer obre el tram dels més
antics, hi busca una persona i ordena per import; sense P4, cap nom. Pantalles a 1280, 390 i 320
px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Person
from apps.core.money import euros
from apps.treasury.tests.test_aging_enc166 import build_world

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def charges_owed():
    people = [
        Person.objects.create(first_name=first, last_name=last, origin="web")
        for first, last in (("Núria", "Prova Inventada"), ("Pere", "Prova Inventat"))
    ]
    build_world(make_admin("cursos.prova", "courses_manager"), *people)


def test_the_treasurer_finds_the_oldest_charges(page, live_server, transactional_db, review):
    charges_owed()
    login_admin(page, live_server.url, make_admin("tresorer.prova", "treasurer").login)
    page.goto(live_server.url + reverse("administration:treasury_aging"))
    rows = page.locator("#llistat tbody tr")
    expect(rows).to_have_count(6)
    expect(rows.first).to_contain_text(euros(50000))
    review("pendents")

    page.get_by_role("link", name="Més de 60 dies").click()
    expect(rows).to_have_count(1)
    expect(page.get_by_role("link", name="Més de 60 dies")).to_have_attribute(
        "aria-current", "true"
    )
    page.get_by_role("link", name="Treu els filtres").click()
    expect(rows).to_have_count(6)

    page.get_by_role("button", name="Import").click()
    expect(rows.first).to_contain_text(euros(1))
    page.get_by_label("Persona, concepte, import o referència").fill("nuria")
    page.get_by_role("button", name="Filtra").click()
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text(euros(9000))


def test_without_p4_the_screen_has_no_name(page, live_server, transactional_db, review):
    charges_owed()
    treasurer = make_admin("tresorer.prova", "treasurer", without=["members.list"])
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:treasury_aging"))
    expect(page.locator("#llistat tbody tr")).to_have_count(6)
    expect(page.get_by_text("Prova Inventa")).to_have_count(0)
    expect(page.get_by_label("Concepte, import o referència")).to_be_visible()
    review("pendents-sense-noms")
