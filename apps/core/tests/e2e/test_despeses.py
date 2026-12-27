"""Despeses al navegador (T-M09-06, part sense fitxer, i T-M09-15; MG1 i MG2): el tresorer registra
una despesa des del mòbil i la veu a «Despeses sense factura». Pantalles a 1280, 390 i 320 px.
Només dades inventades."""

import datetime
import re
import struct
import zlib

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.expenses.models import Expense, Supplier

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def _png(width, height):
    """Un PNG inventat (blanc amb una franja verda), sense Pillow, que no és dependència."""

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    green, white = bytes((11, 93, 75)), bytes((255, 255, 255))
    rows = b"".join(bytes(1) + (green if 24 <= y < 80 else white) * width for y in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    signature = bytes((137, 80, 78, 71, 13, 10, 26, 10))
    idat = chunk(b"IDAT", zlib.compress(rows))
    return signature + chunk(b"IHDR", header) + idat + chunk(b"IEND", b"")


def test_the_treasurer_records_an_expense(page, live_server, transactional_db, review):
    Supplier.objects.create(name="Nàutica Inventada SL")
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:expense_new')}")
    expect(page.get_by_role("heading", name="Registra una despesa")).to_be_visible()
    page.get_by_role("button", name="Registra la despesa").click()
    expect(page.get_by_text("Aquest camp és obligatori.").first).to_be_visible()
    review("despesa-nova-errors")

    # Formulari net: la captura «despesa-nova» no ha de dur els errors del primer intent.
    page.goto(f"{live_server.url}{reverse('administration:expense_new')}")
    page.get_by_label("Proveïdor").select_option(label="Nàutica Inventada SL")
    page.get_by_label("Número de factura").fill("F-2027-1")
    page.get_by_label("Data de la factura").fill("2026-06-10")
    page.get_by_label("Categoria").select_option(label="Embarcació")
    page.get_by_label("Descripció").fill("Sortida a les Medes")
    page.get_by_label("Import (€)").fill("250,50")
    page.get_by_label("Departament").select_option(label="General")
    review("despesa-nova")
    page.get_by_label("Data de la factura").fill("9999-12-31")  # ENC-080: l'any mal escrit
    page.get_by_role("button", name="Registra la despesa").click()
    expect(page.get_by_text("La data de la factura no pot ser futura.").first).to_be_visible()
    review("despesa-nova-data-futura")
    page.get_by_label("Data de la factura").fill("2026-06-10")
    page.get_by_role("button", name="Registra la despesa").click()

    expect(page.get_by_role("heading", name="Despeses sense factura")).to_be_visible()
    expect(page.get_by_text("Despesa registrada")).to_be_visible()
    expect(
        page.get_by_role("table", name="1 despesa sense factura, la més antiga primer")
    ).to_contain_text("Sortida a les Medes")
    review("despeses-sense-factura")
    assert Expense.objects.get().amount_cents == 25050


def test_the_treasurer_attaches_and_marks_the_invoice(
    page, live_server, transactional_db, review, tmp_path
):
    """T-M09-04b i T-M09-15: adjuntar la factura i marcar-la il·legible (fitxer inventat)."""
    from apps.expenses import services
    from apps.expenses.tests.test_expenses import data

    treasurer = make_admin("tresorer.prova", "treasurer")
    expense = services.record_expense(
        by=treasurer, **data(Supplier.objects.create(name="Nàutica Inventada SL"))
    )
    invoice = tmp_path / "factura.pdf"
    invoice.write_bytes(b"%PDF-1.7\n%factura inventada\n")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:expense_documents', args=[expense.pk])}")
    expect(page.get_by_role("heading", name="Documents de la despesa")).to_be_visible()
    review("despesa-documents")
    # T-DX-116 (RN-M09-25): la vista prèvia és només al navegador, amb un URL blob: en memòria.
    photo = tmp_path / "factura.png"
    photo.write_bytes(_png(480, 300))
    field = page.get_by_label("Fitxer (PDF, JPG o PNG)").first
    field.set_input_files(photo)
    preview = page.get_by_role("img", name="Vista prèvia del fitxer triat")
    expect(preview).to_be_visible()
    assert preview.get_attribute("src").startswith("blob:")
    review("despesa-documents-vista-previa")
    field.set_input_files(invoice)
    expect(preview).to_have_count(0)
    expect(page.locator("iframe.zm-vista").first).to_have_attribute("src", re.compile("^blob:"))
    page.get_by_role("button", name="Desa el document").first.click()
    expect(page.get_by_text("Document desat")).to_be_visible()
    review("despesa-documents-factura")

    page.get_by_label("Motiu, si no es llegeix").first.fill("No es llegeix l'import")
    page.get_by_role("button", name="Marca'l com a il·legible").first.click()
    expect(page.get_by_text("Il·legible: cal pujar-lo de nou")).to_be_visible()
    page.goto(f"{live_server.url}{reverse('administration:expenses_without_invoice')}")
    expect(page.get_by_text("Factura il·legible")).to_be_visible()
    review("despeses-sense-factura-illegible")


def test_the_treasurer_manages_suppliers_and_categories(
    page, live_server, transactional_db, review
):
    """ENC-009 (a), D-09: en una instal·lació nova no hi ha cap proveïdor; el tresorer en crea un,
    el corregeix i el desactiva, i crea una categoria (MG14)."""
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:expense_catalogues')}")
    expect(page.get_by_role("heading", name="Proveïdors i categories")).to_be_visible()
    expect(page.get_by_text("Encara no hi ha cap proveïdor.")).to_be_visible()
    page.get_by_label("Nom").first.fill("Nàutica Inventada SL")
    page.get_by_role("button", name="Crea el proveïdor").click()
    expect(page.get_by_text("Desat.")).to_be_visible()
    page.get_by_label("Nom").last.fill("Lloguer de sala")
    page.get_by_role("button", name="Crea la categoria").click()
    expect(page.get_by_role("table", name="8 categories")).to_contain_text("Lloguer de sala")
    # Des de dalt: amb la pàgina a «#categories», la capçalera fixa de la primera taula la tapa.
    page.goto(f"{live_server.url}{reverse('administration:expense_catalogues')}")
    review("proveidors-i-categories")

    page.get_by_role("link", name=re.compile(r"^Corregeix\W+Nàutica")).click()
    expect(page.get_by_role("heading", name="Corregeix «Nàutica Inventada SL»")).to_be_visible()
    page.get_by_label("NIF o CIF").fill("B00000000")
    review("proveidor-corregeix")
    page.get_by_role("button", name="Desa els canvis").click()
    page.get_by_role("button", name=re.compile(r"^Desactiva\W+Nàutica")).click()
    expect(page.get_by_role("table", name="1 proveïdor")).to_contain_text("Inactiu")
    supplier = Supplier.objects.get()
    assert (supplier.tax_id, supplier.active) == ("B00000000", False)

    # Passat el termini legal, la fitxa d'una persona és una referència i ja no es corregeix.
    ref = supplier.reference
    Supplier.objects.filter(pk=supplier.pk).update(name=ref, tax_id=ref)
    page.goto(f"{live_server.url}{reverse('administration:expense_catalogues')}")
    expect(page.get_by_text("Dades destruïdes")).to_be_visible()
    expect(page.get_by_role("link", name=re.compile(rf"^Corregeix\W+{ref}"))).to_have_count(0)
    review("proveidor-dades-destruides")


def test_the_treasurer_pays_and_annuls_an_expense(page, live_server, transactional_db, review):
    """ENC-009 (a2), D-07 i D-08: des de «Despeses», el tresorer obre la fitxa, la paga (moviment a
    la tresoreria) i l'anul·la amb motiu (contramoviment). Dades inventades."""
    from apps.expenses import services
    from apps.expenses.tests.test_expenses import data
    from apps.treasury.models import Movement

    treasurer = make_admin("tresorer.prova", "treasurer")
    expense = services.record_expense(
        by=treasurer, **data(Supplier.objects.create(name="Nàutica Inventada SL"))
    )
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:expenses')}")
    expect(page.get_by_role("table", name="1 despesa, la més recent primer")).to_contain_text(
        "Per pagar"
    )
    review("despeses")
    page.get_by_role("link", name="Sortida a les Medes").click()
    expect(page.get_by_role("heading", name="Paga la despesa")).to_be_visible()
    review("despesa-fitxa")
    page.get_by_label("Compte des d'on es paga").select_option(label="Banc principal")
    page.get_by_label("Data de valor").fill("2026-10-20")
    page.get_by_role("button", name="Paga la despesa").click()
    expect(page.get_by_text("Despesa pagada.")).to_be_visible()

    page.get_by_label("Motiu").fill("Factura duplicada")
    review("despesa-pagada")
    page.get_by_role("button", name="Anul·la la despesa").click()
    expect(page.get_by_text("Despesa anul·lada.")).to_be_visible()
    new = page.get_by_role("link", name="Registra'n una de nova amb aquestes dades")
    expect(new).to_be_visible()
    assert Expense.objects.get(pk=expense.pk).status == "annulled"
    assert Movement.objects.filter(reverses__isnull=False).count() == 1


def test_the_treasurer_records_a_sponsorship(page, live_server, transactional_db, review):
    """ENC-009 (b), D-21: «Altres ingressos». El tresorer registra un patrocini i el veu a la
    llista amb el moviment a la tresoreria. És per a una sortida: compta al seu marge (ENC-088;
    RN-M09-03). Dades inventades."""
    from apps.activities.models import Activity
    from apps.activities.tests.helpers import an_outing
    from apps.expenses.models import OtherIncome

    outing = an_outing(make_admin("cursos.prova", "courses_manager"), title="Sortida inventada")
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.OPEN)
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:other_income')}")
    expect(page.get_by_role("heading", name="Altres ingressos")).to_be_visible()
    page.get_by_label("Tipus").select_option(label="Patrocini")
    page.get_by_label("Qui el paga").fill("Nàutica Inventada SL")
    page.get_by_label("Import (€)").fill("1200,50")
    page.get_by_label("Compte on entra").select_option(label="Banc principal")
    page.get_by_label("Data de valor").fill("2026-10-20")
    page.get_by_label("Departament").select_option(label="General")
    label = f"Sortida inventada ({outing.starts_on:%d/%m/%Y})"
    page.get_by_label("Activitat, si és per a una").select_option(label=label)
    review("altres-ingressos-formulari")
    page.get_by_role("button", name="Registra l'ingrés").dblclick()  # ENC-032: un sol ingrés

    expect(page.get_by_text("Ingrés registrat")).to_be_visible()
    expect(page.get_by_role("table", name="1 ingrés, el més recent primer")).to_contain_text(
        "Nàutica Inventada SL"
    )
    expect(page.get_by_role("table")).to_contain_text(label)
    review("altres-ingressos")
    record = OtherIncome.objects.get()
    assert (record.amount_cents, record.activity) == (120050, outing)
    page.goto(f"{live_server.url}{reverse('administration:activity_margin', args=[outing.pk])}")
    income = page.locator("dl > div", has_text="Altres ingressos directes")
    expect(income).to_contain_text("1.200,50")
    review("marge-amb-patrocini")


