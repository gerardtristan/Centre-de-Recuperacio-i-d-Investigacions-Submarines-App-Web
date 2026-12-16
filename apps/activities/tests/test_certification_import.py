"""Importació de titulacions des de Cluber (T-M02-31; RN-M02-32; AC29; decisió 115, punt 6; P-945).
Només dades inventades: la mostra de `members.imports.cluber_sample`."""

import csv
import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.urls import reverse
from django.utils.html import escape

from apps.activities import certification_import as importer
from apps.activities.models import CertificationLevel, DiverCertification, TrainingCatalogueEntry
from apps.activities.tests.helpers import general
from apps.core.models import AuditEntry, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.members.imports import cluber, xlsx
from apps.members.imports import cluber_sample as sample
from apps.members.models import Member, MembershipType
from apps.members.tests.test_cluber_xlsx_081 import as_rows, workbook_bytes
from apps.members.views.admin import BODY_CEILING

pytestmark = pytest.mark.django_db
R = Role.Code
S = DiverCertification.Source
URL = "administration:certification_import"
HEAD = 'Nº Soci;Document d\'Identitat;"Titulacio;"\r\n'.encode()


@pytest.fixture
def catalogue():
    levels = [
        CertificationLevel.objects.create(name=name, rank=900 + i)
        for i, name in enumerate(sample.SAMPLE_LEVELS)
    ]
    specialities = [speciality(name) for name in sample.SAMPLE_SPECIALITIES]
    return levels, specialities


def speciality(name, **fields):
    return TrainingCatalogueEntry.objects.create(
        kind="speciality", name=name, default_places=8, price_member_cents=0,
        price_non_member_cents=0, department=general(), **fields,
    )  # fmt: skip


def person(n, *, number=True, document=False):
    """La persona del registre `n` de la mostra, trobada pel número de soci o pel document."""
    found = Person.objects.create(
        first_name=f"Inventada{n}", last_name="Prova", origin="in_person",
        **({"id_document_type": "dni", "id_document_number": sample.dni(5000 + n)}
           if document else {}),
    )  # fmt: skip
    if number:
        Member.objects.create(
            person=found, member_number=n, type=MembershipType.objects.get(code="full"),
            status="active", joined_on="2019-03-12",
        )  # fmt: skip
    return found


def a_file(count=5, **changes):
    rows = sample.sample_records(count)
    for n, values in changes.items():
        rows[int(n[1:]) - 1].update(values)
    return sample.to_file(rows)


def results(preview):
    return [(i.row, i.kind, i.text, i.result, i.reason) for i in preview.items]


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(R.SECRETARY)


def test_the_preview_matches_the_catalogue_and_writes_nothing(catalogue, secretary):
    for n in (1, 2, 3):
        person(n)
    preview = importer.preview(a_file(5), by=secretary)
    assert results(preview) == [
        (2, "level", "Bussejador Inventat Una Estrella", "new", ""),
        (2, "speciality", "Nitrox Inventat", "new", ""),
        (3, "level", "BUSSEJADOR INVENTAT DUES ESTRELLES", "new", ""),  # majúscules
        (4, "level", "bussejador inventat una estrella", "new", ""),  # dues en una cel·la
        (4, "level", "Bussejador Inventat Dues Estrelles", "new", ""),
        (4, "speciality", "Fotografía submarina inventada", "new", ""),  # accent de més
        (4, "speciality", "Especialitat Inexistent Inventada", "review", "no_title"),
        (5, "level", "Titulació Inventada Desconeguda", "review", "no_person"),  # sense persona
    ]  # el registre 6 té les cel·les buides
    assert preview.counts == {"rows": 5, "new": 6, "existing": 0, "review": 2}
    assert not DiverCertification.objects.exists() and not AuditEntry.objects.exists()


def test_the_person_is_found_by_document_and_a_conflict_is_reviewed(catalogue, secretary):
    person(1, number=False, document=True)
    person(2, number=True)
    other = person(99, number=False)
    other.id_document_type, other.id_document_number = "dni", sample.dni(5002)
    other.save()
    found = {(i.row, i.result, i.reason) for i in importer.preview(a_file(2), by=secretary).items}
    assert found == {(2, "new", ""), (3, "review", "person_conflict")}


def test_no_duplicates_with_what_the_person_has_or_repeats(catalogue, secretary):
    levels, _ = catalogue
    owner = person(1)
    DiverCertification.objects.create(person=owner, level=levels[0], source=S.DECLARED)
    data = a_file(1, n1={"Especialitats;": "Nitrox Inventat; nitrox inventat"})
    assert [(i.text, i.result) for i in importer.preview(data, by=secretary).items] == [
        ("Bussejador Inventat Una Estrella", "existing"),
        ("Nitrox Inventat", "new"),
        ("nitrox inventat", "existing"),
    ]


