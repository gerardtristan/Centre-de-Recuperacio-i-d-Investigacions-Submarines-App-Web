"""ENC-002 al navegador, de cap a cap amb el proveïdor de proves: inscripció pagada → cancel·lada →
proposta → el tresorer la fa des de «Devolucions» → càrrec i rebut anul·lats. I «Torna els
diners» d'un pagament des del llistat de pagaments, en part. Totes dues demanen un codi TOTP nou
(decisió 096). Pantalles a 1280, 390 i 320 px.
Només dades inventades."""

import re

import pyotp
import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import cancellation
from apps.activities.tests.helpers import BEFORE_DEADLINE, an_open_outing
from apps.activities.tests.test_attendance import enrolled
from apps.activities.tests.test_cancellation import enrol, pay
from apps.core.models import Charge
from apps.equipment import assignments, handover, inventory, rental_charges
from apps.equipment.models import EquipmentType, UsagePrice
from apps.payments.models import Receipt, RefundRequest
from apps.payments.providers import fake

from .conftest import TOTP_KEY, login_admin, make_admin, menu_entry

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
REASON = "Activitat anul·lada pel club (motiu inventat)"


def new_code():
    # Un codi d'un interval posterior al de l'entrada: el mateix no es pot fer servir dues vegades.
    return pyotp.TOTP(TOTP_KEY).at(timezone.now(), counter_offset=1)


@pytest.fixture
def paid_enrolment(transactional_db):
    fake.reset()
    manager = make_admin("cursos.prova", "courses_manager")
    row, account = enrol(an_open_outing(manager, title="Sortida inventada de devolucions"))
    yield pay(row, account), account
    fake.reset()


def test_the_treasurer_refunds_a_cancelled_enrolment(page, live_server, paid_enrolment, review):
    row, account = paid_enrolment
    cancellation.cancel_enrolment(row, by=account, reason=REASON, now=BEFORE_DEADLINE)
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    entry = menu_entry(page, "Devolucions")  # només surt amb B5
    entry.click()
    expect(page).to_have_url(f"{live_server.url}{reverse('administration:payments_refunds')}")
    proposals = page.get_by_role("table", name="Devolucions")
    expect(proposals).to_contain_text("Inscripció")
    expect(proposals).to_contain_text(REASON)
    review("devolucions-llista")
    page.get_by_label("Càrrec, import, referència o pagador").fill("inventada")  # ENC-121
    page.get_by_label("Tipus").select_option(label="Inscripció")
    page.get_by_role("button", name="Filtra").click()
    expect(page).to_have_url(re.compile(r"\?tipus=inscripcio$"))  # el text no hi surt
    expect(page.locator("#llistat-resum")).to_have_text("1 de 1 per decidir")
    review("devolucions-cerca")

    proposals.get_by_role("link", name="Revisa").click()
    expect(page.get_by_role("heading", name="Revisa una devolució")).to_be_visible()
    page.get_by_role("button", name="Fes la devolució").click()  # sense motiu
    expect(page.get_by_role("alert")).to_contain_text("Cal un motiu que expliqui la decisió.")
    review("devolucio-sense-motiu")
    page.get_by_label("Motiu de la devolució").fill("Devolució acordada (motiu inventat)")
    page.get_by_label("El teu codi TOTP").fill("000")
    page.get_by_role("button", name="Fes la devolució").click()
    expect(page.get_by_role("alert")).to_contain_text("Codi incorrecte")
    expect(page.get_by_label("El teu codi TOTP")).to_have_value("")
    expect(page.get_by_label("Motiu de la devolució")).to_have_value(
        "Devolució acordada (motiu inventat)"
    )
    review("devolucio-codi-incorrecte")
    assert not RefundRequest.objects.exists()
    page.get_by_label("El teu codi TOTP").fill(new_code())
    page.get_by_role("button", name="Fes la devolució").click()

    expect(page.get_by_role("status")).to_contain_text("Devolució feta")
    expect(page.get_by_text("No hi ha cap devolució per fer.")).to_be_visible()
    review("devolucions-buida")
    row.charge.refresh_from_db()
    assert row.charge.status == Charge.Status.CANCELLED
    assert Receipt.objects.get(attempt__charge=row.charge).cancellation is not None


