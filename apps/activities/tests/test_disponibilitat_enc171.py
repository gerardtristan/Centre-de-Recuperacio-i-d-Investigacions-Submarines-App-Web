# ruff: noqa: F811
"""ENC-171 (a) (decisions 134 i 141; RN-M02-73): quan pot cada instructor. Dades inventades."""

import datetime

import pytest
from django.db import models
from django.http import Http404
from django.utils import timezone

from apps.accounts.models import Account
from apps.activities import availability
from apps.activities.models import InstructorAvailability
from apps.core import privacy
from apps.core.audit_labels import ACTION_LABELS
from apps.core.models import AccountRole, AuditEntry, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .test_attendance import manager  # noqa: F401 (fixture)
from .test_calendari_enc165 import MONDAY
from .test_reassignar_enc165 import teacher

pytestmark = pytest.mark.django_db
R = Role.Code
DAY = datetime.timedelta(days=1)


def said(person, can=True, day=MONDAY, until=None, hours=None, weekly=False):
    start, end = (datetime.time(h) for h in hours) if hours else (None, None)
    return InstructorAvailability.objects.create(
        person=person, can=can, starts_on=day, ends_on=until or (None if weekly else day),
        weekly=weekly, starts_at=start, ends_at=end,
    )  # fmt: skip


def at(hour, day=MONDAY):
    return timezone.make_aware(datetime.datetime.combine(day, datetime.time(hour)))


def answer(person, first, last, day=MONDAY):
    return availability.state(availability.rows_of(person), at(first, day), at(last, day))


def account_of(person):
    return Account.objects.get(person=person, kind="admin")


def test_each_instructor_only_changes_her_own(manager, make_admin):
    """Criteri 6 al servei: la d'un company és «no trobat», com una que no existeix."""
    laia, oriol = teacher("Laia"), teacher("Oriol")
    row, day = said(oriol, can=False), {"can": True, "starts_on": MONDAY}
    secretary = make_admin(R.SECRETARY)
    for account in (account_of(laia), secretary):
        for person in (oriol, secretary.person):
            with pytest.raises(Http404):
                availability.add(person, by=account, **day)
        for pk in (row.pk, 987654):
            with pytest.raises(Http404):
                availability.remove(pk, by=account)
    with pytest.raises(Http404):  # qui gestiona activitats, només la de qui fa classe
        availability.add(secretary.person, by=manager, **day)
    assert list(InstructorAvailability.objects.all()) == [row]


def test_the_log_says_who_did_it_for_her_and_nothing_else(manager):
    laia = teacher("Laia")
    before = AuditEntry.objects.count()
    availability.add(laia, by=account_of(laia), can=False, starts_on=MONDAY)
    assert AuditEntry.objects.count() == before  # la seva no hi queda
    availability.add(laia, by=manager, can=False, starts_on=MONDAY + DAY)
    entry = AuditEntry.objects.get(action=availability.CHANGED)
    assert (entry.actor_account_id, entry.target_id) == (manager.pk, str(laia.pk))
    assert not entry.details and "2027" not in f"{entry.old_value}{entry.new_value}{entry.reason}"
    assert availability.CHANGED in ACTION_LABELS


def test_there_is_nowhere_to_say_why():
    """Ordre del propietari (decisió 141, límit 3): ni al model ni al servei."""
    texts = (models.CharField, models.TextField, models.JSONField, models.FileField)
    fields = InstructorAvailability._meta.get_fields()
    assert not [f.name for f in fields if isinstance(f, texts)]
    names = {"person", "can", "starts_on", "ends_on", "weekly", "starts_at", "ends_at"}
    assert {f.name for f in fields} == names | {"id"}
    with pytest.raises(TypeError):  # el servei tampoc no l'accepta
        laia = teacher("Laia")
        availability.add(laia, by=account_of(laia), can=False, starts_on=MONDAY, reason="Un motiu")


def test_no_beats_yes_and_a_part_is_not_the_whole(db):
    laia = teacher("Laia")
    said(laia, hours=(9, 12))
    assert answer(laia, 9, 12) == availability.CAN
    assert answer(laia, 11, 13) == availability.UNSAID  # només en part
    said(laia, hours=(12, 14))
    assert answer(laia, 11, 13) == availability.CAN  # dues files seguides
    said(laia, can=False, hours=(10, 11))
    assert answer(laia, 9, 12) == availability.CANNOT
    assert answer(laia, 11, 13) == availability.CAN  # comença quan l'altra acaba


def test_several_days_and_a_week_with_an_end(db):
    laia = teacher("Laia")
    said(laia, can=False, until=MONDAY + 4 * DAY)  # unes vacances
    assert answer(laia, 9, 10, MONDAY + 4 * DAY) == availability.CANNOT
    assert answer(laia, 9, 10, MONDAY + 5 * DAY) == availability.UNSAID
    said(laia, weekly=True, day=MONDAY + 5 * DAY, until=MONDAY + 12 * DAY)
    assert answer(laia, 9, 10, MONDAY + 12 * DAY) == availability.CAN
    assert answer(laia, 9, 10, MONDAY + 13 * DAY) == availability.UNSAID
    assert answer(laia, 9, 10, MONDAY + 19 * DAY) == availability.UNSAID


def test_the_past_is_deleted_after_the_days_of_the_setting(db):
    laia, gone = teacher("Laia"), teacher("Oriol")
    kept = MONDAY - 90 * DAY
    old, recent = said(laia, day=kept - DAY), said(laia, day=kept)
    trip = said(laia, day=kept - 5 * DAY, until=kept)
    weekly = said(laia, weekly=True, day=kept - 10 * DAY)
    over = said(laia, weekly=True, day=kept - 6 * DAY, until=kept)  # el dia següent ja no hi cap
    his = said(gone)
    AccountRole.objects.filter(admin_account__person=gone).update(removed_at=timezone.now())
    assert availability.purge(today=MONDAY) == 3
    left = set(InstructorAvailability.objects.values_list("pk", flat=True))
    assert left == {recent.pk, trip.pk, weekly.pk} and not {old.pk, over.pk, his.pk} & left
    weekly.refresh_from_db()
    assert weekly.starts_on == kept + 4 * DAY  # el mateix dia de la setmana, sense el passat
    Setting.objects.filter(key=availability.KEEP_KEY).update(initial_value=30)
    assert availability.purge(today=MONDAY) == 2


def test_gdpr_the_copy_has_it_and_erasure_deletes_it(make_admin):
    laia, oriol = teacher("Laia"), teacher("Oriol")
    said(laia, can=False, hours=(9, 12)), said(oriol)
    copy = privacy.export_person(laia)["activitats"]["disponibilitat_com_a_instructor"]
    assert [(row["pot"], row["des_del_dia"]) for row in copy] == [(False, MONDAY)]
    admin = make_admin(R.ADMINISTRATOR)
    before = privacy.describe(oriol)
    InstructorAvailability.objects.filter(person=oriol).delete()
    assert privacy.describe(oriol) == before  # qui aprova l'esborrat tampoc no ho sap
    said(oriol)
    privacy.anonymise_person(laia, by=admin)
    assert list(InstructorAvailability.objects.values_list("person", flat=True)) == [oriol.pk]
