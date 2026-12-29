"""Justificació d'un ajut al navegador (T-M09A-10c; AJ7 i AJ12): el tresorer genera el paquet, en
veu les excloses i l'envia. Pantalles a 1280, 390 i 320 px. Dades i fitxers inventats."""

import datetime

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Charge, Department, Person
from apps.expenses import documents
from apps.expenses import retention as expenses_retention
from apps.expenses.models import Expense, Supplier
from apps.grants import income, justification, package, retention
from apps.grants.models import GrantApplication, GrantCall
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_package_10a import linked
from apps.grants.tests.test_resolution import resolution
from apps.payments import retention as payments_retention
from apps.treasury import services as treasury
from apps.treasury.models import TreasuryAccount

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def pdf(text):
    return SimpleUploadedFile("document.pdf", f"%PDF-1.7\n%{text}\n".encode())


def test_the_treasurer_generates_and_sends_the_package(page, live_server, transactional_db, review):
    treasurer = make_admin("tresorer.prova", "treasurer")
    call = GrantCall.objects.create(body="Diputació Inventada", name="Medi marí",
                                    created_by=treasurer)  # fmt: skip
    application = GrantApplication.objects.create(
        call=call, responsible=treasurer.person, department=Department.objects.get(name="General"),
        created_by=treasurer, status="granted", submitted_on=datetime.date(2027, 2, 1),
        submission_ref="RE-1", amount_requested_cents=100000, amount_granted_cents=80000,
    )  # fmt: skip
    complete = expense(treasurer, amount=50000, number="F-1")
    for document in (documents.Document.INVOICE, documents.Document.PAYMENT_PROOF):
        documents.attach(complete, document, pdf(document), by=treasurer)
        documents.attach_masked_copy(complete, document, pdf(f"tapada {document}"), by=treasurer)
    without = expense(treasurer, amount=6500, number="F-2")
    for item, amount in ((complete, 50000), (without, 6500)):
        justification.link_expense(application, item, amount, by=treasurer)
    login_admin(page, live_server.url, treasurer.login)

    url = reverse("administration:grant_justification", args=[application.pk])
    page.goto(f"{live_server.url}{url}")
    expect(page.get_by_role("heading", name="Justificació de l'ajut")).to_be_visible()
    page.get_by_role("button", name="Genera el paquet").click()
    expect(page.get_by_text("Paquet generat.")).to_be_visible()
    expect(page.get_by_text(f"Despesa núm. {without.pk}: Sense factura")).to_be_visible()
    expect(page.get_by_text("de 800,00 € concedits (62,5 %)")).to_be_visible()  # L-M09A-03
    review("justificacio-paquet")
    # ENC-117 (MAN-68): una despesa del paquet ha canviat: no s'envia.
    link = application.expense_links.get(expense=complete)
    justification.unlink_expense(link, by=treasurer)
    justification.link_expense(application, complete, 40000, by=treasurer)
    send = page.get_by_role("button", name="Envia'l i marca l'ajut com a justificat")
    send.click()
    expect(page.get_by_role("alert")).to_contain_text(
        f"Despesa núm. {complete.pk} (l'import imputat ha canviat)."
    )
    # MAN-77: ja no s'ofereix descarregar-lo ni enviar-lo, i el servidor tampoc no el dona.
    expect(page.get_by_text("Aquest paquet ja no és vàlid i no es pot descarregar")).to_be_visible()
    expect(page.get_by_role("link", name="Descarrega el ZIP")).to_have_count(0)
    expect(send).to_have_count(0)
    old = reverse("administration:private_file", args=[application.packages.get().file_id])
    assert page.request.get(f"{live_server.url}{old}").status == 404
    review("justificacio-ha-canviat")
    page.get_by_role("button", name="Genera el paquet").click()
    expect(page.get_by_text("de 800,00 € concedits (50,0 %)")).to_be_visible()
    expect(page.get_by_role("link", name="Descarrega el ZIP")).to_have_count(1)
    review("justificacio-de-nou")
    send.click()  # només el paquet nou
    expect(page.get_by_text("Versió 1 enviada.")).to_be_visible()
    review("justificacio-enviada")
    application.refresh_from_db()
    assert application.status == "justified"

    page.goto(f"{live_server.url}/gestio/avisos/")  # ENC-035 (b): l'avís del paquet, a la safata
    notice = page.locator("details.apoderado-avis").filter(
        has_text="Hi ha despeses fora d'un paquet de justificació"
    )
    notice.locator("summary").click()
    expect(notice).to_contain_text("Despeses que n'han quedat fora: 1.")
    review("safata-paquet")
    notice.locator("a").click()
    expect(page).to_have_url(f"{live_server.url}{url}")


def test_the_amount_of_an_expense_stays_above_what_the_grant_has(
    page, live_server, transactional_db, review
):
    """MAN-82: corregir l'import per sota del que té imputat diu quin ajut ho impedeix."""
    treasurer = make_admin("tresorer.prova", "treasurer")
    call = GrantCall.objects.create(body="Diputació Inventada", name="Medi marí",
                                    created_by=treasurer)  # fmt: skip
    application = GrantApplication.objects.create(
        call=call, responsible=treasurer.person, department=Department.objects.get(name="General"),
        created_by=treasurer, status="granted", submitted_on=datetime.date(2027, 2, 1),
        submission_ref="RE-1", amount_requested_cents=100000, amount_granted_cents=80000,
    )  # fmt: skip
    item = expense(treasurer, amount=50000, invoice_date=datetime.date(2026, 5, 10))
    justification.link_expense(application, item, 40000, by=treasurer)
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:expense_edit", args=[item.pk]))
    page.locator("#id_amount").fill("300,00")
    page.locator("main form button[type=submit]").click()
    expect(page.locator("main")).to_contain_text(
        f"«Medi marí» (Diputació Inventada), sol·licitud núm. {application.pk}"
    )
    review("despesa-import-imputat")
    item.refresh_from_db()
    assert item.amount_cents == 50000


