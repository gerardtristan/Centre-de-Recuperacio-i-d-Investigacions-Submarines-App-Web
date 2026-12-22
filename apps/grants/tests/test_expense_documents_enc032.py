"""ENC-032 (c): qui té C5 obre els documents d'una despesa que pot veure: des de les despeses (MG1
o MG2) o, com la Junta, des de la sol·licitud d'ajut on és lligada (AJ7). Un de qualsevol altra
despesa, «no trobat» (051; RN-M09-23). Només dades i fitxers inventats."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.tests.conftest import main_of
from apps.expenses import documents
from apps.grants import justification as j
from apps.grants.models import GrantExpenseLink
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_package_10a import INVOICE, PROOF, linked, pdf
from apps.grants.tests.test_resolution import grant, submitted  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code


@pytest.fixture
def granted(submitted, treasurer):  # noqa: F811
    return grant(submitted, treasurer)


def file_url(file):
    return reverse("administration:private_file", args=[file.pk])


def page(application):
    return reverse("administration:grant_application", args=[application.pk])


def files_of(item):
    item.refresh_from_db()
    return [
        item.invoice_file, item.payment_proof_file,
        item.invoice_masked_file, item.payment_proof_masked_file,
    ]  # fmt: skip


def opened():
    return AuditEntry.objects.filter(action="files.opened")


def test_the_board_opens_the_documents_of_a_linked_expense_from_the_application(
    login_as, make_admin, granted, treasurer
):
    item = linked(granted, treasurer, 5000, "F-1")
    board = make_admin(R.BOARD)
    client = login_as(board, AREA_ADMIN)
    html = main_of(client.get(page(granted)).content.decode())
    assert file_url(files_of(item)[0]) in html and file_url(files_of(item)[1]) in html
    for number, file in enumerate(files_of(item), start=1):
        response = client.get(file_url(file))
        assert response.status_code == 200 and response.content.startswith(b"%PDF")
        assert opened().filter(actor_account=board).count() == number  # cada obertura, registrada


def test_the_board_gets_not_found_for_an_expense_without_a_grant(login_as, make_admin, treasurer):
    item = expense(treasurer, number="F-9")
    documents.attach(item, INVOICE, pdf("factura F-9"), by=treasurer)
    documents.attach(item, PROOF, pdf("comprovant F-9"), by=treasurer)
    documents.attach_masked_copy(item, PROOF, pdf("tapat F-9"), by=treasurer)
    client = login_as(make_admin(R.BOARD), AREA_ADMIN)
    for file in filter(None, files_of(item)):
        assert client.get(file_url(file)).status_code == 404
    assert not opened().exists()
    # El tresorer (MG2) el continua obrint des de les despeses.
    assert login_as(treasurer, AREA_ADMIN).get(file_url(item.invoice_file)).status_code == 200


def test_an_unlinked_expense_or_a_replaced_document_is_closed_again(
    login_as, make_admin, granted, treasurer
):
    item = linked(granted, treasurer, 5000, "F-1", masked=False)
    client = login_as(make_admin(R.BOARD), AREA_ADMIN)
    old = files_of(item)[0]
    documents.mark_illegible(item, INVOICE, reason="No es llegeix (inventat)", by=treasurer)
    documents.attach(item, INVOICE, pdf("nova"), by=treasurer)
    new = files_of(item)[0]
    assert client.get(file_url(old)).status_code == 404  # ja no és el document de la despesa
    assert client.get(file_url(new)).status_code == 200
    j.unlink_expense(GrantExpenseLink.objects.get(), by=treasurer)
    assert client.get(file_url(new)).status_code == 404
    assert file_url(new) not in main_of(client.get(page(granted)).content.decode())


def test_without_aj7_the_board_opens_none(login_as, make_admin, granted, treasurer):
    item = linked(granted, treasurer, 5000, "F-1")
    RolePermission.objects.filter(
        role__code=R.BOARD, permission_code="grants.justification"
    ).delete()
    client = login_as(make_admin(R.BOARD), AREA_ADMIN)
    assert client.get(file_url(files_of(item)[0])).status_code == 404


@pytest.mark.parametrize("role", [R.ADMINISTRATOR, R.SECRETARY, R.PRESIDENT])
def test_without_c5_nobody_opens_them(login_as, make_admin, granted, treasurer, role):
    """051: l'administrador veu les despeses lligades (AJ7), però cap document."""
    item = linked(granted, treasurer, 5000, "F-1")
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(file_url(files_of(item)[0])).status_code == 404
    if role == R.ADMINISTRATOR:
        html = main_of(client.get(page(granted)).content.decode())
        assert "F-1" in html and "/gestio/fitxers/" not in html