def test_the_treasurer_allocates_an_expense(page, live_server, transactional_db, review):
    """ENC-009 (c), D-16: des de la fitxa d'una despesa, el tresorer tria dues sortides i el
    criteri, el sistema proposa els imports per participants i ell els desa. Dades inventades."""
    from apps.expenses import services
    from apps.expenses.models import ExpenseAllocation
    from apps.expenses.tests.test_allocation import outing
    from apps.expenses.tests.test_expenses import data

    treasurer = make_admin("tresorer.prova", "treasurer")
    manager = make_admin("cursos.prova", "courses_manager")
    first, second = outing(manager, 12, present=10), outing(manager, 20, present=15)
    expense = services.record_expense(
        by=treasurer,
        **data(Supplier.objects.create(name="Nàutica Inventada SL"), amount_cents=50000),
    )
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:expense', args=[expense.pk])}")
    page.get_by_role("link", name="Reparteix entre activitats").click()
    expect(page.get_by_role("heading", name="Reparteix entre activitats")).to_be_visible()
    for activity in (first, second):
        page.locator(f'input[name="activitats"][value="{activity.pk}"]').check()
    page.get_by_label("Per participants").check()
    page.get_by_role("button", name="Proposa els imports").click()
    expect(page.get_by_role("heading", name="2. Imports")).to_be_visible()
    review("repartiment-proposta")
    page.get_by_role("button", name="Desa el repartiment").click()

    expect(page.get_by_text("Repartiment desat.")).to_be_visible()
    review("despesa-repartida")
    assert sorted(ExpenseAllocation.objects.values_list("amount_cents", flat=True)) == [
        20000,
        30000,
    ]


