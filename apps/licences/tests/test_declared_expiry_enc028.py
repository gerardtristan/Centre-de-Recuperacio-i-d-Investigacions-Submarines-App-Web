"""El pas únic al 06 i la caducitat que ha declarat el soci (ENC-028; RN-M01-77, RN-M06-24 i 26).

La data declarada no és vigent per a ningú, però tampoc s'ha de perdre: ni en passar el registre,
ni en desfer el pas, ni a la comprovació diària (054). Només dades inventades.
"""

import datetime

import pytest

from apps.core import events
from apps.core.models import Event, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences import imports, reminders
from apps.licences.models import Licence
from apps.licences.services import current
from apps.members import licence_copy, licences
from apps.members.models import LicenceRecord
from apps.members.services import licence_record
from apps.members.tests.test_cards import make_member

D = datetime.date
DECLARED, CONFIRMED = D(2027, 9, 30), D(2027, 12, 31)
REASON = "Prova inventada"


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def records(annual):
    """Tres registres del 01: amb la data declarada pel soci, amb la data confirmada i sense."""

    def record(first, number, **fields):
        return LicenceRecord.objects.create(
            member=make_member(first, number=number, document=f"{number:08d}Z"),
            licence_type=annual.name, issued_on=D(2027, 1, 10), source="cluber", **fields,
        )  # fmt: skip

    return {
        "declared": record("Rita", 1, expires_on=DECLARED, expiry_declared=True),
        "confirmed": record("Anna", 2, expires_on=CONFIRMED),
        "unknown": record("Eva", 3),
    }


def move(admin):
    batch = imports.confirm(admin, reason=REASON)
    for event in Event.objects.filter(name=events.LICENCE_ISSUED):
        events.deliver(event.pk)
    return batch


def as_stored():
    return list(LicenceRecord.objects.order_by("pk").values())


def expiry_of(record):
    record.refresh_from_db()
    return record.expires_on, record.expiry_declared


def test_the_move_keeps_the_declared_date_still_unconfirmed(admin, records):
    move(admin)
    licence = Licence.objects.get(m01_record_ref=records["declared"].pk)
    assert (licence.expires_on, licence.expiry_confirmed) == (DECLARED, False)
    assert expiry_of(records["declared"]) == (DECLARED, True)
    assert records["declared"].licence_ref == licence.pk


def test_a_confirmed_and_an_unknown_date_move_as_before(admin, records):
    move(admin)
    licence = Licence.objects.get(m01_record_ref=records["confirmed"].pk)
    assert (licence.expires_on, licence.expiry_confirmed) == (CONFIRMED, True)
    assert expiry_of(records["confirmed"]) == (CONFIRMED, False)
    licence = Licence.objects.get(m01_record_ref=records["unknown"].pk)
    assert (licence.expires_on, licence.expiry_confirmed) == (None, False)
    assert expiry_of(records["unknown"]) == (None, False)


@pytest.mark.parametrize("checked", [False, True])
def test_undoing_the_move_leaves_the_records_exactly_as_they_were(admin, records, checked):
    before = as_stored()
    batch = move(admin)
    if checked:
        licence_copy.daily_check()
    imports.undo(batch, admin, reason=REASON)
    assert as_stored() == before


def test_the_daily_check_keeps_the_declared_date_until_the_06_confirms_one(admin, records):
    move(admin)
    assert licence_copy.daily_check()["corrected"] == 0
    assert expiry_of(records["declared"]) == (DECLARED, True)
    licence = Licence.objects.get(m01_record_ref=records["declared"].pk)
    imports.confirm_expiry(licence, D(2027, 10, 31), actor=admin)
    assert licence_copy.daily_check()["corrected"] == 1
    assert expiry_of(records["declared"]) == (D(2027, 10, 31), False)


def test_nobody_treats_the_declared_date_as_valid_after_the_move(admin, records):
    move(admin)
    record = records["declared"]
    licence = Licence.objects.get(m01_record_ref=record.pk)
    # L'esdeveniment i el 01: desconeguda, i la declarada només per mostrar-la.
    event = Event.objects.get(name=events.LICENCE_ISSUED, payload__licence=licence.pk)
    assert event.payload["expires_on"] is None
    info = licence_record(record.member.person)
    assert (info.expires_on, info.declared_expires_on) == (None, DECLARED)
    # El 06: pendent de confirmar, sense avís.
    found = current(licence.person, D(2027, 5, 10))
    assert (found.status, found.expires_on) == ("unconfirmed", None)
    assert licence not in reminders.due(DECLARED - datetime.timedelta(days=60))[60]
    # Cap de les dues confirmacions en bloc no l'agafa; la llista del 06 sí que la mostra.
    with pytest.raises(imports.NotPending):
        imports.confirm_in_bulk([licence.pk], 2027, actor=admin, today=D(2027, 5, 10))
    assert record not in licences.pending_records(admin)
    assert licence in imports.unconfirmed(admin)
