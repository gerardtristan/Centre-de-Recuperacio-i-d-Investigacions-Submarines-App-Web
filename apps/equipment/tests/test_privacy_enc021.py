"""ENC-021: el material del 03 a l'exportació i a l'esborrat RGPD (L-M03-07; decisions 028 i 058,
punt 7). Soci i no soci. Només dades inventades."""

import pytest
from django.utils import timezone

from apps.activities.models import Enrolment
from apps.activities.tests.helpers import a_member, a_person
from apps.core import charges
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover
from apps.equipment.models import EquipmentAssignment, EquipmentNeed
from apps.equipment.tests.test_assignments import jacket, keeper, kind, manager, outing  # noqa: F401

pytestmark = pytest.mark.django_db
NOTE = "Li va gran d'espatlles (inventat)"
NEUTRAL = "Esborrat RGPD de la persona."


@pytest.fixture
def administrator(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def equipped(activity, person, keeper, size):  # noqa: F811
    enrolment = Enrolment.objects.create(
        activity=activity, person=person, status=Enrolment.Status.CONFIRMED, channel="account",
        price_kind="member", price_cents=4500, created_at=timezone.now(),
    )  # fmt: skip
    EquipmentNeed.objects.create(
        enrolment=enrolment, equipment_type=kind("Jaquet"), brings_own=False, size=size
    )
    row = assignments.assign_club(enrolment, jacket(keeper, size), by=keeper, note=NOTE)
    return handover.deliver(row, by=keeper)


def section(person):
    return core_privacy.export_person(person)["material"]


def status_entries(row):
    return AuditEntry.objects.filter(
        target_type="equipment.equipmentassignment", target_id=str(row.pk), field="status"
    )


def test_the_export_has_own_needs_and_assignments_and_nobody_elses(manager, keeper):  # noqa: F811
    activity = outing(manager)
    member, other = a_member().person, a_person("Alumna")
    equipped(activity, member, keeper, "M")
    equipped(activity, other, keeper, "L")

    data = section(member)
    (need,) = data["necessitats"]
    assert (need["tipus"], need["porta_el_seu"], need["talla"]) == ("Jaquet", False, "M")
    (row,) = data["assignacions"]
    assert (row["origen"], row["estat"]) == ("Del club", "Lliurada")
    assert row["activitat"] == str(activity)
    assert NOTE not in str(data)  # la nota és de l'administració: va a les notes
    assert NOTE in {n["text"] for n in core_privacy.admin_notes(member)}
    assert [n["talla"] for n in section(other)["necessitats"]] == ["L"]


def test_l_m03_07_member_note_is_neutral_costs_kept_and_audit_gets_the_ref(
    manager,  # noqa: F811
    keeper,  # noqa: F811
    administrator,  # noqa: F811
):
    activity = outing(manager)
    member = a_member().person
    row = equipped(activity, member, keeper, "M")
    other = equipped(activity, a_person("Alumna"), keeper, "L")

    person = core_privacy.anonymise_person(member, by=administrator)
    row.refresh_from_db()
    assert (row.note, row.status, row.cost_cents) == (NEUTRAL, "delivered", other.cost_cents)
    assert row.enrolment.person_id == person.pk
    assert EquipmentNeed.objects.get(enrolment=row.enrolment).size == "M"  # es queda (L-M03-07)
    entry = status_entries(row).get()
    assert (entry.old_value, entry.new_value) == (person.anonymous_ref, person.anonymous_ref)
    other.refresh_from_db()
    assert other.note == NOTE
    assert status_entries(other).get().new_value == "delivered"


def test_non_member_assignment_is_kept_with_a_neutral_note(manager, keeper, administrator):  # noqa: F811
    activity = outing(manager)
    row = equipped(activity, a_person("Alumna"), keeper, "S")

    core_privacy.anonymise_person(row.enrolment.person, by=administrator)
    assert EquipmentAssignment.objects.get(pk=row.pk).note == NEUTRAL
    assert section(row.enrolment.person)["necessitats"][0]["talla"] == "S"


def test_enc063_the_reason_leaves_the_log_of_the_cancelled_rental_charge(
    manager,  # noqa: F811
    keeper,  # noqa: F811
    administrator,  # noqa: F811
):
    """P-1138 B (decisió 131): en anul·lar el lloguer, el motiu es copia al càrrec."""
    row = equipped(outing(manager), a_member().person, keeper, "M")
    charge = charges.create_charge(
        row.enrolment.person, kind="enrolment", amount_cents=500, concept="Lloguer inventat",
        department=row.activity.department, origin="equipment", by=keeper,
    )  # fmt: skip
    EquipmentAssignment.objects.filter(pk=row.pk).update(charge=charge)
    charges.cancel(charge, NOTE, by=keeper)

    person = core_privacy.anonymise_person(row.enrolment.person, by=administrator)
    entry = AuditEntry.objects.get(action="charges.status_changed", target_id=str(charge.pk))
    assert (entry.new_value, entry.reason) == ("cancelled", person.anonymous_ref)