def test_a_late_invoice_goes_to_a_closed_activity(page, live_server, transactional_db, review):
    """ENC-096 (L-M09-02): una factura i un patrocini que arriben tard, a una sortida ja tancada,
    amb l'avís i la casella; el marge congelat no canvia. Dades inventades."""
    from apps.expenses import services
    from apps.expenses.models import ExpenseAllocation, OtherIncome
    from apps.expenses.tests.test_allocation import outing
    from apps.expenses.tests.test_expenses import data
    from apps.margins import closing

    treasurer = make_admin("tresorer.prova", "treasurer")
    manager = make_admin("cursos.prova", "courses_manager")
    outing(manager, 2, present=2)
    closed = outing(manager, 3, present=3)
    closing.close_activity(closed, by=treasurer)
    supplier = Supplier.objects.create(name="Nàutica Inventada SL")
    expense = services.record_expense(by=treasurer, **data(supplier, amount_cents=30000))
    login_admin(page, live_server.url, treasurer.login)
    label = f"{closed.title} ({closed.starts_on:%d/%m/%Y}, tancada)"
    warning = page.get_by_text("El marge tancat no canvia: l'import sortirà com a ajust posterior.")

    page.goto(f"{live_server.url}{reverse('administration:expense_allocate', args=[expense.pk])}")
    page.get_by_text("La factura és d'una activitat ja tancada").click()
    page.get_by_label(label).check()
    page.get_by_label("A parts iguals").check()
    review("factura-tardana-activitat")
    page.get_by_role("button", name="Proposa els imports").click()
    expect(warning).to_be_visible()
    review("factura-tardana-imports")
    page.get_by_role("button", name="Desa el repartiment").click()
    expect(page.get_by_role("alert")).to_contain_text("Marca la casella per confirmar")
    review("factura-tardana-sense-casella")
    assert not ExpenseAllocation.objects.exists()
    page.get_by_label("Ho he comprovat").check()
    page.get_by_role("button", name="Desa el repartiment").click()
    expect(page.get_by_text("Repartiment desat.")).to_be_visible()

    page.goto(f"{live_server.url}{reverse('administration:other_income')}")
    page.get_by_label("Tipus").select_option(label="Patrocini")
    page.get_by_label("Qui el paga").fill("Empresa Inventada")
    page.get_by_label("Import (€)").fill("50,00")
    page.get_by_label("Compte on entra").select_option(label="Banc principal")
    page.get_by_label("Departament").select_option(label="General")
    page.get_by_text("L'ingrés és d'una activitat ja tancada").click()
    page.get_by_label("Activitat ja tancada", exact=True).select_option(label=label)
    expect(warning).to_be_visible()
    page.get_by_label("Ho he comprovat").check()
    review("ingres-tarda")
    page.get_by_role("button", name="Registra l'ingrés").click()
    expect(page.get_by_text("Ingrés registrat")).to_be_visible()
    assert OtherIncome.objects.get().activity == closed

    page.goto(f"{live_server.url}{reverse('administration:activity_margin', args=[closed.pk])}")
    adjustments = page.locator("dl > div", has_text="Ajustos posteriors")
    expect(adjustments).to_contain_text("-250,00")
    review("marge-amb-ajust")


