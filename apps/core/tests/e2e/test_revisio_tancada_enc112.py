"""ENC-112 al navegador (decisió 132; RN-M05b-04): un pagament «a revisar» que el tresorer tanca.
L'inici no demana pagar un suplement que es revisa i, quan es tanca com a «fallit», el soci en té
l'avís; i «Pagat» no es pot triar si el banc ja porta la transferència que el soci havia anunciat.
Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import audit
from apps.payments import attempts, reviews
from apps.payments.models import PaymentAttempt
from apps.payments.tests.test_under_review_enc102 import DONT_PAY
from apps.payments.tests.test_under_review_enc102 import review as to_review
from apps.treasury.tests.test_reconciliation import lines, ref

from .conftest import login_admin, make_admin
from .test_pas_a_simpatitzant_073 import login_personal

pytestmark = pytest.mark.e2e


def test_a_closed_review_reaches_the_member_and_the_treasurer_is_warned(
    page, live_server, builder, review
):
    _member, account, change = builder.supplement_case(
        "Oriol", "Serrà Inventat", "suplement.revisat@example.org"
    )
    treasurer = make_admin("tresoreria.revisio", "treasurer")
    charge = change.supplement_fee.charge
    first = to_review(charge)
    login_personal(page, live_server.url, account)
    page.goto(live_server.url + reverse("core:home"))
    main = page.locator("main")
    expect(main).to_contain_text(DONT_PAY)
    expect(main).not_to_contain_text("paga el suplement")
    expect(main.get_by_role("link", name="Paga ara")).to_have_count(0)
    review("1-inici-suplement-a-revisar")

    reviews.close(first, outcome="failed", note="No consta (inventat).", by=treasurer)
    page.reload()
    expect(main).to_contain_text("Ja pots tornar a pagar")
    expect(main).to_contain_text("paga el suplement")
    review("2-inici-ja-es-pot-pagar")

    # El soci anuncia una transferència, el banc la porta i una targeta queda «a revisar».
    second = to_review(charge)
    waiting = attempts.create_attempt(charge, "transfer")
    attempts.transition(waiting, PaymentAttempt.Status.IN_PROGRESS, by=audit.system("proves"))
    lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)}"))
    page.context.clear_cookies()
    login_admin(page, live_server.url, treasurer.login)
    url = reverse("administration:payments_review_close", args=[second.pk])
    page.goto(live_server.url + url)
    page.get_by_label("Nota").fill("Consta cobrada al proveïdor (inventat).")
    page.get_by_role("button", name="Marca com a pagat").click()
    expect(
        page.get_by_text("El banc ja porta una transferència d'aquest càrrec").first
    ).to_be_visible()
    review("3-el-banc-ja-porta-la-transferencia")
    second.refresh_from_db()
    assert second.status == PaymentAttempt.Status.TO_REVIEW
