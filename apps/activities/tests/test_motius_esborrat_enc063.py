"""ENC-063 (P-1138 B, decisió 131): en anonimitzar una persona, els motius escrits a mà de les seves
inscripcions desapareixen de la inscripció i del registre d'activitat; queden l'acció i la
referència. Només dades inventades."""

import pytest
from django.db.models import Q, QuerySet
from django.utils import timezone

from apps.activities import cancellation, enrolment, requirement_acceptance
from apps.activities.models import (
    CertificationFiling,
    CourseOutcome,
    Enrolment,
    RefundProposal,
    ReinforcementRequest,
)
from apps.core import audit, charges
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import BEFORE_DEADLINE, a_member, an_open_outing

pytestmark = pytest.mark.django_db
WHY = "La Laia Inventada ho ha demanat per un tema seu"
NEUTRAL = "Esborrat RGPD de la persona."


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def administrator(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def cancelled(manager, name):
    """Una inscripció amb els requisits acceptats i, després, cancel·lada pel taulell."""
    activity = an_open_outing(manager, min_age=16)  # sense data de naixement: per revisar
    account = a_member(name)
    row = enrolment.enrol(
        activity, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
    )
    requirement_acceptance.accept(row, by=manager, reason=WHY)
    cancellation.cancel_enrolment(row, by=account, reason=WHY, now=BEFORE_DEADLINE)
    row.refresh_from_db()
    return row


def test_p1138_the_reasons_of_an_enrolment_leave_the_log_and_the_enrolment(manager, administrator):
    mine, other = cancelled(manager, "Laia"), cancelled(manager, "Altra")
    assert mine.charge.status == "cancelled"  # el mateix motiu, copiat al càrrec anul·lat
    # Amb el tipus: el càrrec de l'altra persona pot tenir el mateix número que la inscripció.
    about_other = AuditEntry.objects.filter(reason=WHY).exclude(
        Q(target_type="activities.enrolment", target_id=str(mine.pk))
        | Q(target_type="core.charge", target_id=str(mine.charge_id))
    )
    kept = set(about_other.values_list("pk", flat=True))
    before = list(AuditEntry.objects.order_by("pk").values("pk", "action", "target_id", "details"))

    person = core_privacy.anonymise_person(mine.person, by=administrator)

    mine.refresh_from_db()
    assert (mine.cancelled_reason, mine.requirements_accepted_reason) == (NEUTRAL, NEUTRAL)
    assert set(AuditEntry.objects.filter(reason=WHY).values_list("pk", flat=True)) == kept
    for action in (requirement_acceptance.ACCEPTED, enrolment.STATUS_CHANGED):
        entry = AuditEntry.objects.get(action=action, target_id=str(mine.pk))
        assert entry.reason == person.anonymous_ref  # queden l'acció i la referència
    # Del càrrec, un registre econòmic, només en surt el motiu: l'estat es queda (028, punt 2).
    voided = AuditEntry.objects.get(
        action="charges.status_changed", target_id=str(mine.charge_id), field="status"
    )
    assert (voided.old_value, voided.new_value, voided.reason) == (
        "pending", "cancelled", person.anonymous_ref,
    )  # fmt: skip
    after = AuditEntry.objects.filter(pk__lte=before[-1]["pk"]).order_by("pk")
    assert list(after.values("pk", "action", "target_id", "details")) == before
    other.refresh_from_db()
    assert other.cancelled_reason == WHY


def test_a_fee_reason_of_the_same_person_is_not_touched(manager, administrator):
    """Les quotes queden bloquejades (028, punt 2): fora d'aquesta resposta."""
    row = cancelled(manager, "Laia")
    fee = charges.create_charge(
        row.person, kind="fee", amount_cents=9000, concept="Quota inventada",
        department=row.charge.department, origin="members", by=administrator,
    )  # fmt: skip
    charges.cancel(fee, WHY, by=administrator)

    core_privacy.anonymise_person(row.person, by=administrator)
    entry = AuditEntry.objects.get(action="charges.status_changed", target_id=str(fee.pk))
    assert entry.reason == WHY


def test_the_other_free_reasons_of_the_enrolment_are_neutral_too(manager, administrator):
    row = cancelled(manager, "Laia")
    person, now = row.person, timezone.now()
    objects = [
        (RefundProposal.objects.create(
            enrolment=row, charge=row.charge, amount_cents=4500, reason=WHY, status="rejected",
            decided_by=manager, decision_reason=WHY), ("reason", "decision_reason")),
        (ReinforcementRequest.objects.create(
            enrolment=row, proposed_by=manager, classes=1, reason=WHY, status="rejected",
            decided_by=manager, decision_reason=WHY), ("decision_reason",)),
        (CourseOutcome.objects.create(
            enrolment=row, result="fail", decided_by=manager, decided_at=now, reason=WHY),
         ("reason",)),
        (CertificationFiling.objects.create(
            kind="course", person=person, status="rejected", requested_by=manager,
            requested_at=now, reason=WHY), ("reason",)),
    ]  # fmt: skip
    for target, _fields in objects:
        audit.record("proves.motiu", actor=manager, target=target, reason=WHY)

    person = core_privacy.anonymise_person(person, by=administrator)

    for target, fields in objects:
        target.refresh_from_db()
        assert {getattr(target, name) for name in fields} == {NEUTRAL}
    entries = AuditEntry.objects.filter(action="proves.motiu")
    assert set(entries.values_list("reason", flat=True)) == {person.anonymous_ref}
    assert not QuerySet(AuditEntry).filter(reason=WHY).exists()
    assert not Enrolment.objects.filter(person=person, cancelled_reason=WHY).exists()