def test_the_treasurer_reads_the_department_report(page, live_server, transactional_db, review):
    """ENC-009 (d), D-23: l'informe per departament amb un patrocini i el botó del CSV. Amb un
    ajust posterior d'una sortida tancada al setembre (ENC-094). Dades inventades."""
    from apps.activities.models import Activity
    from apps.activities.tests.helpers import an_outing
    from apps.core.models import Department
    from apps.expenses import income
    from apps.margins.tests.test_reports_frozen import frozen
    from apps.treasury.models import TreasuryAccount

    treasurer = make_admin("tresorer.prova", "treasurer")
    outing = an_outing(make_admin("cursos.prova", "courses_manager"), title="Sortida inventada")
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.CLOSED)
    frozen(outing, 12000, treasurer, day=datetime.date(2026, 9, 20))
    for amount, activity in ((5000, None), (3000, outing)):
        income.record_other_income(
            kind="sponsorship",
            payer="Empresa Inventada",
            amount_cents=amount,
            account=TreasuryAccount.objects.get(name="Banc principal"),
            value_date=datetime.date(2026, 10, 21),
            department=Department.objects.get(name="General"),
            by=treasurer,
            activity=activity,
        )
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:margin_report')}")
    page.get_by_label("Departament").select_option(label="General")
    page.get_by_label("Des del").fill("2026-10-01")
    page.get_by_label("Fins al").fill("2026-10-31")
    page.get_by_role("button", name="Mostra l'informe").click()
    table = page.get_by_role("table", name="General: marges i totals")
    expect(table.get_by_role("row", name="Ajustos posteriors")).to_contain_text("30,00")
    expect(table.get_by_role("row", name="Total del departament")).to_contain_text("80,00")
    review("informe-departament")
    with page.expect_download() as download:
        page.get_by_role("link", name="Descarrega el CSV").click()
    assert download.value.suggested_filename.endswith(".csv")


