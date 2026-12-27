"""Accions d'una sol·licitud d'ajut presentada al navegador (T-M09A-20; P-M09A-E; AJ6 i AJ13): el
tresorer registra un requeriment d'esmena (la data límit la proposa el termini d'esmena), el
respon i, en una de concedida, registra l'ingrés. Pantalles a 1280, 390 i 320 px. Dades
inventades."""

from datetime import date

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Department
from apps.grants import services
from apps.grants.models import GrantApplication, GrantCall
from apps.grants.tests.test_resolution import resolution
from apps.grants.tests.test_transitions import SUBMISSION, prepared
from apps.treasury import services as treasury

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
S = GrantApplication.Status


def _submitted(call, treasurer):
    application = services.create_application(
        call,
        responsible=treasurer.person,
        department=Department.objects.get(name="General"),
        by=treasurer,
    )
    prepared(application, call, treasurer)
    return services.transition(application, S.SUBMITTED, by=treasurer, **SUBMISSION)


def test_the_treasurer_records_a_requirement_and_the_grant_income(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer")
    call = GrantCall.objects.create(
        body="Diputació Inventada", name="Medi marí", edition_label="2027", created_by=treasurer,
        max_resolution_days=90, amendment_term_days=10,
    )  # fmt: skip
    application = _submitted(call, treasurer)
    login_admin(page, live_server.url, "tresorer.prova")
    page.goto(live_server.url + reverse("administration:grant_application", args=[application.pk]))
    page.get_by_text("Registra un requeriment").click()
    page.get_by_label("Rebut o obert el").fill("2027-03-01")
    page.get_by_label("Què demana").fill("Falta el pressupost signat.")
    page.get_by_label("Persona responsable").select_option(label="Tresorer Prova")
    page.get_by_role("button", name="Registra el requeriment").click()
    expect(page.get_by_role("cell", name="11/03/2027")).to_be_visible()  # rebut + 10 dies
    review("fitxa-sollicitud-requeriment")
    page.get_by_text("Respon o canvia la data límit").click()
    page.get_by_label("Respost el").fill("2027-03-08")
    page.get_by_role("button", name="Marca'l respost").click()
    expect(page.get_by_text("Respost el 08/03/2027")).to_be_visible()

    granted = services.transition(
        _submitted(call, treasurer), S.GRANTED, by=treasurer, resolved_on=date(2027, 6, 1),
        resolution_file=resolution(treasurer.person), amount_granted_cents=240000,
    )  # fmt: skip
    page.goto(live_server.url + reverse("administration:grant_application", args=[granted.pk]))
    page.get_by_label("Import rebut").fill("1200")
    page.get_by_label("Compte", exact=True).select_option(label="Banc principal")
    page.get_by_label("Data de valor").fill("2026-12-01")
    review("fitxa-sollicitud-concedida")
    page.get_by_role("button", name="Registra l'ingrés").click()
    expect(page.get_by_text("Ingrés registrat.")).to_be_visible()
    # ENC-085 (L-M09-05): la part de l'altre departament és un segon ingrés.
    Department.objects.create(name="Fons marí")
    page.reload()
    page.get_by_label("Import rebut").fill("800")
    page.get_by_label("Compte", exact=True).select_option(label="Banc principal")
    page.get_by_label("Data de valor").fill("2026-12-01")
    page.get_by_label("Departament", exact=True).select_option(label="Fons marí")
    page.get_by_role("button", name="Registra l'ingrés").click()
    expect(page.get_by_text("800,00 € · Fons marí")).to_be_visible()
    # ENC-117 (MAN-71): un ingrés anul·lat es veu com a anul·lat.
    first = granted.incomes.order_by("pk").first()
    treasury.reverse(first.movement, reason="Import equivocat (inventat).", by=treasurer)
    page.reload()
    rows = page.get_by_role("listitem")
    expect(rows.filter(has_text="1.200,00 €")).to_contain_text("Anul·lat")
    expect(rows.filter(has_text="Anul·lat")).to_have_count(1)
    review("fitxa-sollicitud-ingres")
