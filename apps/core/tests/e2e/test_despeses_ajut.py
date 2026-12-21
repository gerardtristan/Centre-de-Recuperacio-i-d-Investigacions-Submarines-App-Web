"""Despeses lligades a un ajut al navegador (ENC-009 a3; D-35; AJ7): el tresorer, des de la fitxa
d'una sol·licitud concedida, lliga una despesa amb l'import imputat i en dona de baixa una altra.
Pantalles a 1280, 390 i 320 px. Dades inventades."""

from datetime import date

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Department
from apps.grants import justification, services
from apps.grants.models import GrantApplication, GrantCall
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_resolution import resolution
from apps.grants.tests.test_transitions import SUBMISSION, prepared

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
S = GrantApplication.Status


def test_the_treasurer_links_expenses_to_a_granted_application(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer")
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
    services.transition(
        application, S.GRANTED, by=treasurer, resolved_on=date(2027, 6, 1),
        resolution_file=resolution(treasurer.person), amount_granted_cents=240000,
    )  # fmt: skip
    boat = expense(treasurer, amount=50000, number="F-1")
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
