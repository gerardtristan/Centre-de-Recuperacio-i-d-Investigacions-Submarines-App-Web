"""Documents de recerca del departament (P-545, decisió 115; RN-M02-60): AC14 amb edició els puja
(PDF, xifrat, carpeta pròpia); la junta (AC14 «Cons.») els veu a «Resultats ambientals» i els obre
per la vista de fitxers privats, amb registre. Cap persona a la consulta. Només dades inventades."""

import html
from unittest import mock

import pytest
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.urls import reverse

from apps.activities import research_documents
from apps.activities.models import ResearchDocument
from apps.core.models import AuditEntry, Department, PrivateFile, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .test_card_photos import JPEG
from .test_environment import manager  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.7\n%estudi inventat de posidonia\n"
UPLOAD = reverse("administration:research_document_upload")
OVERVIEW = reverse("administration:environment_overview")


@pytest.fixture
def department():
    return Department.objects.create(name="Medi ambient inventat")


def post(client, department, **extra):
    data = {
        "title": "Estudi inventat de la posidònia",
        "department": department.pk,
        "document": SimpleUploadedFile("estudi.pdf", PDF),
        **extra,
    }
    return client.post(UPLOAD, data)


def test_ac14_uploads_and_the_board_reads_it_with_no_person(manager, department, make_admin):  # noqa: F811
    response = post(admin_client(manager), department)

    assert response.status_code == 303 and response["Location"] == UPLOAD
    document = ResearchDocument.objects.get()
    file = document.file
    assert file.kind == PrivateFile.Kind.RESEARCH_DOCUMENT
    assert file.storage_key.startswith("recerca/")
    with storages["private"].open(file.storage_key, "rb") as handle:
        assert PDF not in handle.read()  # xifrat
    assert AuditEntry.objects.filter(
        action=research_documents.UPLOADED, actor_account=manager
    ).exists()

    board_account = make_admin(Role.Code.BOARD)
    board = admin_client(board_account)
    overview = board.get(OVERVIEW)
    file_url = reverse("administration:private_file", args=[file.pk])
    assert overview.context["documents"] == [
        {"titol": "Estudi inventat de la posidònia", "url": file_url,
         "data": document.uploaded_at, "departament": "Medi ambient inventat"},
    ]  # fmt: skip
    page = html.unescape(overview.content.decode())
    assert str(manager.person) not in page  # ni qui l'ha pujat
    opened = board.get(file_url)
    assert opened.status_code == 200 and opened.content == PDF
    assert AuditEntry.objects.filter(action="files.opened", actor_account=board_account).exists()
    # Amb «Cons.», ni la pantalla de pujar ni el POST.
    assert board.get(UPLOAD).status_code == 404
    assert post(board, department).status_code == 404
    assert ResearchDocument.objects.count() == 1


def test_without_ac14_nothing(manager, department, make_admin):  # noqa: F811
    post(admin_client(manager), department)
    treasurer = admin_client(make_admin(Role.Code.TREASURER))
    file_url = reverse("administration:private_file", args=[ResearchDocument.objects.get().file_id])
    assert treasurer.get(file_url).status_code == 404
    assert treasurer.get(UPLOAD).status_code == 404


@pytest.mark.parametrize(
    "extra",
    [
        {"document": SimpleUploadedFile("foto.jpg", JPEG)},  # només PDF
        {"title": "   "},
    ],
    ids=["not-a-pdf", "no-title"],
)
def test_rejected(manager, department, extra):  # noqa: F811
    response = post(admin_client(manager), department, **extra)
    assert response.status_code == 200 and not ResearchDocument.objects.exists()
    assert not PrivateFile.objects.exists()


def test_an_inactive_department_is_not_offered(manager, department):  # noqa: F811
    department.active = False
    department.save()
    client = admin_client(manager)
    assert "Medi ambient inventat" not in client.get(UPLOAD).content.decode()
    assert post(client, department).status_code == 200
    assert not ResearchDocument.objects.exists()


def test_if_the_documents_fail_the_page_still_shows(make_admin):  # noqa: F811
    board = admin_client(make_admin(Role.Code.BOARD))
    with mock.patch.object(research_documents, "for_overview", side_effect=DatabaseError):
        response = board.get(OVERVIEW)
    assert response.status_code == 200 and response.context["documents_error"] is True
    assert "No s'han pogut carregar els documents." in html.unescape(response.content.decode())
