"""Lot i «desfer» de la importació de titulacions (T-M02-31; P-445; P-923, opció més conservadora).
Només dades inventades: la mostra de `members.imports.cluber_sample`."""

import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.activities import certification_import as importer
from apps.activities import certification_records as records
from apps.activities.models import DiverCertification
from apps.core.models import AuditEntry, ImportBatch, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .test_certification_import import a_file, catalogue, person, secretary  # noqa: F401

pytestmark = pytest.mark.django_db
R = Role.Code


@pytest.fixture
def imported(catalogue, secretary, settings):  # noqa: F811
    settings.CLUBER_CERTIFICATIONS_IMPORT_ALLOWED = True
    for n in (1, 2, 3):
        person(n)
    data = a_file(5)
    fingerprint = importer.preview(data, by=secretary).fingerprint
    importer.confirm(data, by=secretary, fingerprint=fingerprint)
    return ImportBatch.objects.get(kind=ImportBatch.Kind.CERTIFICATIONS)


def test_the_import_is_a_batch_and_each_title_belongs_to_it(imported):
    assert imported.status == ImportBatch.Status.CONFIRMED
    assert (imported.new_count, imported.matching_count, imported.error_count) == (6, 0, 2)
    assert set(DiverCertification.objects.values_list("import_batch", flat=True)) == {imported.pk}
    assert AuditEntry.objects.get(action=importer.IMPORTED).target_id == str(imported.pk)


def test_undo_deletes_the_titles_with_a_reason(imported, secretary):  # noqa: F811
    with pytest.raises(ValidationError, match="Cal el motiu"):
        importer.undo(imported, by=secretary, reason="  ")
    assert importer.undo(imported, by=secretary, reason="Fitxer equivocat") == 6
    imported.refresh_from_db()
    assert imported.status == ImportBatch.Status.UNDONE and imported.undone_by == secretary
    assert not DiverCertification.objects.exists()
    entry = AuditEntry.objects.get(action=importer.UNDONE)
    assert entry.reason == "Fitxer equivocat" and entry.details == {"certifications": 6}
    with pytest.raises(ValidationError, match="ja no es pot desfer"):
        importer.undo(imported, by=secretary, reason="Un altre cop")


def test_a_verified_title_stops_the_whole_undo(imported, secretary, make_admin):  # noqa: F811
    records.verify(DiverCertification.objects.first(), by=make_admin(R.SECRETARY))
    with pytest.raises(ValidationError, match="ja s'ha verificat"):
        importer.undo(imported, by=secretary, reason="Fitxer equivocat")
    imported.refresh_from_db()
    assert imported.status == ImportBatch.Status.CONFIRMED
    assert DiverCertification.objects.count() == 6


def test_switched_off_or_without_ac29_nothing(imported, secretary, settings, make_admin):  # noqa: F811
    with pytest.raises(Http404):
        importer.undo(imported, by=make_admin(R.BOARD), reason="x")
    settings.CLUBER_CERTIFICATIONS_IMPORT_ALLOWED = False
    with pytest.raises(ValidationError, match="no està activada"):
        importer.undo(imported, by=secretary, reason="x")
    assert DiverCertification.objects.count() == 6


def test_the_screen_lists_the_batch_and_undoes_it(imported, secretary):  # noqa: F811
    client = admin_client(secretary)
    url = reverse("administration:certification_import_undo", args=[imported.pk])
    assert url in client.get(reverse("administration:certification_import")).content.decode()
    assert client.get(url).status_code == 405
    response = client.post(url, {"motiu": "Fitxer equivocat"}, follow=True)
    assert "s'han esborrat 6 titulacions" in html.unescape(response.content.decode())
    assert not DiverCertification.objects.exists()
    assert url not in response.content.decode()  # desfeta: ja no hi ha el formulari
