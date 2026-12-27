"""ENC-017 (P-333 A, darrere de l'interruptor apagat): el tresorer anul·la amb motiu un pagament
registrat a mà per error, des del llistat de pagaments. El càrrec torna a pendent, l'ingrés té el
seu contramoviment i el rebut queda anul·lat. Amb l'interruptor apagat, l'acció no surt.
Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import audit, charges
from apps.core.models import Charge, Person, Setting
from apps.payments import manual_corrections
from apps.payments.models import Receipt
from apps.treasury import services
from apps.treasury.models import Movement, TreasuryAccount

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
LINK = "Anul·la el pagament a mà"
REASON = "Registrat a la persona equivocada (motiu inventat)"


def _paid_by_hand(treasurer):
    person = Person.objects.create(first_name="Núria", last_name="Prova Inventada", origin="guest")
    charge = charges.create_charge(
        person, kind="fee", amount_cents=4500, concept="Entrada a la sortida (prova)",
        origin="members", by=audit.system("proves-e2e"),
    )  # fmt: skip
    services.record_manual_payment(
        charge, account=TreasuryAccount.objects.get(name="Caixa"), by=treasurer,
        reason="Paga en efectiu (motiu inventat)",
    )  # fmt: skip
    return charge


def test_the_treasurer_cancels_a_manual_payment(page, live_server, transactional_db, review):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    charge = _paid_by_hand(treasurer)
    login_admin(page, live_server.url, treasurer.login)
    url = f"{live_server.url}{reverse('administration:payments_list')}"

    page.goto(url)  # l'interruptor, apagat: l'acció no hi és
    expect(page.get_by_role("link", name=LINK)).to_have_count(0)

    Setting.objects.filter(key=manual_corrections.SWITCH).update(initial_value=True)
    page.goto(url)
    page.get_by_role("link", name=LINK).click()
    expect(page.get_by_role("heading", name="Anul·la un pagament a mà")).to_be_visible()
    review("anulla-pagament-a-ma")

    page.get_by_role("button", name="Sí, anul·la el pagament").click()  # sense motiu
    expect(page.get_by_role("alert")).to_contain_text("Cal un motiu per anul·lar el pagament.")
    review("anulla-pagament-a-ma-sense-motiu")
    page.get_by_label("Motiu").fill(REASON)
    page.get_by_role("button", name="Sí, anul·la el pagament").click()

    expect(page.locator(".avis[role=status]")).to_contain_text("Pagament anul·lat")
    expect(page.get_by_role("link", name=LINK)).to_have_count(0)
    review("pagaments-despres-anullacio")
    charge.refresh_from_db()
    assert charge.status == Charge.Status.PENDING
    assert Movement.objects.filter(kind=Movement.Kind.REVERSAL, reason=REASON).count() == 1
    assert Receipt.objects.get(attempt__charge=charge).cancellation is not None
