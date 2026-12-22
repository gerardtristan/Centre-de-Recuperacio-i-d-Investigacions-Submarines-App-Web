"""ENC-034 (b): desfer una càrrega de l'inventari (T-M03-17; P-M03-G; MT13). Només dades
inventades."""

import datetime
import time

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.http import Http404
from django.urls import reverse

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN
from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_attendance import enrolled
from apps.core import imports as core_imports
from apps.core.models import AccountRole, AuditEntry, ImportBatch, Person, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, imports, inventory, reviews
from apps.equipment.models import EquipmentAssignment, EquipmentItem
from conftest import CommittedDataTestCase, run_together

from .test_load_enc034 import keeper, load  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
PAGE = reverse("administration:equipment_load")
JUNE = datetime.date(2027, 6, 14)
ROWS = ("A-1;Jaquet;M;;", "A-2;Jaquet;L;;", ";Jaquet;S;;")


def undo_url(batch):
    return reverse("administration:equipment_load_undo", args=[batch.pk])


def outing(by):
    return enrolled(an_outing(by, starts_on=JUNE, ends_on=JUNE))


def test_undoing_deletes_only_the_pieces_of_that_load(keeper):  # noqa: F811
    load(keeper, "ALTRA-1;Jaquet;M;;")
    load(keeper, *ROWS)
    batch = ImportBatch.objects.latest("pk")
    assert imports.undo(batch, by=keeper, reason=" Full equivocat ") == 3
    assert EquipmentItem.objects.get().code == "ALTRA-1"
    batch.refresh_from_db()
    assert (batch.status, batch.undone_by) == ("undone", keeper)
    entry = AuditEntry.objects.get(action=imports.UNDONE)
    assert (entry.reason, entry.details["pieces"]) == ("Full equivocat", 3)
    assert load(keeper, *ROWS) == 3  # desfeta, el mateix fitxer es pot tornar a carregar


def used(item, by):
    assignments.assign_club(outing(by), item, by=by)


def used_and_cancelled(item, by):
    used(item, by)
    EquipmentAssignment.objects.update(status="cancelled")


def reviewed(item, by):
    reviews.schedule_review(item, kind="other", due_on=JUNE, by=by)


def edited(item, by):
    inventory.update_item(item, by=by, notes="Etiqueta nova")


def retired(item, by):
    inventory.change_status(item, EquipmentItem.Status.RETIRED, by=by, reason="Trencada")


@pytest.mark.parametrize("touch", [used, used_and_cancelled, reviewed, edited, retired])
def test_a_load_with_a_touched_piece_is_not_undone_and_says_which(make_admin, touch):  # noqa: F811
    by = make_admin(R.ADMINISTRATOR)
    load(by, *ROWS)
    touch(EquipmentItem.objects.get(code="A-2"), by)
    batch = ImportBatch.objects.get()
    with pytest.raises(ValidationError) as error:
        imports.undo(batch, by=by, reason="Prova")
    [text] = error.value.messages
    assert "A-2" in text and "A-1" not in text and "MAT-0001" not in text
    batch.refresh_from_db()
    assert batch.status == "confirmed" and EquipmentItem.objects.count() == 3


def test_an_edit_that_changes_nothing_does_not_stop_it(keeper):  # noqa: F811
    load(keeper, *ROWS)
    inventory.update_item(EquipmentItem.objects.get(code="A-1"), by=keeper, notes="")
    assert imports.undo(ImportBatch.objects.get(), by=keeper, reason="Prova") == 3


def test_it_needs_a_reason_and_only_happens_once(keeper):  # noqa: F811
    load(keeper, *ROWS)
    batch = ImportBatch.objects.get()
    with pytest.raises(ValidationError, match="motiu"):
        imports.undo(batch, by=keeper, reason="  ")
    imports.undo(batch, by=keeper, reason="Prova")
    with pytest.raises(ValidationError, match="no es pot desfer"):
        imports.undo(batch, by=keeper, reason="Prova")


def test_another_kind_of_batch_is_not_undone_here(keeper, login_as):  # noqa: F811
    other = core_imports.open_confirmed(
        ImportBatch.Kind.BANK_STATEMENT, file_sha256="a" * 64, by=keeper, counts={}
    )
    with pytest.raises(ValidationError, match="no es pot desfer"):
        imports.undo(other, by=keeper, reason="Prova")
    client = login_as(keeper, AREA_ADMIN)
    assert client.post(undo_url(other), {"motiu": "Prova"}).status_code == 404


def test_without_mt13_it_is_not_found(keeper, make_admin, login_as):  # noqa: F811
    load(keeper, *ROWS)
    batch, treasurer = ImportBatch.objects.get(), make_admin(R.TREASURER)
    client = login_as(treasurer, AREA_ADMIN)
    assert client.post(undo_url(batch), {"motiu": "Prova"}).status_code == 404
    with pytest.raises(Http404):
        imports.undo(batch, by=treasurer, reason="Prova")
    assert EquipmentItem.objects.count() == 3


