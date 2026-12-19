"""Safata «Per revisar» a l'inici de l'administració (auditoria de disseny P0-6a, F5; P-983 = A,
decisió 117). El tresorer veu els comptadors i arriba a la llista; un compte sense el permís no en
veu cap. Pantalles a 1280, 390 i 320 px. Només dades inventades.
"""

import pytest
from playwright.sync_api import expect

from apps.core import audit, charges
from apps.core.models import Person
from apps.payments import attempts
from apps.payments.models import PaymentAttempt, ProviderEvent

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
S = PaymentAttempt.Status
SYSTEM = audit.system("proves-e2e")


def test_treasurer_sees_the_counters_and_reaches_the_list(
    page, live_server, transactional_db, review
):
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    charge = charges.create_charge(
        person, kind="fee", amount_cents=9000, concept="Quota 2027 (prova)", origin="members",
        by=SYSTEM,
    )  # fmt: skip
    attempt = attempts.create_attempt(charge, PaymentAttempt.Method.CARD)
    attempt = attempts.transition(attempt, S.IN_PROGRESS, by=SYSTEM)
    attempts.transition(attempt, S.TO_REVIEW, by=SYSTEM, reason="L'import no quadra (prova)")
    ProviderEvent.objects.create(
        provider_code="fake", payload_hash="1" * 64, event_type="PAID", order_id="ORD-PROVA-9",
        amount_cents=3500, result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    review("inici-tresorer")
    tray = page.get_by_role("region", name="Per fer ara")
    expect(tray.get_by_role("link", name="1 pagament a revisar")).to_be_visible()
    expect(tray.get_by_role("link", name="1 notificació sense intent")).to_be_visible()
    # Un comptador a 0 no surt.
    expect(tray.get_by_role("link", name="0 retornats per decidir")).to_have_count(0)
    tray.get_by_role("link", name="1 notificació sense intent").click()
    expect(page.get_by_role("heading", name="Llistat de pagaments")).to_be_visible()
    expect(page.locator("#notificacions-sense-intent")).to_be_in_viewport()


def test_without_the_permission_there_are_no_payment_counters(
    page, live_server, transactional_db, review
):
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    expect(page.get_by_role("heading", name="Administració del C.R.I.S.")).to_be_visible()
    review("inici-sense-permis")
    tray = page.get_by_role("region", name="Per fer ara")
    expect(tray).to_be_visible()  # la cua de la secretaria, sense els comptadors de pagaments
    expect(tray.get_by_role("link", name="pagament a revisar")).to_have_count(0)
