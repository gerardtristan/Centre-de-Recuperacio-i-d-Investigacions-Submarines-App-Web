"""TEMPORAL (T-DX-266, no es puja): captures amb l'interruptor encès. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import audit, charges
from apps.core.models import Person, Setting
from apps.payments import reviews
from apps.payments.models import ProviderEvent

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
SYSTEM = audit.system("proves-e2e")


def _data():
    Setting.objects.filter(key=reviews.EVENT_ACTIONS).update(initial_value=True)
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    charge = charges.create_charge(
        person, kind="fee", amount_cents=9000, concept="Quota 2027 (prova)", origin="members",
        by=SYSTEM,
    )  # fmt: skip
    ProviderEvent.objects.create(
        provider_code="fake", payload_hash="1" * 64, event_type="paid", order_id="ORD-PROVA-266",
        amount_cents=9000, currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    return charge


def test_tmp_treasurer_links(page, live_server, transactional_db, review):
    charge = _data()
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:payments_list"))
    review("1-llista-encesa")
    page.locator("#notificacions-sense-intent").get_by_role("link", name="Revisa").click()
    expect(page.get_by_role("heading", name="Revisa una notificació")).to_be_visible()
    review("2-notificacio")
    page.get_by_role("button", name="Lliga-la a un càrrec").click()
    expect(page.locator(".errata")).to_be_visible()
    review("3-errors")
    page.get_by_label("Número de càrrec").fill(str(charge.pk))
    page.get_by_label("Compte on han entrat els diners").select_option(label="Caixa")
    page.locator("#id_lliga-reason").fill("Comprovat al proveïdor (motiu inventat)")
    page.get_by_role("button", name="Lliga-la a un càrrec").click()
    expect(page.get_by_text("Notificació lligada")).to_be_visible()
    review("4-lligada")


def test_tmp_admin_without_m14(page, live_server, transactional_db, review):
    _data()
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    page.goto(live_server.url + reverse("administration:payments_list"))
    page.locator("#notificacions-sense-intent").get_by_role("link", name="Revisa").click()
    expect(page.get_by_text("Això ho fa el tresorer")).to_be_visible()
    review("5-sense-m14")
