"""T-M03-15 (comprovació de tancament) i T-M03-16 (cancel·lacions): «material pendent» i peces
alliberades (RN-M03-13 i 20; L-M03-05; CA-M03-09 i 14). Només dades inventades."""

import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, transaction

from apps.activities import cancellation, states
from apps.activities import closing as activities_closing
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.test_attendance import enrolled, opened
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, closing, handover, rentals
from apps.equipment.models import DiveCentre, EquipmentAssignment, EquipmentNeed
from conftest import CommittedDataTestCase, run_together

from .test_assignments import jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_blocked_piece_enc086 import _committed_admin

pytestmark = pytest.mark.django_db
A = EquipmentAssignment.Status


def test_ca_m03_09_a_delivered_piece_is_pending_material(manager, keeper):  # noqa: F811
    activity = outing(manager)
    row = handover.deliver(
        assignments.assign_club(enrolled(activity), jacket(keeper), by=keeper), by=keeper
    )
    reasons = activities_closing.closing_blockers(activity)
    assert "Hi ha 1 peça de material prevista o lliurada sense tancar." in reasons
    handover.give_back(row, by=keeper)
    assert activities_closing.closing_blockers(activity) == []


def test_unassigned_needs_and_unsent_rental_lists_are_pending(manager, keeper):  # noqa: F811
    activity = outing(manager)
    row = enrolled(activity)
    EquipmentNeed.objects.create(
        enrolment=row, equipment_type=kind("Jaquet"), brings_own=False, size="M"
    )
    EquipmentNeed.objects.create(enrolment=row, equipment_type=kind("Aletes"), brings_own=True)
    rentals.generate(activity, DiveCentre.objects.create(name="Centre A"), by=keeper)
    assert closing.pending_reasons(activity) == [
        "Hi ha 1 necessitat de material sense totes les unitats assignades.",
        "Hi ha 1 llista de lloguer sense enviar.",
    ]
    handover.mark_not_used(assignments.assign_club(row, jacket(keeper), by=keeper), by=keeper)
    # Una vegada feta, el que no es va fer servir és la quantitat real i no falta (MT10).
    opened(activity, Activity.Status.DONE)
    assert closing.pending_reasons(activity) == ["Hi ha 1 llista de lloguer sense enviar."]


def test_ca_m03_14_a_cancelled_enrolment_frees_its_planned_pieces(manager, keeper):  # noqa: F811
    activity = opened(outing(manager), Activity.Status.OPEN)
    item = jacket(keeper)
    row = enrolled(activity)
    planned = assignments.assign_club(row, item, by=keeper)
    cancellation.cancel_enrolment(row, by=manager, reason="No pot venir (inventat).")
    planned.refresh_from_db()
    assert planned.status == A.CANCELLED
    assert item in assignments.available_items(activity, kind("Jaquet"), size="M")
    entry = AuditEntry.objects.get(action=closing.RELEASED)
    assert entry.actor_kind == "system"


def test_l_m03_05_a_cancelled_activity_frees_planned_but_not_delivered(manager, keeper):  # noqa: F811
    activity = opened(outing(manager), Activity.Status.OPEN)
    planned = assignments.assign_club(enrolled(activity), jacket(keeper), by=keeper)
    delivered = handover.deliver(
        assignments.assign_club(enrolled(activity, "B"), jacket(keeper), by=keeper), by=keeper
    )
    states.cancel(activity, by=manager, reason="Mal temps (inventat).")
    planned.refresh_from_db()
    delivered.refresh_from_db()
    assert (planned.status, delivered.status) == (A.CANCELLED, A.DELIVERED)
    assert Enrolment.objects.filter(activity=activity).exists()
    # CA-M03-21 (P-1082 B, decisió 130): tornar a desar no torna a alliberar res.
    released = AuditEntry.objects.filter(action=closing.RELEASED)
    assert released.count() == 1
    activity.save()
    assert released.count() == 1


class TestDeliveringWhileTheActivityIsCancelled(CommittedDataTestCase):
    """RN-M03-20 i L-M03-05: el que ja s'ha lliurat no s'allibera, s'ha de retornar."""

    def setUp(self):
        self.keeper = _committed_admin(Role.Code.EQUIPMENT_MANAGER)
        self.manager = _committed_admin(Role.Code.COURSES_MANAGER)
        self.activity = outing(self.manager)
        enrolment = enrolled(self.activity)
        assignments.assign_own(enrolment, kind("Aletes"), by=self.keeper)
        self.piece = assignments.assign_club(enrolment, jacket(self.keeper), by=self.keeper)

    def cancel(self):
        cancellation.cancel_activity(self.activity, by=self.manager, reason="Mala mar (inventat).")

    def test_a_delivery_just_before_is_kept_and_the_piece_is_claimed(self):
        delivering = threading.Event()

        def deliver():
            with transaction.atomic():
                handover.deliver(self.piece, by=self.keeper)
                delivering.set()
                time.sleep(1)

        def cancel():
            delivering.wait(20)
            self.cancel()

        run_together([deliver, cancel])
        self.piece.refresh_from_db()
        assert self.piece.status == A.DELIVERED
        assert "1 peça de material" in closing.pending_reasons(self.activity)[0]

    def test_a_delivery_in_the_middle_waits_and_is_rejected(self):
        """Les assignacions queden totes bloquejades abans d'alliberar la primera."""
        result, threads, record = [], [], closing.audit.record

        def deliver():
            try:
                result.append(handover.deliver(self.piece, by=self.keeper).status)
            except ValidationError as error:
                result.append(error.messages[0])
            finally:
                connection.close()

        def record_and_deliver(action, **kwargs):
            if action == closing.RELEASED and not threads:
                threads.append(threading.Thread(target=deliver))
                threads[0].start()
                threads[0].join(1)
            return record(action, **kwargs)

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(closing.audit, "record", record_and_deliver)
            self.cancel()
        threads[0].join(20)
        self.piece.refresh_from_db()
        assert (self.piece.status, self.piece.delivered_at) == (A.CANCELLED, None)
        assert result == ["Aquest canvi d'estat de l'assignació no és permès."]
