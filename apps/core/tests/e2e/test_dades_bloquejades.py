"""Dades bloquejades al navegador (T-M00-04; M13; CA-19.3, RN-91): el tresorer obre la llista, que
només mostra la referència, i consulta una persona escrivint el motiu només amb el teclat.
Pantalles a 1280, 390 i 320 px (clar i fosc).
"""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import audit, locked_data, privacy
from apps.core.models import AuditEntry, LockedIdentity, Person

from .conftest import login_admin, make_admin, menu_entry
from .test_meves_factures import invoice, pdf

pytestmark = pytest.mark.e2e


def test_treasurer_consults_blocked_data_with_a_reason(page, live_server, member, texts, review):
    Person.objects.filter(pk=member.person_id).update(
        id_document_type="dni", id_document_number="12345678Z"
    )
    privacy.anonymise_person(Person.objects.get(pk=member.person_id), by=texts)
    ref = Person.objects.get(pk=member.person_id).anonymous_ref
    treasurer = make_admin("tresoreria.prova", "treasurer")

    login_admin(page, live_server.url, treasurer.login)
    # T-DX-334: l'Inici ja no repeteix el menú: l'entrada és a la barra lateral.
    menu_entry(page, "Dades bloquejades").click()
    expect(page.get_by_role("heading", name="Dades bloquejades")).to_be_visible()
    expect(page.get_by_text("Prova Inventat")).to_have_count(0)
    review("llista")

    page.get_by_role("link", name=f"Consulta: {ref}").click()
    expect(page.get_by_text("12345678Z")).to_have_count(0)
    review("abans-del-motiu")

    page.get_by_label("Motiu de la consulta").focus()
    page.keyboard.type("Requeriment de la gestoria (prova inventada)")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.get_by_text("Consulta registrada.")).to_be_visible()
    expect(page.get_by_text("DNI 12345678Z")).to_be_visible()
    review("consultades")
    assert AuditEntry.objects.filter(action=locked_data.VIEWED).count() == 1


def test_treasurer_opens_the_invoice_pdf_with_the_reason(
    page, live_server, member, texts, review, page_checks
):
    """ENC-023 (P-1045 B, decisió 128): el PDF s'obre des de la consulta amb el motiu ja escrit, i
    cada obertura té la seva entrada al registre."""
    file = pdf(member.person, "F-2027-0001")
    invoice(member.person, "F-2027-0001", pdf_file=file)
    privacy.anonymise_person(Person.objects.get(pk=member.person_id), by=texts)
    locked = LockedIdentity.objects.get(person_id=member.person_id)
    login_admin(page, live_server.url, make_admin("tresoreria.prova", "treasurer").login)
    page.goto(f"{live_server.url}{reverse('administration:locked_data_detail', args=[locked.pk])}")
    page.get_by_label("Motiu de la consulta").fill("Requeriment de la gestoria (prova inventada)")
    page.get_by_role("button", name="Consulta les dades").click()
    open_pdf = page.get_by_role("button", name="Obre el PDF")
    expect(open_pdf).to_be_visible()
    review("factura-bloquejada")
    page_checks.expect_download(
        reverse("administration:locked_data_file", args=[locked.pk, file.pk])
    )
    with page.expect_download() as download:
        open_pdf.focus()
        page.keyboard.press("Enter")
    assert download.value.suggested_filename == "factura-F-2027-0001.pdf"
    entry = AuditEntry.objects.get(action=audit.Action.FILE_OPENED)
    assert entry.reason == "Requeriment de la gestoria (prova inventada)"
