"""ENC-118 al navegador (decisió 133; RN-M05b-04). MAN-64: amb un import cobrat que no és el del
càrrec, el soci ho llegeix i el tresorer sap què ha de fer abans de «Fallit». P-1266: un pagament a
mà deixa abandonada la transferència anunciada només si l'extracte no la porta. P-1267: el text del
correu nou es veu a «Ajustos». Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import audit
from apps.core.models import Charge, OutgoingEmail, Setting
from apps.payments import attempts
from apps.payments.models import PaymentAttempt, ReviewCode
from apps.payments.tests.test_under_review_enc102 import review as to_review
from apps.treasury import reconciliation
from apps.treasury.tests.test_reconciliation import lines, ref

from .conftest import login_admin, make_admin
from .test_pas_a_simpatitzant_073 import login_personal

pytestmark = pytest.mark.e2e
TEXT = (
    "Hem rebut un import diferent del que tocava. El tresorer ho està revisant. No tornis a "
    "pagar: t'avisarem."
)


def test_another_amount_and_an_announced_transfer(page, live_server, builder, texts, review):
    _member, account, change = builder.supplement_case(
        "Oriol", "Serrà Inventat", "import.diferent@example.org"
    )
    treasurer = make_admin("tresoreria.imports", "treasurer")
    charge, main = change.supplement_fee.charge, page.locator("main")
    attempt = to_review(charge)
    attempt.review_code = ReviewCode.AMOUNT
    attempt.save(update_fields=["review_code"])
    pay = live_server.url + reverse("payments:charge", args=[charge.pk])

    def switch(login, who):
        page.context.clear_cookies()
        login(page, live_server.url, who)

    def record():
        page.get_by_label("Compte on entra").select_option(label="Caixa")
        page.get_by_label("Motiu").fill("Efectiu a la seu (inventat).")
        page.get_by_role("button", name="Revisa el pagament").click()
        page.get_by_role("button", name="Sí, registra el pagament").click()

    login_personal(page, live_server.url, account)
    page.goto(live_server.url + reverse("core:home"))
    expect(main).to_contain_text(TEXT)
    review("1-inici-import-diferent")
    page.goto(pay)
    expect(main).to_contain_text(TEXT)
    review("2-pagament-import-diferent")

    switch(login_admin, treasurer.login)
    page.goto(live_server.url + reverse("administration:payments_review_close", args=[attempt.pk]))
    expect(main).to_contain_text("torna o apunta aquests diners")
    expect(main.get_by_role("link", name="Altres ingressos")).to_be_visible()
    expect(page.get_by_role("button", name="Marca com a pagat")).to_have_count(0)
    review("3-tancar-import-diferent")
    page.get_by_label("Nota").fill("Tornats des del tauler del proveïdor (inventat).")
    page.get_by_role("button", name="Marca com a fallit").click()
    expect(page).to_have_url(live_server.url + reverse("administration:payments_list"))
    email = OutgoingEmail.objects.get(template="torna-a-pagar")
    assert "va arribar amb un import diferent" in email.body_text

    key = Setting.objects.get(key__endswith=".torna-a-pagar-altre-import").key
    switch(login_admin, texts.login)
    page.goto(
        live_server.url + reverse("administration:setting_detail", args=["texts-payments", key])
    )
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.get_by_role("region", name="Vista prèvia amb dades inventades")).to_contain_text(
        "va arribar amb un import diferent del que tocava"
    )
    review("4-text-del-correu")

    switch(login_personal, account)
    page.goto(live_server.url + reverse("core:home"))
    expect(main).to_contain_text("Ja pots tornar a pagar")
    expect(main).to_contain_text("paga el suplement")
    review("5-inici-ja-es-pot-pagar")

    page.goto(pay)
    expect(main).to_contain_text("va arribar amb un import diferent del que tocava")
    expect(main).not_to_contain_text("no s'ha cobrat")
    review("8-pagament-ja-es-pot-pagar")

    # El soci anuncia una transferència i acaba pagant en efectiu.
    waiting = attempts.create_attempt(charge, "transfer")
    attempts.transition(waiting, PaymentAttempt.Status.IN_PROGRESS, by=audit.system("proves"))
    (line,) = lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)}"))
    # Un altre tresorer: el codi TOTP d'abans no es pot tornar a fer servir en 30 segons.
    switch(login_admin, make_admin("caixa.imports", "treasurer").login)
    page.goto(live_server.url + reverse("administration:treasury_manual_payment", args=[charge.pk]))
    expect(main).to_contain_text("Qui paga ha anunciat una transferència")
    review("6-pagament-a-ma-amb-transferencia")
    record()
    expect(main).to_contain_text("El banc ja porta una transferència d'aquest càrrec")
    review("7-el-banc-ja-porta-la-transferencia")
    waiting.refresh_from_db()
    assert waiting.status == PaymentAttempt.Status.IN_PROGRESS

    # Descarta la línia a «Conciliació»: ja no pot ser d'aquest càrrec.
    reconciliation.exclude(line, reason="Es torna (inventat).", by=treasurer)
    record()
    expect(page.get_by_text("Pagament registrat").first).to_be_visible()
    waiting.refresh_from_db()
    charge.refresh_from_db()
    assert waiting.status == PaymentAttempt.Status.ABANDONED
    assert charge.status == Charge.Status.PAID
