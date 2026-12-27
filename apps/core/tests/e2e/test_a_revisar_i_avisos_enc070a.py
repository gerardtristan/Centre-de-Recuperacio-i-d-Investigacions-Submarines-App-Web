"""ENC-070a (decisió 131). P-378 B: el tresorer tanca amb una nota una notificació del proveïdor
sense intent, amb l'interruptor de lligar-la apagat, i surt a «Tancats». P-1087 A: en anul·lar un
pagament registrat a mà d'una inscripció, qui la porta rep l'avís a la safata; la inscripció no
canvia sola. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.test_charge_paid import enrolment
from apps.core.models import Payment, Setting
from apps.payments import manual_corrections
from apps.payments.models import ProviderEvent
from apps.treasury import services
from apps.treasury.models import TreasuryAccount

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
NOTE = "Prova del proveïdor, no és de cap soci (nota inventada)"


def test_the_treasurer_closes_a_notification_with_a_note(
    page, live_server, transactional_db, review
):
    ProviderEvent.objects.create(
        provider_code="fake", payload_hash="7" * 64, event_type="paid", order_id="ORD-PROVA-070",
        amount_cents=9000, currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    login_admin(page, live_server.url, make_admin("tresoreria.prova", "treasurer").login)
    page.goto(live_server.url + reverse("administration:payments_list"))
    page.get_by_role("link", name="Revisa · ORD-PROVA-070").click()
    expect(page.get_by_role("button", name="Lliga-la a un càrrec")).to_have_count(0)
    page.get_by_role("button", name="Tanca-la").click()
    expect(page.get_by_role("alert")).to_contain_text("Cal una nota per tancar-la.")
    review("notificacio-tanca-sense-nota")

    page.get_by_label("Nota").fill(NOTE)
    page.get_by_role("button", name="Tanca-la").click()
    expect(page.locator(".avis[role=status]")).to_contain_text("No s'ha mogut cap diner.")
    closed = page.locator("#notificacions-tancades")
    expect(closed).to_contain_text(NOTE)
    expect(page.locator("#notificacions-sense-intent")).to_have_count(0)
    review("notificacio-tancada")
    assert not Payment.objects.exists()


def test_whoever_handles_the_enrolment_reads_that_the_payment_was_cancelled(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    manager = make_admin("cursos.prova", "courses_manager")
    row = enrolment(manager)
    services.record_manual_payment(
        row.charge, account=TreasuryAccount.objects.get(name="Caixa"), by=treasurer,
        reason="Paga en efectiu (motiu inventat)",
    )  # fmt: skip
    Setting.objects.filter(key=manual_corrections.SWITCH).update(initial_value=True)
    manual_corrections.revert(Payment.objects.get(), reason="Prova inventada", by=treasurer)

    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:notices"))
    notice = page.locator("details.apoderado-avis").filter(has_text="torna a estar pendent")
    notice.locator("summary").click()
    expect(notice).to_contain_text("No canvia sola")
    review("avis-pagament-anullat")