def test_the_treasurer_records_volunteer_hours(page, live_server, transactional_db, review):
    """ENC-009 (e), D-22: hores de voluntariat per funció, sense noms ni euros. Dades
    inventades."""
    from apps.expenses.models import VolunteerHours

    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:volunteer_hours')}")
    page.get_by_label("Data").fill("2026-10-15")
    page.get_by_label("Hores").fill("3,5")
    page.get_by_label("Funció").fill("Patró de l'embarcació")
    page.get_by_label("Departament").select_option(label="General")
    review("voluntariat-formulari")
    page.get_by_role("button", name="Registra les hores").click()

    expect(page.get_by_text("Hores registrades.")).to_be_visible()
    expect(
        page.get_by_role("table", name="3,50 hores en total, les més recents primer")
    ).to_contain_text("Patró de l'embarcació")
    review("voluntariat")
    assert VolunteerHours.objects.count() == 1


def test_manual_invoices_stay_off_with_invoicing(page, live_server, transactional_db, review):
    """ENC-009 (f), D-46 i D-47: amb la facturació apagada (P-02, P-47), «Factura manual» i
    «Rectificatives» només en diuen l'avís."""
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:invoice_manual')}")
    expect(page.get_by_text("La facturació no està activada")).to_be_visible()
    expect(page.locator("main form")).to_have_count(0)
    review("factura-manual-apagada")
    page.get_by_role("link", name="Rectificatives de les devolucions").click()
    expect(page.get_by_text("La facturació no està activada")).to_be_visible()
    review("rectificatives-apagades")


def test_the_manual_invoice_form_when_invoicing_is_on(
    page, live_server, transactional_db, review, monkeypatch
):
    """ENC-009 (f), D-46: com es veurà el formulari quan s'encengui la facturació (servei fictici,
    P-293). Dades inventades."""
    from apps.invoicing import services
    from apps.invoicing.models import Invoice
    from apps.invoicing.providers.fake import FakeInvoicingProvider

    FakeInvoicingProvider.reset()
    monkeypatch.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:invoice_manual')}")
    page.get_by_label("Empresa o entitat").fill("Empresa Inventada SL")
    page.get_by_label("NIF o CIF").fill("B00000000")
    page.locator('input[name="form-0-description"]').fill("Patrocini de la sortida")
    page.locator('input[name="form-0-quantity"]').fill("1")
    page.locator('input[name="form-0-unit"]').fill("300,00")
    review("factura-manual")
    page.get_by_role("button", name="Emet la factura").dblclick()  # ENC-033: una sola factura
    expect(page.get_by_text("emesa (300,00 €)").first).to_be_visible()
    assert Invoice.objects.get().total_cents == 30000


