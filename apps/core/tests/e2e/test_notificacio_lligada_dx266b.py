"""T-DX-266b (P-1006 B, resposta del propietari del 18/12/2026): en lligar una notificació sense
intent a un càrrec, el tresorer tria si s'ha cobrat amb targeta o amb Bizum, sense cap opció triada
d'entrada. Amb l'interruptor `payments.unmatched_notification_actions_enabled` encès només a la
prova (a producció continua apagat). Pantalles a 1280, 390 i 320 px. Només dades inventades.
"""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import audit, charges
from apps.core.models import Payment, Person, Setting
from apps.payments import reviews
from apps.payments.models import ProviderEvent

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_treasurer_chooses_bizum_to_link_a_notification(
    page, live_server, transactional_db, review
):
    Setting.objects.filter(key=reviews.EVENT_ACTIONS).update(initial_value=True)
    person = Person.objects.create(first_name="Pere", last_name="Prova Inventat", origin="web")
    charge = charges.create_charge(
        person, kind="fee", amount_cents=9000, concept="Quota 2027 (prova)", origin="members",
        by=audit.system("proves-e2e"),
    )  # fmt: skip
    event = ProviderEvent.objects.create(
        provider_code="fake", payload_hash="9" * 64, event_type="paid", order_id="ORD-PROVA-266B",
        amount_cents=9000, currency="EUR", result=ProviderEvent.Result.TO_REVIEW,
    )  # fmt: skip
    login_admin(page, live_server.url, make_admin("tresoreria.prova", "treasurer").login)
    page.goto(live_server.url + reverse("administration:payments_event_review", args=[event.pk]))

    card, bizum = page.get_by_role("radio", name="Targeta"), page.get_by_role("radio", name="Bizum")
    expect(card).not_to_be_checked()
    expect(bizum).not_to_be_checked()
    review("notificacio")

    page.get_by_label("Número de càrrec").fill(str(charge.pk))
    page.get_by_label("Motiu").first.fill("Comprovat al portal del proveïdor (prova)")
    page.get_by_role("button", name="Lliga-la a un càrrec").click()
    expect(page.get_by_text("Tria si s'ha cobrat amb targeta o amb Bizum.").first).to_be_visible()
    review("sense-metode")
    assert not Payment.objects.exists()

    page.get_by_role("radio", name="Bizum").check()
    page.get_by_role("button", name="Lliga-la a un càrrec").click()
    expect(page.get_by_role("heading", name="Llistat de pagaments")).to_be_visible()
    assert Payment.objects.get().method == "bizum"
