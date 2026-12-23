"""Marge d'una activitat al navegador (P-M09-D; MG5, MG6 i MG7): el tresorer hi posa un cost
previst, veu el marge previst i tanca una activitat feta, amb el marge congelat. I la factura de
cancel·lació d'un centre, repartida a una sortida cancel·lada, que es tanca amb pèrdua (ENC-084).
I el marge d'un període reobert, que es recalcula sense la comissió tardana del banc (ENC-089).
Pantalles a 1280, 390 i 320 px. Dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Activity
from apps.activities.tests.helpers import START, an_outing
from apps.expenses.models import Expense, ExpenseCategory, Supplier
from apps.expenses.services import record_expense
from apps.expenses.tests.test_expenses import data, invoice
from apps.margins import closing, period_closing
from apps.margins.models import MarginSnapshot
from apps.margins.tests.test_period_closing import NOV, period
from apps.margins.tests.test_recompute_enc089 import SYSTEM, paid_without_fee
from apps.treasury.services import record_fee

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


def test_the_margin_of_a_reopened_period_is_recomputed(page, live_server, transactional_db, review):
    """RN-M09-24 i CA-M09-26: la comissió que va arribar tard surt a part i no hi compta."""

    def at(month, day):
        return timezone.make_aware(datetime.datetime(2026, month, day, 12))

    activity = an_outing(
        make_admin("cursos.prova", "courses_manager"), title="Sortida inventada a Begur"
    )
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.DONE)
    activity.refresh_from_db()
    treasurer = make_admin("tresorer.prova", "treasurer")
    payment = paid_without_fee(activity)
    closing.close_activity(activity, by=treasurer, now=at(11, 20))
    november = period(NOV)
    period_closing.close(november, by=treasurer, now=at(12, 1))
    record_fee(payment, 30, by=SYSTEM)
    period_closing.reopen(
        november, by=make_admin("admin.prova", "administrator"), now=at(12, 2),
        reason="Repartiment mal fet (inventat).",
    )  # fmt: skip
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:activity_margin', args=[activity.pk])}")
    expect(
        page.get_by_role("heading", name="Període reobert: del 01/11/2026 al 30/11/2026")
    ).to_be_visible()
    expect(page.get_by_role("table", name="Moviments tardans.")).to_contain_text("-0,30")
    review("periode-reobert")
    page.get_by_label("He corregit l'error i vull substituir el marge congelat").check()
    page.get_by_role("button", name="Recalcula el marge").click()
    expect(page.get_by_text("Marge recalculat. L'anterior queda guardat.")).to_be_visible()
    expect(page.get_by_text("Recalculat el")).to_be_visible()
    review("marge-recalculat")
    assert MarginSnapshot.objects.filter(activity=activity).count() == 2
