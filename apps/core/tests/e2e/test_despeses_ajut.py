"""Despeses lligades a un ajut al navegador (ENC-009 a3; D-35; AJ7): el tresorer, des de la fitxa
d'una sol·licitud concedida, lliga una despesa d'un segon departament que ja té un ingrés de l'ajut
(ENC-107), amb l'import imputat, i en dona de baixa una altra.
Pantalles a 1280, 390 i 320 px. Dades inventades."""

from datetime import date

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Department
from apps.grants import justification, services
from apps.grants.models import GrantApplication, GrantCall
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_package_10a import linked
from apps.grants.tests.test_resolution import resolution
from apps.grants.tests.test_second_department_enc107 import receive
from apps.grants.tests.test_transitions import SUBMISSION, prepared

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
S = GrantApplication.Status


def _granted(treasurer):
    call = GrantCall.objects.create(
        body="Diputació Inventada", name="Medi marí", edition_label="2027", created_by=treasurer,
        max_resolution_days=90,
    )  # fmt: skip
    application = services.create_application(
        call,
        responsible=treasurer.person,
        department=Department.objects.get(name="General"),
        by=treasurer,
    )
    prepared(application, call, treasurer)
    services.transition(application, S.SUBMITTED, by=treasurer, **SUBMISSION)
    return services.transition(
        application, S.GRANTED, by=treasurer, resolved_on=date(2027, 6, 1),
        resolution_file=resolution(treasurer.person), amount_granted_cents=240000,
    )  # fmt: skip


def test_the_treasurer_links_expenses_to_a_granted_application(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer")
    application = _granted(treasurer)
    diving = Department.objects.create(name="Fons marí")
    receive(application, treasurer, diving)
    boat = expense(treasurer, amount=50000, number="F-1", department=diving)
    earlier = expense(treasurer, amount=6500, number="F-2", description="Lloguer de botelles")
    justification.link_expense(application, earlier, 6500, by=treasurer)
    login_admin(page, live_server.url, "tresorer.prova")

    page.goto(live_server.url + reverse("administration:grant_application", args=[application.pk]))
    expect(page.get_by_role("heading", name="Despeses lligades")).to_be_visible()
    page.get_by_label("Despesa", exact=True).select_option(value=str(boat.pk))
    page.get_by_label("Import imputat").fill("400")
    review("fitxa-sollicitud-despeses")
    page.get_by_role("button", name="Lliga la despesa").click()
    expect(page.get_by_text("Despesa lligada a l'ajut.")).to_be_visible()
    page.get_by_role("button", name="Dona-la de baixa Lloguer de botelles").click()
    expect(page.get_by_text("Despesa donada de baixa de l'ajut.")).to_be_visible()
    expect(page.get_by_text("Donada de baixa el")).to_be_visible()
    review("fitxa-sollicitud-despeses-lligades")
    assert list(
        application.expense_links.filter(removed_at__isnull=True).values_list("amount_cents")
    ) == [(40000,)]


def test_the_board_opens_the_documents_of_a_linked_expense(
    page, live_server, transactional_db, review
):
    """ENC-032 (C5): la junta, des de la sol·licitud, obre la factura i el comprovant."""
    treasurer = make_admin("tresorer.prova", "treasurer")
    application = _granted(treasurer)
    boat = linked(application, treasurer, 50000, "F-1", masked=False)
    linked(application, treasurer, 6500, "F-2", docs=(), description="Lloguer de botelles")
    make_admin("junta.prova", "board")
    login_admin(page, live_server.url, "junta.prova")

    page.goto(live_server.url + reverse("administration:grant_application", args=[application.pk]))
    table = page.get_by_role("table", name="Les vigents entren al paquet de justificació")
    expect(table.get_by_role("link", name="Factura · Sortida de mostreig")).to_be_visible()
    expect(table.get_by_role("link", name="Comprovant del banc")).to_have_count(1)
    review("fitxa-sollicitud-documents")
    boat.refresh_from_db()
    url = reverse("administration:private_file", args=[boat.invoice_file_id])
    assert page.request.get(live_server.url + url).status == 200


def test_the_treasurer_reads_the_log_of_the_grants(page, live_server, transactional_db, review):
    """ENC-032 (AJ11): des d'«Ajuts», el registre d'activitat només amb les entrades dels ajuts."""
    treasurer = make_admin("tresorer.prova", "treasurer")
    _granted(treasurer)
    login_admin(page, live_server.url, "tresorer.prova")
    page.goto(live_server.url + reverse("administration:grants"))
    review("ajuts-amb-registre")
    page.get_by_role("link", name="Registre d'activitat").click()
    expect(page.get_by_text("Només hi surten les entrades dels ajuts.")).to_be_visible()
    table = page.get_by_role("table")
    expect(table).to_contain_text("Estat d'una sol·licitud d'ajut canviat")
    expect(table).not_to_contain_text("Ha entrat")
    expect(table).not_to_contain_text("Adreça IP")
    review("registre-dels-ajuts")