def test_an_empty_package_asks_for_a_confirmation(page, live_server, transactional_db, review):
    """ENC-037 (MAN-49): l'avís i la casella, abans de generar-lo i abans d'enviar-lo."""
    treasurer = make_admin("tresorer.prova", "treasurer")
    call = GrantCall.objects.create(body="Diputació Inventada", name="Medi marí",
                                    created_by=treasurer)  # fmt: skip
    application = GrantApplication.objects.create(
        call=call, responsible=treasurer.person, department=Department.objects.get(name="General"),
        created_by=treasurer, status="granted", submitted_on=datetime.date(2027, 2, 1),
        submission_ref="RE-1", amount_requested_cents=100000,
    )  # fmt: skip
    login_admin(page, live_server.url, treasurer.login)
    page.goto(
        f"{live_server.url}{reverse('administration:grant_justification', args=[application.pk])}"
    )
    generate = page.get_by_role("button", name="Genera el paquet")
    review("justificacio-buida-genera")
    generate.click()  # sense la casella, el navegador no l'envia
    expect(page.get_by_text("Encara no s'ha generat cap paquet.")).to_be_visible()
    page.get_by_label("Vull generar el paquet sense cap despesa").check()
    generate.click()
    expect(page.get_by_text("Paquet generat.")).to_be_visible()
    review("justificacio-buida-envia")
    page.get_by_label("Vull enviar-lo sense cap despesa").check()
    page.get_by_role("button", name="Envia'l i marca l'ajut com a justificat").click()
    expect(page.get_by_text("Versió 1 enviada.")).to_be_visible()


def test_a_destroyed_document_says_so_instead_of_failing(
    page, live_server, transactional_db, review, settings
):
    """P-1211 A (decisió 131): passat el termini legal, la despesa i la justificació conserven
    l'import, la data i el número, i on hi havia el document hi diu «Document destruït». També la
    resolució d'un ajut amb ingressos i el comprovant d'un pagament a mà (P-1264 A, 133)."""
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True
    treasurer = make_admin("tresorer.prova", "treasurer")
    call = GrantCall.objects.create(body="Diputació Inventada", name="Medi marí",
                                    created_by=treasurer)  # fmt: skip
    application = GrantApplication.objects.create(
        call=call, responsible=treasurer.person, department=Department.objects.get(name="General"),
        created_by=treasurer, status="granted", submitted_on=datetime.date(2027, 2, 1),
        submission_ref="RE-1", amount_requested_cents=100000, amount_granted_cents=80000,
        resolved_on=datetime.date(2026, 6, 1), resolution_file=resolution(treasurer.person),
    )  # fmt: skip
    account = TreasuryAccount.objects.get(name="Banc principal")
    income.record_grant_income(application, amount_cents=80000, account=account,
                               value_date=datetime.date(2026, 12, 1), by=treasurer)  # fmt: skip
    charge = Charge.objects.create(
        person=Person.objects.create(first_name="Pau", last_name="Prova", origin="in_person"),
        kind=Charge.Kind.CARD, concept="Carnet inventat", amount_cents=1500,
        department=application.department,
    )  # fmt: skip
    treasury.record_manual_payment(charge, account=account, reason="En efectiu", by=treasurer,
                                   proof=pdf("rebut"))  # fmt: skip
    anna = Supplier.objects.create(name="Anna Prova Inventada", tax_id="00000000T")
    item = linked(application, treasurer, 50000, "F-1", supplier=anna)
    package.build_package(application, treasurer)
    Expense.objects.update(status="annulled")
    GrantApplication.objects.update(status="closed")
    later = datetime.date(2040, 1, 1)
    assert expenses_retention.destroy_expired(today=later) == 1
    assert expenses_retention.destroy_documents(today=later) == 4
    assert retention.destroy_expired_packages(today=later) == 1
    assert expenses_retention.destroy_income_documents(today=later) == 1
    assert payments_retention.destroy_proofs(today=later) == 1
    login_admin(page, live_server.url, treasurer.login)

    page.goto(live_server.url + reverse("administration:expense_documents", args=[item.pk]))
    expect(page.get_by_text("Document destruït")).to_have_count(2)
    expect(page.get_by_text(anna.reference)).to_be_visible()
    expect(page.get_by_text("500,00 €")).to_be_visible()
    expect(page.get_by_role("link", name="Obre el document")).to_have_count(0)
    review("document-destruit-despesa")

    page.goto(live_server.url + reverse("administration:grant_justification",
                                        args=[application.pk]))  # fmt: skip
    expect(page.get_by_text("Document destruït")).to_be_visible()
    expect(page.get_by_role("link", name="Descarrega el ZIP")).to_have_count(0)
    review("document-destruit-justificacio")

    page.goto(live_server.url + reverse("administration:grant_application", args=[application.pk]))
    expect(page.get_by_text("Document destruït")).to_have_count(2)  # la resolució i la despesa
    expect(page.get_by_role("link", name="Descarrega la resolució")).to_have_count(0)
    review("document-destruit-ajut")

    page.goto(live_server.url + reverse("administration:treasury_movements"))
    expect(page.get_by_text("Document destruït")).to_be_visible()
    expect(page.get_by_role("link", name="Comprovant")).to_have_count(0)
    review("document-destruit-moviments")