def test_a_failed_rectification_says_so(page, live_server, transactional_db, review, monkeypatch):
    """ENC-033: si el servei de facturació falla, «Rectificatives» no diu «emesa». Dades
    inventades."""
    from apps.invoicing import services
    from apps.invoicing.models import Invoice
    from apps.invoicing.providers.fake import FakeInvoicingProvider
    from apps.invoicing.tests.test_invoices import deliver_last, pay
    from apps.invoicing.tests.test_rectifications import refund
    from apps.treasury.tests.test_record_income import record

    FakeInvoicingProvider.reset()
    monkeypatch.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
    payment = pay().payments.get()
    deliver_last()
    record(payment)
    refund(payment, 2000)
    FakeInvoicingProvider.fail_next = 1
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:invoice_rectifications')}")
    page.get_by_label("Motiu").fill("Baixa de la sortida")
    page.get_by_role("button", name="Emet la rectificativa").click()
    expect(page.get_by_text("la rectificativa queda «fallida»")).to_be_visible()
    expect(page.get_by_text("Cap devolució pendent de rectificativa.")).to_be_visible()
    review("rectificativa-fallida")
    assert Invoice.objects.get(series="R").status == Invoice.Status.FAILED


def test_a_refund_without_an_invoice_says_why(
    page, live_server, transactional_db, review, monkeypatch
):
    """ENC-085 (L-M09-08): cobrat abans d'activar la facturació i retornat després. Dades
    inventades."""
    from apps.invoicing import services
    from apps.invoicing.tests.test_invoices import deliver_last, pay
    from apps.invoicing.tests.test_rectifications import refund
    from apps.treasury.tests.test_record_income import record

    payment = pay().payments.get()
    deliver_last()
    record(payment)
    refund(payment, 2000)
    monkeypatch.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:invoice_rectifications')}")
    table = page.get_by_role("table", name="Devolucions sense rectificativa possible")
    expect(table).to_contain_text("El cobrament no té cap factura")
    review("rectificatives-sense-factura")


def test_the_treasurer_closes_a_failed_invoice_with_invoicing_off(
    page, live_server, transactional_db, review, monkeypatch
):
    """ENC-051 (P-1086 A, decisió 130): des de «Tancament de períodes», amb la facturació apagada,
    una factura fallida es tanca com a «no s'emetrà», amb motiu. Dades inventades."""
    from apps.invoicing import services
    from apps.invoicing.models import Invoice
    from apps.invoicing.providers.fake import FakeInvoicingProvider
    from apps.invoicing.tests.test_invoices import deliver_last, pay

    FakeInvoicingProvider.reset()
    with monkeypatch.context() as on:
        on.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
        for _ in range(2):
            pay()
            FakeInvoicingProvider.fail_next = 1
            deliver_last()
    first, second = Invoice.objects.order_by("pk")
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:margin_periods')}")
    page.get_by_role("main").get_by_role("link", name="Factures fallides").click()
    expect(page.get_by_role("heading", name="Factures fallides")).to_be_visible()
    row = page.get_by_role("row").filter(has=page.locator(f'input[value="{first.pk}"]'))
    row.get_by_label("Motiu (sense noms)").fill("El club ja no factura")
    review("factures-fallides")
    row.get_by_role("button", name="Tanca-la: no s'emetrà").click()
    expect(page.get_by_text(f"La factura núm. intern {first.pk} no s'emetrà.")).to_be_visible()
    review("factures-fallides-tancada")
    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.status, second.status) == ("abandoned", "failed")
