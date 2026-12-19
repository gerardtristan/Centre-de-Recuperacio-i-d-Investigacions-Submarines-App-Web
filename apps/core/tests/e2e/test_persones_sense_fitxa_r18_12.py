"""R18-12 (P-1108; RN-M01-109; decisió 126): «Persones sense fitxa de soci» a «Socis», només
lectura, sota P24. El tresorer hi arriba pel menú i hi veu nom, correu, activitats i pagaments d'un
convidat; un soci no hi surt; la secretaria no hi té entrada. Pantalles a 1280, 390 i 320 px.
Només dades inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Enrolment
from apps.activities.tests.helpers import a_course
from apps.core import audit, charges
from apps.core.models import Person
from apps.members.tests.test_roster import make_member

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e
SYSTEM = audit.system("proves-e2e")
ENTRY = "Persones sense fitxa de soci"


def _data():
    guest = Person.objects.create(
        first_name="Núria", last_name="Prova Inventada", origin="guest",
        contact_email="nuria.prova@example.org", id_document_type="dni",
        id_document_number="00000000T",
    )  # fmt: skip
    activity = a_course(
        make_admin("cursos.prova", "courses_manager"), title="Curs d'iniciació (prova)"
    )
    Enrolment.objects.create(
        activity=activity, person=guest, status=Enrolment.Status.CONFIRMED,
        channel=Enrolment.Channel.GUEST, price_kind=Enrolment.PriceKind.NON_MEMBER,
        price_cents=6000, created_at=timezone.now(),
    )  # fmt: skip
    charges.create_charge(
        guest, kind="fee", amount_cents=6000, concept="Inscripció al curs (prova)",
        origin="activities", by=SYSTEM,
    )  # fmt: skip
    make_member(1954, "Pere", "Soci Inventat")


def test_the_treasurer_reads_the_people_without_a_member_file(
    page, live_server, transactional_db, review
):
    _data()
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    entry = menu_entry(page, ENTRY)
    entry.click()
    expect(page.get_by_role("heading", name=ENTRY, level=1)).to_be_visible()
    expect(page).to_have_url(f"{live_server.url}{reverse('administration:non_members')}")
    expect(entry).to_have_attribute("aria-current", "page")
    table = page.get_by_role("table")
    expect(table).to_contain_text("Núria Prova Inventada")
    expect(table).to_contain_text("nuria.prova@example.org")
    expect(table).to_contain_text("Curs d'iniciació (prova)")
    expect(table).to_contain_text("Inscripció al curs (prova)")
    expect(table).to_contain_text("60,00 €")
    expect(table).not_to_contain_text("00000000T")
    expect(table).not_to_contain_text("Pere Soci Inventat")  # té fitxa de soci
    # Només lectura: cap formulari ni cap botó d'acció a la taula.
    expect(table.get_by_role("button")).to_have_count(0)
    review("persones-sense-fitxa")


def test_the_secretary_has_no_entry_and_the_route_is_not_found(
    page, live_server, transactional_db, page_checks
):
    secretary = make_admin("secretaria.prova", "secretary")
    url = reverse("administration:non_members")
    page_checks.expect(404, url)  # el «no trobat» de sempre, no un 403
    login_admin(page, live_server.url, secretary.login)
    expect(page.get_by_role("link", name=ENTRY)).to_have_count(0)
    response = page.goto(f"{live_server.url}{url}")
    assert response.status == 404
