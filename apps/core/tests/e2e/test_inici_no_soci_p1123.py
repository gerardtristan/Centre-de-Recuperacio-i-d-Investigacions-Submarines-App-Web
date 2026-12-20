"""P-1123 (opció A) al navegador: una persona amb compte personal i sense fitxa de soci, inscrita a
un curs de pagament, troba el pagament pendent a l'inici («Què has de fer ara», amb «Paga ara») i
la secció «Els meus pagaments». Només dades inventades."""

import pytest
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import audit, charges
from apps.core.models import Charge, Department, Payment, Person
from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_a_non_member_sees_the_pending_course_payment_on_the_home(
    page, live_server, builder, review, page_checks
):
    person = Person.objects.create(
        first_name="Laia",
        last_name="Alumna Inventada",
        contact_email="laia.alumna@example.org",
        origin=Person.Origin.WEB,
    )
    account = builder.personal(person)
    system, department = audit.system("proves"), Department.objects.create(name="Cursos inventats")

    def enrolment(concept, cents):
        return charges.create_charge(
            person,
            kind=Charge.Kind.ENROLMENT,
            amount_cents=cents,
            concept=concept,
            origin="activities",
            department=department,
            by=system,
        )

    done = enrolment("Sortida inventada a les Medes", 3000)
    payment = Payment.objects.create(
        charge=done, method=Payment.Method.CARD, amount_cents=3000, paid_at=timezone.now()
    )
    charges.mark_paid(done, payment, origin="provider", by=system)
    enrolment("Curs inventat Open Water", 12000)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}/")
    strip = page.locator(".franja-estat")
    expect(strip).to_contain_text("Què has de fer ara")
    expect(strip).to_contain_text("Curs inventat Open Water")
    expect(strip).to_contain_text("120,00")
    expect(strip.get_by_role("link", name="Paga ara")).to_have_count(1)
    expect(page.locator(".boto-principal")).to_have_count(1)  # D19: el «Paga ara»
    expect(page.get_by_role("heading", name="Encara no ets soci")).to_be_visible()
    expect(page.get_by_role("heading", name="Els meus pagaments")).to_be_visible()
    expect(page.locator("table.taula")).to_contain_text("Sortida inventada a les Medes")
    review("inici-no-soci")
    strip.get_by_role("link", name="Paga ara").click()
    expect(page.get_by_text("Curs inventat Open Water").first).to_be_visible()
