"""ENC-103 al navegador (P-1258 A, decisió 132): una inscripció cancel·lada amb la transferència
desfeta. L'alumne llegeix que ja no l'ha de pagar i el tresorer anul·la el càrrec des de
«Devolucions», amb un motiu. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import cancellation
from apps.activities.tests.helpers import BEFORE_DEADLINE, an_open_outing
from apps.activities.tests.test_cancellation import enrol
from apps.core import charges
from apps.core.models import Charge, Payment

from .conftest import PASSWORD, login_admin, make_admin, menu_entry
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


@pytest.fixture
def undone(transactional_db):
    manager = make_admin("cursos.desfet", "courses_manager")
    treasurer = make_admin("tresoreria.desfet", "treasurer")
    row, account = enrol(an_open_outing(manager, title="Sortida inventada desfeta"))
    charges.record_payment(
        row.charge, method=Payment.Method.TRANSFER, origin="reconciliation", by=treasurer
    )
    row.charge.refresh_from_db()
    cancellation.cancel_enrolment(row, by=account, reason="Ho deixo.", now=BEFORE_DEADLINE)
    charges.revert_paid_transfer(row.charge, "Casada per error (inventat).", by=treasurer)
    account.set_password(PASSWORD)
    account.save()
    return row, account, treasurer


def test_nobody_pays_it_and_the_treasurer_voids_it(page, live_server, undone, review):
    row, account, treasurer = undone
    login_personal(page, live_server.url, account)
    page.goto(live_server.url + reverse("payments:charge", args=[row.charge_id]))
    expect(page.get_by_text("Aquest càrrec ja no s'ha de pagar")).to_be_visible()
    expect(page.get_by_role("button", name="Paga amb")).to_have_count(0)
    review("1-alumne-ja-no-es-paga")

    page.context.clear_cookies()
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Devolucions").click()
    table = page.get_by_role("table", name="Devolucions")
    expect(table).to_contain_text("Càrrec que ja no s'ha de pagar")
    expect(table).to_contain_text("allò que pagava ja és cancel·lat")
    review("2-devolucions")
    table.get_by_role("link", name="Revisa · Càrrec que ja no s'ha de pagar").click()
    expect(page.get_by_role("heading", name="Revisa un càrrec")).to_be_visible()
    void = page.get_by_role("button", name="Anul·la el càrrec")
    expect(void).to_have_class("boto boto-perill")
    void.click()  # sense motiu
    expect(page.get_by_role("alert")).to_contain_text("Per anul·lar un càrrec cal un motiu.")
    review("3-anulla-sense-motiu")
    page.get_by_label("Motiu per anul·lar-lo").fill("Els diners no han arribat (inventat)")
    void.click()
    expect(page.locator(".avis[role=status]")).to_contain_text("Càrrec anul·lat.")
    expect(page.get_by_role("table", name="Devolucions")).not_to_contain_text("ja no s'ha de pagar")
    row.charge.refresh_from_db()
    assert row.charge.status == Charge.Status.CANCELLED
