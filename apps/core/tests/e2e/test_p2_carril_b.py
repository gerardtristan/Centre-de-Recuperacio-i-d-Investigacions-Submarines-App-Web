"""P2 del carril B de l'auditoria de disseny (T-DX-220) al navegador: les fitxes de la
conciliació filtren, la liquidació i els moviments sense codis de proveïdor, la línia de permís
de l'administrador, «Anul·la el moviment»
a la columna «Acció» i l'estat del projecte com a insígnia.
Captures a 1280 i 390 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import catalogue
from apps.activities.tests.helpers import general
from apps.activities.tests.test_environment import env_outing
from apps.core import audit as core_audit
from apps.core import charges
from apps.core.models import Person
from apps.treasury import settlements
from apps.treasury.references import transfer_reference
from apps.treasury.tests import test_settlement_reconciliation as sr
from apps.treasury.tests.test_reconciliation import lines
from apps.treasury.tests.test_record_income import new_transit
from apps.treasury.tests.test_settlements import collected

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def admin_url(base, name, *args):
    return f"{base}{reverse(f'administration:{name}', args=args)}"


def test_conciliacio_i_moviments(page, live_server, transactional_db, settings, capture):
    new_transit(settings.PAYMENTS_PROVIDER, "Trànsit del proveïdor de prova")
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    collected(person, 9000, "REF-A")
    collected(person, 3500, "REF-B")
    treasurer = make_admin("tresoreria.prova", "treasurer")
    # conciliada: la línia de la liquidació
    done = sr.received(external_id="LIQ-PROVA-001")
    settlements.confirm_line(sr.bank_line(treasurer), done.pk, by=treasurer)
    quota = charges.create_charge(
        person, kind="fee", amount_cents=9000, concept="Quota (prova)", origin="proves",
        by=core_audit.system("proves-e2e"),
    )  # fmt: skip
    lines(
        treasurer,
        (9000, f"TRANSF {transfer_reference(quota)} P INVENTAT"),  # proposada: quota
        (4200, "INGRES DESCONEGUT"),  # pendent
    )
    base = live_server.url
    login_admin(page, base, treasurer.login)

    page.goto(admin_url(base, "treasury_reconciliation"))
    main = page.locator("main")
    expect(main).to_contain_text("Liquidació Proveïdor de proves")
    expect(main).not_to_contain_text("Liquidació fake")
    expect(main).not_to_contain_text("Amb el teu rol pots consultar")
    capture("conciliacio")

    page.locator(".deposito-comptadors").get_by_role("link", name="pendent").click()
    expect(page).to_have_url(f"{admin_url(base, 'treasury_reconciliation')}?estat=pending")
    expect(main).to_contain_text("INGRES DESCONEGUT")
    expect(main).not_to_contain_text("P INVENTAT")
    capture("conciliacio-pendents")

    page.goto(admin_url(base, "treasury_movements"))
    expect(main).to_contain_text("Liquidació Proveïdor de proves LIQ-PROVA-001")
    expect(main).not_to_contain_text("Liquidació fake")
    expect(page.get_by_role("columnheader", name="Acció")).to_be_visible()
    capture("moviments")

    page.context.clear_cookies()
    # Algú a qui s'ha tret el permís de conciliar a l'editor (RN-RP-23): només consulta.
    admin = make_admin("admin.prova", "administrator", without=["treasury.reconcile"])
    login_admin(page, base, admin.login)
    page.goto(admin_url(base, "treasury_reconciliation"))
    expect(main).to_contain_text("Amb el teu rol pots consultar les conciliacions")
    capture("conciliacio-administrador")


def test_projecte(page, live_server, transactional_db, capture):
    manager = make_admin("cursos.prova", "courses_manager")
    project = catalogue.create_project(
        by=manager, name="Projecte inventat", objective="Objectiu inventat.", department=general()
    )
    env_outing(manager, project, title="Neteja inventada")
    login_admin(page, live_server.url, manager.login)
    page.goto(admin_url(live_server.url, "environmental_project", project.pk))
    expect(page.locator("dd .estat.estat-ok")).to_have_text("✓ Actiu")
    capture("projecte")