def test_the_treasurer_gives_back_part_of_a_payment(page, live_server, paid_enrolment, review):
    row, _account = paid_enrolment
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    page.goto(f"{live_server.url}{reverse('administration:payments_list')}")
    page.get_by_role("link", name="Torna els diners").click()
    expect(page.get_by_role("heading", name="Torna els diners")).to_be_visible()
    expect(page.get_by_label("Import que es torna")).to_have_value("")  # ENC-002b: sense omplir
    review("torna-els-diners")

    page.get_by_label("Import que es torna").fill("100,00")  # més del pagat (45,00 €)
    page.get_by_label("Motiu").fill("Part del material no s'ha fet servir (motiu inventat)")
    page.get_by_role("button", name="Revisa la devolució").click()
    expect(page.get_by_role("alert")).to_contain_text("passaria de l'import cobrat")
    review("torna-els-diners-error")

    page.get_by_label("Import que es torna").fill("10,00")
    page.get_by_role("button", name="Revisa la devolució").click()
    expect(page.get_by_role("heading", name="Confirma la devolució")).to_be_visible()
    expect(page.get_by_text("Tornaràs 10,00 € d'un pagament de 45,00 €.")).to_be_visible()
    review("torna-els-diners-confirma")  # ENC-002b: encara no s'ha tornat res
    assert not RefundRequest.objects.exists()

    page.get_by_role("button", name="Sí, torna els diners").click()  # sense codi
    expect(page.get_by_role("alert")).to_contain_text("El teu codi TOTP")
    expect(page.get_by_role("heading", name="Confirma la devolució")).to_be_visible()
    review("torna-els-diners-sense-codi")
    assert not RefundRequest.objects.exists()

    page.get_by_label("El teu codi TOTP").fill(new_code())
    page.get_by_role("button", name="Sí, torna els diners").click()
    expect(page.get_by_role("status")).to_contain_text("Devolució feta: 10,00")
    expect(page.get_by_role("table", name="1 devolució d'aquest pagament")).to_contain_text("Feta")
    review("torna-els-diners-feta")
    row.charge.refresh_from_db()
    assert row.charge.status == Charge.Status.PAID  # en part: continua «pagat»


def test_the_treasurer_voids_the_material_of_a_cancelled_enrolment(
    page, live_server, transactional_db, review, monkeypatch
):
    """ENC-180 (c), P-1396: el material ja s'havia lliurat. Amb els càrrecs encesos només aquí."""
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)
    keeper = make_admin("material.prova", "courses_manager", "equipment_manager")
    activity = an_open_outing(keeper, title="Sortida inventada amb material")
    jacket = EquipmentType.objects.get(name="Jaquet")
    UsagePrice.objects.create(
        equipment_type=jacket, member_price_cents=600, non_member_price_cents=900,
        valid_from=activity.starts_on,
    )  # fmt: skip
    student = enrolled(activity, "Alumna")
    piece = inventory.create_item(equipment_type=jacket, by=keeper, size="M")
    row = assignments.assign_club(student, piece, by=keeper)
    handover.deliver(row, by=keeper)
    cancellation.cancel_enrolment(student, by=keeper, reason=REASON)
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Devolucions").click()
    table = page.get_by_role("table", name="Devolucions")
    expect(table).to_contain_text("Material d'una inscripció cancel·lada")
    review("devolucions-material")
    table.get_by_role("link", name="Revisa").click()
    expect(page.get_by_text("El participant ja no el podrà pagar")).to_be_visible()
    page.get_by_role("button", name="Anul·la el càrrec").click()  # sense motiu
    expect(page.get_by_role("alert")).to_contain_text("motiu")
    review("devolucions-material-sense-motiu")
    page.get_by_label("Motiu per anul·lar-lo").fill("No va arribar a venir (motiu inventat)")
    page.get_by_role("button", name="Anul·la el càrrec").click()
    expect(page.get_by_text("Càrrec anul·lat. No s'ha tornat cap diner.")).to_be_visible()
    row.charge.refresh_from_db()
    assert row.charge.status == Charge.Status.CANCELLED