def test_ambiguous_inactive_and_own_titles_are_reviewed(catalogue, secretary):
    speciality("Nítrox inventat")  # el mateix nom sense majúscules ni accents
    CertificationLevel.objects.filter(name=sample.SAMPLE_LEVELS[0]).update(active=False)
    items = importer.preview(a_file(1), by=secretary).items
    assert [i.reason for i in items] == ["no_person", "no_person"]
    person(1)
    items = importer.preview(a_file(1), by=secretary).items
    assert [i.reason for i in items] == ["no_title", "ambiguous_title"]
    secretary.person = Person.objects.get(first_name="Inventada1")
    secretary.save()
    CertificationLevel.objects.update(active=True)
    items = importer.preview(a_file(1), by=secretary).items
    assert [i.reason for i in items] == ["own", "ambiguous_title"]


def test_a_whole_cell_that_matches_is_not_split(secretary):
    CertificationLevel.objects.create(name="Nivell / Inventat", rank=950)
    person(1)
    items = importer.preview(a_file(1, n1={"Titulacio;": "nivell / inventat"}), by=secretary).items
    assert [(i.kind, i.result) for i in items] == [("level", "new"), ("speciality", "review")]


@pytest.mark.parametrize(
    ("headers", "code"),
    [({"Titulacio;", "Especialitats;"}, "missing_titles"), ({"Nº Soci"}, "missing_header")],
)
def test_a_file_without_the_columns_is_rejected(secretary, headers, code):
    rows = sample.sample_records(1)
    columns = [h for h in sample.real_headers() if h not in headers]
    out = io.StringIO()
    csv.writer(out, delimiter=";").writerows([columns, [rows[0].get(h, "") for h in columns]])
    data = out.getvalue().encode()
    assert importer.preview(data, by=secretary).rejected == code


def test_the_fingerprint_does_not_read_the_iban(catalogue, secretary):
    one = importer.preview(a_file(2), by=secretary).fingerprint
    other = importer.preview(a_file(2, n1={"IBAN": "ES00IBANFALSALTRE"}), by=secretary).fingerprint
    assert one == other
    changed = importer.preview(a_file(2, n1={"Titulacio;": ""}), by=secretary).fingerprint
    assert changed != one


def test_the_confirmation_loads_unverified_imported_titles_once(catalogue, secretary, settings):
    for n in (1, 2, 3):
        person(n)
    data = a_file(5)
    fingerprint = importer.preview(data, by=secretary).fingerprint
    with pytest.raises(ValidationError, match="no està activada"):  # apagada per defecte
        importer.confirm(data, by=secretary, fingerprint=fingerprint)
    settings.CLUBER_CERTIFICATIONS_IMPORT_ALLOWED = True
    with pytest.raises(ValidationError, match="no és el de la previsualització"):
        importer.confirm(data, by=secretary, fingerprint="0" * 64)
    assert not DiverCertification.objects.exists()
    counts = importer.confirm(data, by=secretary, fingerprint=fingerprint)
    assert counts == {"rows": 5, "new": 6, "existing": 0, "review": 2, "loaded": 6}
    assert (loaded := DiverCertification.objects.all()).count() == 6
    assert {(c.source, c.is_verified) for c in loaded} == {(S.IMPORTED, False)}
    assert AuditEntry.objects.filter(action="activities.certification.loaded").count() == 6
    summary = AuditEntry.objects.get(action=importer.IMPORTED)
    assert summary.details == {"counts": counts, "file_sha256": fingerprint}
    with pytest.raises(ValidationError, match="cap titulació nova"):
        importer.confirm(data, by=secretary, fingerprint=fingerprint)
    assert DiverCertification.objects.count() == 6


def test_the_screen_previews_and_imports(catalogue, secretary, settings):
    client = admin_client(secretary)
    person(1)
    page = client.get(reverse(URL)).content.decode()
    assert "Previsualitza" in page and "Importa les titulacions" not in page

    def post(action, **extra):
        upload = SimpleUploadedFile("cluber.csv", a_file(4), content_type="text/csv")
        return client.post(reverse(URL), {"fitxer": upload, "accio": action, **extra})

    page = post("previsualitza").content.decode()
    assert "Titulacions noves" in page and "No es troba la persona" in page
    assert "no està activada" in page and "Importa les titulacions" not in page
    assert "Inventada1" not in page and sample.dni(5001) not in page  # cap nom ni document
    assert AuditEntry.objects.get(action=importer.PREVIEWED).details["counts"]["new"] == 2

    settings.CLUBER_CERTIFICATIONS_IMPORT_ALLOWED = True
    page = post("previsualitza").content.decode()
    fingerprint = importer.preview(a_file(4), by=secretary).fingerprint
    assert "Importa les titulacions" in page and fingerprint in page
    page = post("importa", empremta=fingerprint).content.decode()
    assert "han importat 2 titulacions" in page
    assert DiverCertification.objects.filter(source=S.IMPORTED).count() == 2


