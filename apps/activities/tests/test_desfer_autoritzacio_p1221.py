"""Desfer una autorització del representant registrada per error (P-1221 B, decisió 131; RN-M02-35 i
RN-M02-69): amb motiu i registre, mentre la persona no consti com a assistent. Dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404

from apps.accounts.security import AREA_ADMIN
from apps.activities import attendance, guardians, guests
from apps.activities.models import Activity, Enrolment, EnrolmentGuardian
from apps.core import mail, privacy
from apps.core.models import AuditEntry, GuestLink, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import an_open_outing, an_outing
from .test_attendance import DAY, enrolled, manager, opened  # noqa: F401 (fixtures)
from .test_autoritzacio_menors_enc054 import BADGE, SIXTEEN, born, manage, participants, text
from .test_convidats_menors_enc025 import GUARDIAN, TO, data, texts  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
S, R = Enrolment.Status, Role.Code
WHY = "Era d'una altra persona (inventat)"
UNDO = "Desfés l'autorització"


def fresh(row):
    return Enrolment.objects.get(pk=row.pk)


@pytest.fixture
def young(manager):  # noqa: F811
    row = born(enrolled(opened(an_outing(manager)), "Jove"), SIXTEEN)
    guardians.authorise(row, by=manager)
    return fresh(row)


@pytest.fixture
def child(manager, texts):  # noqa: F811
    outing = an_open_outing(manager, open_to_non_members=True)
    return fresh(guests.enrol_guest(outing, data(**GUARDIAN), by=manager))


# --- De 14 a 17 anys -----------------------------------------------------------------------------


def test_undoing_brings_the_notice_back_and_it_can_be_recorded_again(manager, young):  # noqa: F811
    old = young.guardian.authorised_at
    guardians.undo(young, reason=f" {WHY} ", by=manager)
    assert guardians.unauthorised(fresh(young))
    entry = AuditEntry.objects.get(action=guardians.UNDONE)
    assert (entry.field, entry.actor_account, entry.reason) == ("authorised_at", manager, WHY)
    assert entry.old_value.startswith(old.isoformat()[:19]) and entry.new_value is None
    with pytest.raises(ValidationError, match="Falta l'autorització"):
        attendance.mark(young, present=True, by=manager, today=DAY)
    with pytest.raises(ValidationError, match="cap autorització"):
        guardians.undo(young, reason=WHY, by=manager)
    guardians.authorise(young, by=manager)
    assert attendance.mark(young, present=True, by=manager, today=DAY).present is True


@pytest.mark.parametrize("reason", ["", "   ", None])
def test_it_needs_a_reason(manager, young, reason):  # noqa: F811
    with pytest.raises(ValidationError, match="motiu"):
        guardians.undo(young, reason=reason, by=manager)
    assert guardians.authorised(fresh(young))


def test_not_once_the_person_was_there(login_as, manager, young):  # noqa: F811
    attendance.mark(young, present=True, by=manager, today=DAY)
    with pytest.raises(ValidationError, match="consta com a assistent"):
        guardians.undo(young, reason=WHY, by=manager)
    assert guardians.authorised(fresh(young))
    client = login_as(manager, AREA_ADMIN)
    assert UNDO not in text(client.get(manage(young)))
    assert client.post(manage(young), {"accio": "desfes", "motiu": WHY}).status_code == 404
    attendance.mark(young, present=False, by=manager, today=DAY)  # la marca era un error
    guardians.undo(young, reason=WHY, by=manager)
    assert not guardians.authorised(fresh(young))


def test_who_can_record_it_can_undo_it_and_nobody_else(young, make_admin):  # noqa: F811
    keeper = make_admin(R.EQUIPMENT_MANAGER)  # AC8 sense AC5
    for account in (keeper, make_admin(R.SECRETARY), make_admin(R.INSTRUCTOR), make_admin(R.BOARD)):
        with pytest.raises(Http404):
            guardians.undo(young, reason=WHY, by=account)
    Activity.objects.filter(pk=young.activity_id).update(responsible=keeper.person)
    guardians.undo(fresh(young), reason=WHY, by=keeper)
    assert not guardians.authorised(fresh(young))


def test_the_page_asks_for_the_reason_and_no_text_says_it_is_final(login_as, manager, young):  # noqa: F811
    client = login_as(manager, AREA_ADMIN)
    page = text(client.get(manage(young)))
    assert UNDO in page and str(SIXTEEN.year) not in page
    refused = client.post(manage(young), {"accio": "desfes", "motiu": ""})
    assert refused.status_code == 200 and "Escriu el motiu" in text(refused)
    sent = client.post(manage(young), {"accio": "desfes", "motiu": WHY})
    assert sent.status_code == 303
    assert BADGE in text(client.get(participants(young.activity)))
    page = text(client.get(manage(young)))
    assert "Registra l'autorització" in page and UNDO not in page
    assert (
        "Queda registrat qui ho apunta i quan." in page
        and "Queda registrat qui ho apunta i quan. No" not in page
    )


# --- El representant d'un convidat de menys de 14 anys -------------------------------------------


def test_the_representative_is_erased_and_their_link_stops_working(manager, child):  # noqa: F811
    assert child.status == S.PENDING_PAYMENT and mail.recipient_for(child.person) == TO
    guardians.undo(child, reason=WHY, by=manager)
    row = EnrolmentGuardian.objects.get(enrolment=child)
    assert (row.name, row.email, row.phone, row.authorised_at) == ("", "", "", None)
    assert guardians.missing(child) and mail.recipient_for(child.person) == ""
    assert not GuestLink.objects.filter(charge=child.charge, revoked_at=None).exists()
    old = {e.field: e.old_value for e in AuditEntry.objects.filter(action=guardians.UNDONE)}
    assert old["email"] == TO and set(old) == {"authorised_at", "name", "email", "phone"}
    # Tornar a registrar el mateix representant li envia un enllaç nou.
    guests.record_guardian(child, GUARDIAN, by=manager)
    assert not guardians.missing(child)
    link = GuestLink.objects.get(charge=child.charge, replaced_by=None)
    assert link.revoked_at is None


def test_only_the_desk_undoes_the_one_with_the_data_of_the_representative(
    login_as,
    child,
    make_admin,  # noqa: F811
):
    keeper = make_admin(R.EQUIPMENT_MANAGER)
    Activity.objects.filter(pk=child.activity_id).update(responsible=keeper.person)
    with pytest.raises(Http404):
        guardians.undo(fresh(child), reason=WHY, by=keeper)
    assert login_as(keeper, AREA_ADMIN).get(manage(child)).status_code == 404


def test_the_erasure_also_reaches_what_the_log_says(manager, child, make_admin):  # noqa: F811
    guardians.undo(child, reason=WHY, by=manager)
    Enrolment.objects.filter(pk=child.pk).update(status=S.CANCELLED, cancelled_reason="Inventat")
    privacy.anonymise_person(child.person, by=make_admin(R.ADMINISTRATOR))
    entries = AuditEntry.objects.filter(target_type="activities.enrolmentguardian")
    kept = " ".join(str((e.old_value, e.new_value, e.reason)) for e in entries)
    assert entries.exists()
    for value in (*[v for v in GUARDIAN.values() if isinstance(v, str)], WHY):
        assert value not in kept
