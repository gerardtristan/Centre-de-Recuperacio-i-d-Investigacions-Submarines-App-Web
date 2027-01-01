"""Pas únic dels registres del 01 al 06 (T-M06-14; P-M06-H; CA-M06-14; LC11). Només dades
inventades: mai dades reals de socis."""

import datetime
import time
from unittest import mock

import pytest
from django.http import Http404

from apps.core import events
from apps.core.models import Event, ImportBatch, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences import events as licence_events
from apps.licences import imports
from apps.licences.models import Licence, LicenceType
from apps.members.models import LicenceRecord
from apps.members.services import licence_record
from apps.members.tests.test_cards import make_member
from conftest import CommittedDataTestCase, run_together

D = datetime.date
R = Role.Code
END_2027 = D(2027, 12, 31)


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def records(annual):
    def record(first, number, licence_type="Aficionat anual (inventat)", expires=END_2027):
        member = make_member(first, number=number, document=f"{number:08d}Z")
        return LicenceRecord.objects.create(member=member, licence_type=licence_type,
                                            issued_on=D(2027, 1, 10), expires_on=expires,
                                            source="cluber")  # fmt: skip

    return {
        "new": record("Anna", 1),
        "lower": record("Pau", 2, licence_type="aficionat ANUAL (inventat)"),
        "no_expiry": record("Eva", 3, expires=None),
        "unknown": record("Joan", 4, licence_type="Tipus que el 06 no té"),
    }


def test_ca_m06_14_preview_writes_nothing(admin, records):
    rows = imports.preview(admin)
    assert imports.summary(rows) == {"new": 2, "no_expiry": 1, "unknown_type": 1}
    assert not Licence.objects.exists() and not ImportBatch.objects.exists()


def test_ca_m06_14_confirm_creates_imported_licences_and_the_01_keeps_one_row(admin, records):
    batch = imports.confirm(admin, reason="Prova inventada")
    assert (batch.kind, batch.status, batch.new_count, batch.error_count, batch.excluded_count) == (
        "licences", "confirmed", 3, 1, 0,
    )  # fmt: skip
    licences = Licence.objects.filter(import_batch=batch)
    assert {lic.m01_record_ref for lic in licences} == {
        records["new"].pk, records["lower"].pk, records["no_expiry"].pk,
    }  # fmt: skip
    assert all(lic.origin == "imported_m01" and lic.status == "active" and lic.charge is None
               for lic in licences)  # fmt: skip
    for event in Event.objects.filter(name=events.LICENCE_ISSUED):
        events.deliver(event.pk)
    records["new"].refresh_from_db()
    assert records["new"].licence_ref == licences.get(m01_record_ref=records["new"].pk).pk
    assert LicenceRecord.objects.count() == 4  # cap fila nova al 01 (RN-M01-35)
    assert imports.summary(imports.preview(admin))["existing"] == 3
    with pytest.raises(imports.NothingToImport):
        imports.confirm(admin, reason="Prova inventada")


def test_ca_m06_14_undo_the_batch(admin, records):
    batch = imports.confirm(admin, reason="Prova inventada")
    for event in Event.objects.filter(name=events.LICENCE_ISSUED):
        events.deliver(event.pk)
    undone = imports.undo(batch, admin, reason="Prova inventada")
    assert undone.status == "undone" and not Licence.objects.exists()
    records["new"].refresh_from_db()
    assert records["new"].licence_ref is None
    assert licence_record(records["new"].member.person).expires_on == D(2027, 12, 31)


def test_a_changed_batch_cannot_be_undone(admin, records):
    batch = imports.confirm(admin, reason="Prova inventada")
    licence = Licence.objects.filter(import_batch=batch).first()
    licence.federation_number = "F-1"
    licence.save(update_fields=["federation_number"])
    with pytest.raises(imports.CannotUndo):
        imports.undo(batch, admin, reason="Prova inventada")
    assert Licence.objects.filter(import_batch=batch).count() == 3


def test_a_referenced_licence_cannot_be_undone(admin, records, make_licence):
    batch = imports.confirm(admin, reason="Prova inventada")
    original = Licence.objects.filter(import_batch=batch).first()
    make_licence(person=original.person, renewal_of=original, starts_on=D(2028, 1, 1),
                 expires_on=D(2028, 12, 31))  # fmt: skip
    with pytest.raises(imports.CannotUndo):
        imports.undo(batch, admin, reason="Prova inventada")


def test_a_licence_of_the_06_is_not_imported_again(admin, records, make_licence):
    """La còpia que el 01 té d'una llicència del 06 no és cap registre antic: no hi torna a
    passar."""
    licence = make_licence(person=records["new"].member.person, status=Licence.Status.ACTIVE)
    licence_events.activated(licence)
    for event in Event.objects.filter(name=events.LICENCE_ISSUED):
        events.deliver(event.pk)
    assert LicenceRecord.objects.filter(source="licences", licence_ref=licence.pk).exists()
    assert imports.summary(imports.preview(admin))["new"] == 2  # les dues que no hi han passat


def test_only_a_confirmed_licences_batch_can_be_undone(admin, records):
    batch = imports.confirm(admin, reason="Prova inventada")
    imports.undo(batch, admin, reason="Prova inventada")
    with pytest.raises(imports.CannotUndo):
        imports.undo(batch, admin, reason="Prova inventada")


@pytest.mark.parametrize("role", [R.SECRETARY, R.TREASURER, R.PRESIDENT])
def test_only_lc11(make_admin, records, role):  # noqa: F811
    actor = make_admin(role)
    with pytest.raises(Http404):
        imports.preview(actor)
    with pytest.raises(Http404):
        imports.confirm(actor, reason="Prova inventada")


def test_an_unknown_type_never_creates_a_type(admin, records):
    imports.confirm(admin, reason="Prova inventada")
    assert not LicenceType.objects.filter(name="Tipus que el 06 no té").exists()


class TestSimultaneous(CommittedDataTestCase):
    def test_two_confirms_at_once_pass_each_record_only_once(self):
        """Un doble clic a «Passa-les»: dues confirmacions alhora. Sense el pany, totes dues
        veurien els registres com a nous i els passarien dues vegades."""
        from apps.accounts.models import Account
        from apps.core.models import Person

        LicenceType.objects.create(
            name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
        )
        for first, number in (("Anna", 1), ("Pau", 2)):
            LicenceRecord.objects.create(
                member=make_member(first, number=number, document=f"{number:08d}Z"),
                licence_type="Aficionat anual (inventat)", issued_on=D(2027, 1, 10),
                expires_on=END_2027, source="cluber",
            )  # fmt: skip
        person = Person.objects.create(first_name="Admin", origin="in_person")
        actor = Account.objects.create_admin(person, "admin.simultani")
        # Aquí es prova el pany, no el permís (LC11 el prova test_only_lc11).
        allowed = mock.patch.object(imports, "has_perm", return_value=True)
        allowed.start()
        self.addCleanup(allowed.stop)
        original = imports.licence_records

        def slow_records():
            rows = original()
            time.sleep(1)  # totes dues han llegit abans que cap no hagi desat
            return rows

        slow = mock.patch.object(imports, "licence_records", slow_records)
        slow.start()
        self.addCleanup(slow.stop)

        def confirm():
            try:
                return imports.confirm(actor, reason="Doble clic (motiu inventat)").pk
            except imports.NothingToImport:
                return "res"

        results = run_together([confirm, confirm])
        assert results.count("res") == 1
        assert Licence.objects.count() == 2