@pytest.mark.parametrize("role", [R.BOARD, R.TREASURER, R.INSTRUCTOR])
def test_without_ac29_with_yes_nothing_is_found(make_admin, role):  # noqa: F811
    account = make_admin(role)
    assert admin_client(account).get(reverse(URL)).status_code == 404
    with pytest.raises(Http404):  # el servei també ho comprova
        importer.preview(a_file(1), by=account)


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"\x81", "encoding"),
        (HEAD + b"\x00", "malformed"),
        ('"Nº Soci"x;Document'.encode(), "malformed"),
        (b"", "empty"),
        (HEAD, "no_rows"),
        (xlsx.ZIP_MAGIC + b"no es un zip", "xlsx_invalid"),
    ],
)
def test_an_unreadable_file_is_rejected(secretary, data, code):
    assert importer.preview(data, by=secretary).rejected == code


def test_the_limits_of_size_and_rows(secretary, monkeypatch):
    monkeypatch.setattr(cluber, "MAX_ROWS", 1)
    assert importer.preview(a_file(2), by=secretary).rejected == "too_many_rows"
    monkeypatch.setattr(cluber, "MAX_BYTES", 10)
    assert importer.preview(a_file(1), by=secretary).rejected == "too_large"


def test_a_row_with_other_fields_and_an_xlsx(catalogue, secretary):
    person(1)
    data = HEAD + b"\r\n1;;x;y\r\n1;;Nitrox Inventat\r\n"
    assert results(importer.preview(data, by=secretary)) == [
        (2, "", "", "review", "field_count"),
        (3, "level", "Nitrox Inventat", "review", "no_title"),
    ]
    headers = sample.real_headers()
    book = workbook_bytes(headers, as_rows(sample.sample_records(1), headers))
    assert importer.preview(book, by=secretary).counts["new"] == 2


@pytest.mark.parametrize("text", ["0", "000", "abc", "²", "12345678901", "9999999999", " 1"])
def test_an_odd_member_number_finds_nobody(text):
    assert importer._number(text) is None
    assert importer._number("007") == 7


def test_the_confirmation_rejects_a_bad_file_and_skips_a_title_loaded_meanwhile(
    catalogue, secretary, settings, monkeypatch
):
    levels, _ = catalogue
    settings.CLUBER_CERTIFICATIONS_IMPORT_ALLOWED = True
    with pytest.raises(ValidationError, match="Titulacio"):
        importer.confirm(HEAD.replace(b';"Titulacio;"', b""), by=secretary, fingerprint="x")
    owner = person(1)
    data = a_file(1)
    real = importer.preview

    def preview_then_loaded(*args, **kwargs):
        result = real(*args, **kwargs)  # una altra importació la carrega entremig
        DiverCertification.objects.create(person=owner, level=levels[0], source=S.DECLARED)
        return result

    monkeypatch.setattr(importer, "preview", preview_then_loaded)
    counts = importer.confirm(data, by=secretary, fingerprint=real(data, by=secretary).fingerprint)
    assert counts["new"] == 2 and counts["loaded"] == 1
    assert DiverCertification.objects.filter(person=owner).count() == 2


def test_the_screen_rejects_what_it_cannot_receive(secretary, monkeypatch):
    client, url = admin_client(secretary), reverse(URL)
    upload = SimpleUploadedFile("cluber.csv", a_file(1), content_type="text/csv")
    response = client.post(url, {"fitxer": upload}, CONTENT_LENGTH=str(BODY_CEILING + 1))
    assert response.status_code == 413
    assert client.post(url, {}).status_code == 400
    two = [SimpleUploadedFile(f"{n}.csv", a_file(1), content_type="text/csv") for n in "ab"]
    assert client.post(url, {"fitxer": two}).status_code == 400
    broken = client.generic("POST", url, b"x", content_type="multipart/form-data; boundary=")
    assert broken.status_code == 400


def test_the_screen_shows_a_rejection_and_the_confirmation_error(catalogue, secretary):
    client, url = admin_client(secretary), reverse(URL)
    bad = SimpleUploadedFile("cluber.csv", b"\x81", content_type="text/csv")
    page = client.post(url, {"fitxer": bad, "accio": "previsualitza"}).content.decode()
    assert str(escape(cluber.MESSAGES["encoding"])) in page and "Titulacions del fitxer" not in page
    upload = SimpleUploadedFile("cluber.csv", a_file(1), content_type="text/csv")
    page = client.post(url, {"fitxer": upload, "accio": "importa"}).content.decode()
    assert "no està activada" in page and "Titulacions del fitxer" in page
    assert not DiverCertification.objects.exists()