def test_the_page_lists_the_loads_and_undoes_one(keeper, login_as):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    assert "Encara no s'ha fet cap càrrega" in main_of(client.get(PAGE).content.decode())
    load(keeper, *ROWS, "A-3;;;;", exclude_errors=True)
    batch = ImportBatch.objects.get()
    assert undo_url(batch) in client.get(PAGE).content.decode()
    assert client.get(undo_url(batch)).status_code == 405
    inventory.update_item(EquipmentItem.objects.get(code="A-1"), by=keeper, notes="Nova")
    refused = client.post(undo_url(batch), {"motiu": "Prova"})
    assert refused.status_code == 400 and "A-1" in refused.content.decode()
    batch.refresh_from_db()
    assert batch.status == "confirmed"


def test_the_page_says_how_many_pieces_it_has_deleted(keeper, login_as):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    load(keeper, *ROWS)
    done = client.post(undo_url(ImportBatch.objects.get()), {"motiu": "Prova"}, follow=True)
    html = main_of(done.content.decode())
    assert "s&#x27;han esborrat 3 peces" in html and "Desfeta" in html
    assert "Desfés" not in html


def wait_for_a_blocked_connection():
    """Fins que l'altre fil espera un bloqueig d'aquest (o 10 segons)."""
    for _attempt in range(100):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT count(*) FROM pg_locks "
                "WHERE NOT granted AND pg_backend_pid() = ANY(pg_blocking_pids(pid))"
            )
            if cursor.fetchone()[0]:
                return
        time.sleep(0.1)
    raise AssertionError("L'altre fil no ha arribat a esperar cap bloqueig.")


class TestSimultaneous(CommittedDataTestCase):
    """Condició del PILOT: una peça que algú assigna mentre es desfà la càrrega no s'esborra.
    Amb PostgreSQL real i un fil per connexió (vegeu `CommittedDataTestCase`)."""

    def prepare(self):
        person = Person.objects.create(first_name="Prova", origin="in_person")
        by = Account.objects.create_admin(person, "material.simultani")
        role = Role.objects.get(code=R.ADMINISTRATOR)
        AccountRole.objects.create(admin_account=by, role=role)
        load(by, *ROWS)
        return by, ImportBatch.objects.get(), EquipmentItem.objects.get(code="A-2"), outing(by)

    def race(self, first, second):
        """`first` fa la seva feina i no la confirma fins que `second` l'espera."""
        started = []

        def holder():
            with transaction.atomic():
                result = first()
                started.append(True)
                wait_for_a_blocked_connection()
            return result

        def waiter():
            while not started:
                time.sleep(0.05)
            try:
                return second()
            except ValidationError as error:
                return error.messages[0]

        return run_together([holder, waiter])

    def test_a_piece_assigned_meanwhile_stops_the_undo(self):
        by, batch, item, enrolment = self.prepare()
        _done, refused = self.race(
            lambda: assignments.assign_club(enrolment, item, by=by),
            lambda: imports.undo(batch, by=by, reason="Prova"),
        )
        assert "A-2" in refused
        assert EquipmentItem.objects.count() == 3 and EquipmentAssignment.objects.count() == 1
        batch.refresh_from_db()
        assert batch.status == "confirmed"

    def test_two_pieces_of_the_same_type_do_not_wait_for_each_other(self):
        _by, _batch, item, _enrolment = self.prepare()
        other = EquipmentItem.objects.get(code="A-1")

        def lock_the_other():
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute("SET LOCAL lock_timeout = '1s'")
                return inventory.lock_item(other.pk)

        with transaction.atomic():
            inventory.lock_item(item.pk)
            assert run_together([lock_the_other]) == [other]

    def test_a_piece_deleted_meanwhile_is_not_assigned(self):
        by, _batch, item, enrolment = self.prepare()
        done, refused = self.race(
            lambda: imports.undo(ImportBatch.objects.get(), by=by, reason="Prova"),
            lambda: assignments.assign_club(enrolment, item, by=by),
        )
        assert done == 3 and "ja no hi és" in refused
        assert not EquipmentItem.objects.exists() and not EquipmentAssignment.objects.exists()


def test_a_deleted_piece_is_not_edited_reviewed_nor_retired(make_admin):  # noqa: F811
    by = make_admin(R.ADMINISTRATOR)
    load(by, *ROWS)
    item = EquipmentItem.objects.get(code="A-1")
    imports.undo(ImportBatch.objects.get(), by=by, reason="Prova")
    for touch in (reviewed, edited, retired):
        with pytest.raises(ValidationError, match="ja no hi és"):
            touch(item, by)
