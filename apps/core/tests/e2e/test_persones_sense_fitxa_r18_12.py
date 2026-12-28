"""«No socis» (RN-M01-109; R18-12 i ENC-138), al grup «Persones» i sota P24: la secretaria hi arriba
pel menú, hi veu nom, correu, data d'alta i el que tenen per pagar, i filtra i busca. Un soci no hi
surt; el responsable de cursos no hi té entrada. Pantalles a 1280, 390 i 320 px. Només dades
inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.accounts.models import Account
from apps.core import audit, charges
from apps.core.models import Person
from apps.members.tests.test_roster import make_member

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e
SYSTEM = audit.system("proves-e2e")
ENTRY = "No socis"


def _data():
    for first, last, owed in (
        ("Núria", "Prova Inventada", 6000),
        ("Òscar", "Mostra Inventada", 0),
        ("Dolors", "Exemple Inventat", 40000),
    ):
        person = Person.objects.create(
            first_name=first, last_name=last, origin="guest", phone="600000000",
            contact_email=f"{last.split()[0].lower()}@example.org",
        )  # fmt: skip
        if owed:
            charges.create_charge(
                person, kind="fee", amount_cents=owed, concept="Inscripció al curs (prova)",
                origin="activities", by=SYSTEM,
            )  # fmt: skip
    Account.objects.create_personal(person, "exemple@example.org")
    make_member(1954, "Pere", "Soci Inventat")


def test_the_secretary_reads_filters_and_searches(page, live_server, transactional_db, review):
    _data()
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    entry = menu_entry(page, ENTRY)
    entry.click()
    expect(page.get_by_role("heading", name=ENTRY, level=1)).to_be_visible()
    expect(page).to_have_url(f"{live_server.url}{reverse('administration:non_members')}")
    expect(entry).to_have_attribute("aria-current", "page")
    table = page.get_by_role("table")
    for text in ("Núria Prova Inventada", "prova@example.org", "60,00 € pendents", "Al dia"):
        expect(table).to_contain_text(text)
    expect(table).not_to_contain_text("600000000")
    expect(table).not_to_contain_text("Pere Soci Inventat")  # té fitxa de soci
    review("no-socis")

    summary = page.locator("#llistat-resum")
    page.get_by_label("Sense compte").check()
    page.get_by_role("button", name="Filtra").click()
    expect(summary).to_have_text("2 no socis")
    expect(page).to_have_url(
        f"{live_server.url}{reverse('administration:non_members')}?sense_compte=on"
    )
    page.get_by_label("Nom o correu").fill("oscar")
    page.get_by_role("button", name="Filtra").click()
    expect(summary).to_have_text("1 no soci")
    expect(table).to_contain_text("Òscar Mostra Inventada")


def test_the_courses_manager_has_no_entry_and_the_route_is_not_found(
    page, live_server, transactional_db, page_checks
):
    manager = make_admin("cursos.prova", "courses_manager")
    url = reverse("administration:non_members")
    page_checks.expect(404, url)  # el «no trobat» de sempre, no un 403
    login_admin(page, live_server.url, manager.login)
    expect(page.get_by_role("link", name=ENTRY)).to_have_count(0)
    response = page.goto(f"{live_server.url}{url}")
    assert response.status == 404
