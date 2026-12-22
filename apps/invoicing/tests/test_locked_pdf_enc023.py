"""ENC-023 (P-1045 B, decisió 128): el PDF d'una factura d'una persona esborrada l'obre només qui té
M13, amb motiu, des de «Dades bloquejades», i cada obertura queda al registre. Només dades
inventades."""

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.urls import reverse

from apps.activities.tests.helpers import a_member
from apps.core import files, locked_data, privacy
from apps.core.models import AuditEntry, LockedIdentity, PrivateFile, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.invoicing.tests.test_privacy_enc021 import enabled, invoiced  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db

REASON = "Inspecció de l'exercici 2026 (prova inventada)"
OPENED = files.audit.Action.FILE_OPENED


def stored(person, kind=PrivateFile.Kind.ISSUED_INVOICE):
    return files.store(
        b"%PDF-1.4 inventat", owner=person, kind=kind, content_type="application/pdf",
        download_name="inventat.pdf",
    )  # fmt: skip


@pytest.fixture
def blocked(make_admin):  # noqa: F811
    """La identitat bloquejada, el PDF de la seva factura i el d'una altra persona."""
    member, other = a_member().person, a_member().person
    mine, theirs = invoiced(member).pdf_file, invoiced(other).pdf_file
    privacy.anonymise_person(member, by=make_admin(Role.Code.ADMINISTRATOR))
    return LockedIdentity.objects.get(person=member), mine, theirs


def url_of(locked, file):
    return reverse("administration:locked_data_file", args=[locked.pk, file.pk])


@pytest.mark.parametrize("role", [Role.Code.TREASURER, Role.Code.ADMINISTRATOR])
def test_p_1045_m13_with_a_reason_opens_the_pdf_and_each_opening_is_audited(
    blocked, make_admin, role  # noqa: F811
):  # fmt: skip
    locked, pdf, _theirs = blocked
    account = make_admin(role)
    client = admin_client(account)
    page = client.post(
        reverse("administration:locked_data_detail", args=[locked.pk]), {"reason": REASON}
    )
    assert url_of(locked, pdf) in page.content.decode()
    for count in (1, 2):
        response = client.post(url_of(locked, pdf), {"reason": REASON})
        assert response.status_code == 200 and response.content.startswith(b"%PDF-")
        assert "attachment" in response["Content-Disposition"]
        assert "no-store" in response["Cache-Control"]
        assert AuditEntry.objects.filter(action=OPENED).count() == count
    entry = AuditEntry.objects.filter(action=OPENED).latest("pk")
    assert (entry.actor_account, entry.reason, entry.target_id) == (account, REASON, str(pdf.pk))
    assert entry.details == {"kind": pdf.kind, "ref": locked.person.anonymous_ref}


def test_p_1045_without_a_reason_nothing_is_opened(blocked, make_admin):  # noqa: F811
    locked, pdf, _theirs = blocked
    account = make_admin(Role.Code.TREASURER)
    client = admin_client(account)
    for data in ({}, {"reason": "   "}):
        response = client.post(url_of(locked, pdf), data)
        assert "Escriu el motiu de la consulta." in response.content.decode()
    assert client.get(url_of(locked, pdf)).status_code == 405
    with pytest.raises(ValidationError):
        locked_data.open_file(locked, pdf.pk, by=account, reason=" ")
    # La vista de fitxers de sempre (MG9, sense motiu) continua tancada.
    plain = reverse("administration:private_file", args=[pdf.pk])
    assert client.get(plain).status_code == 404
    assert not AuditEntry.objects.filter(action=OPENED).exists()


@pytest.mark.parametrize("role", [Role.Code.SECRETARY, Role.Code.PRESIDENT, Role.Code.BOARD])
def test_p_1045_without_m13_it_is_not_found(blocked, make_admin, role):  # noqa: F811
    locked, pdf, _theirs = blocked
    account = make_admin(role)
    assert admin_client(account).post(url_of(locked, pdf), {"reason": REASON}).status_code == 404
    with pytest.raises(PermissionDenied):
        locked_data.open_file(locked, pdf.pk, by=account, reason=REASON)
    assert not AuditEntry.objects.filter(action=OPENED).exists()


def test_p_1045_only_the_invoices_of_that_person(blocked, make_admin):  # noqa: F811
    """Ni la factura d'una altra persona ni un altre fitxer seu no surten per aquí."""
    locked, _pdf, theirs = blocked
    account = make_admin(Role.Code.TREASURER)
    proof = stored(locked.person, PrivateFile.Kind.EXPENSE_BANK_PROOF)
    for file in (theirs, proof):
        response = admin_client(account).post(url_of(locked, file), {"reason": REASON})
        assert response.status_code == 404
        with pytest.raises(Http404):
            locked_data.open_file(locked, file.pk, by=account, reason=REASON)
    assert not AuditEntry.objects.filter(action=OPENED).exists()
