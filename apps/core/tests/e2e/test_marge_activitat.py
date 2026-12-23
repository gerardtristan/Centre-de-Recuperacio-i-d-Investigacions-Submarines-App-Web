"""Marge d'una activitat al navegador (P-M09-D; MG5, MG6 i MG7): el tresorer hi posa un cost
previst, veu el marge previst i tanca una activitat feta, amb el marge congelat. I la factura de
cancel·lació d'un centre, repartida a una sortida cancel·lada, que es tanca amb pèrdua (ENC-084).
Pantalles a 1280, 390 i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import Activity
from apps.activities.tests.helpers import START, an_outing
from apps.expenses.models import Expense, ExpenseCategory, Supplier
from apps.expenses.services import record_expense
from apps.expenses.tests.test_expenses import data, invoice

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_treasurer_plans_and_closes(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    activity = an_outing(manager, title="Sortida inventada a les Medes")
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.DONE)
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:activity_margin', args=[activity.pk])}")
    expect(page.get_by_role("heading", name="Sortida inventada a les Medes")).to_be_visible()
    expect(page.get_by_role("heading", name="Marge previst")).to_be_visible()
    page.get_by_label("Categoria").select_option(label="Embarcació")
    page.get_by_label("Import previst (€)").fill("250,00")
    page.get_by_role("button", name="Desa el cost previst").click()
    expect(page.get_by_text("Cost previst desat.")).to_be_visible()
    expect(
        page.get_by_role(
            "table", name="Per categoria. Compten mentre la categoria no té costos reals."
        )
    ).to_contain_text("Embarcació")
    review("marge-previst")

    page.get_by_role("button", name="Tanca l'activitat").click()
    expect(page.get_by_text("Activitat tancada: el marge real queda congelat.")).to_be_visible()
    expect(page.get_by_role("heading", name="Marge congelat")).to_be_visible()
    review("marge-congelat")


def test_a_cancelled_outing_closes_with_a_loss(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    activity = an_outing(manager, title="Sortida inventada a les Illes")
    Activity.objects.filter(pk=activity.pk).update(
        status=Activity.Status.CANCELLED, cancellation_reason="Vent fort (inventat)."
    )
    treasurer = make_admin("tresorer.prova", "treasurer")
    spent = record_expense(by=treasurer, **data(
        Supplier.objects.create(name="Centre Inventat SL"), amount_cents=3000, invoice_date=START,
        category=ExpenseCategory.objects.get(is_material_rental=True),
        description="Cancel·lació d'una reserva",
    ))  # fmt: skip
    Expense.objects.filter(pk=spent.pk).update(invoice_file=invoice(treasurer.person))
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:expense_allocate', args=[spent.pk])}")
    page.get_by_label(f"Sortida inventada a les Illes ({START:%d/%m/%Y}, cancel·lada)").check()
    page.get_by_label("A parts iguals").check()
    page.get_by_role("button", name="Proposa els imports").click()
    review("reparteix-cancellada")
    page.get_by_role("button", name="Desa el repartiment").click()
    expect(page.get_by_text("Repartiment desat.")).to_be_visible()

    page.goto(f"{live_server.url}{reverse('administration:activity_margin', args=[activity.pk])}")
    expect(page.get_by_text("L'activitat continua cancel·lada i no s'avisa ningú.")).to_be_visible()
    review("tancar-cancellada")
    page.get_by_role("button", name="Tanca l'activitat").click()
    expect(page.get_by_role("heading", name="Marge congelat")).to_be_visible()
    expect(page.get_by_text("Pèrdua")).to_be_visible()
    review("cancellada-tancada")
