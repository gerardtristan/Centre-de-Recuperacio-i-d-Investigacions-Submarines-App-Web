"""ENC-148: llistes de material (RN-M03-17). Els criteris 1, 2, 3 i 6; el 5 és a
`test_llistes_migracio_enc148` i el 4, a `test_material_inscripcio_enc148`. Només dades
inventades."""

import threading

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.http import Http404

from apps.activities import enrolment, services
from apps.activities.models import OutingType
from apps.activities.tests.helpers import (
    BEFORE_DEADLINE,
    a_member,
    an_open_outing,
    an_outing,
    outing_type,
)
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import lists, typical
from apps.equipment.models import (
    ActivityTypicalEquipment,
    EquipmentList,
    EquipmentListLine,
    EquipmentType,
)
from conftest import CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db


def kind(name):
    return EquipmentType.objects.get(name=name)


def plain(lines):
    return {
        line.equipment_type.name: (line.is_required, line.quantity_per_participant)
        for line in lines
    }


def changes():
    rows = AuditEntry.objects.filter(action=lists.CHANGED).order_by("pk")
    return [(row.field, row.old_value, row.new_value) for row in rows]


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(Role.Code.EQUIPMENT_MANAGER)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def base(keeper):
    base = lists.create_list("Base (inventada)", by=keeper)
    lists.set_line(base, kind("Jaquet"), 1, by=keeper)
    lists.set_line(base, kind("Llanterna"), 1, by=keeper, is_required=False)
    return base


@pytest.fixture
def minka(keeper, base):
    minka = lists.create_list("MINKA (inventada)", by=keeper, based_on=base)
    lists.set_line(minka, kind("Boia"), 1, by=keeper)
    return minka


# --- Criteri 1: ni d'ella mateixa ni en cercle ----------------------------------------------------


def test_ca1_a_list_never_starts_from_itself_nor_in_a_circle(keeper, base, minka):
    third = lists.create_list("Tercera (inventada)", by=keeper, based_on=minka)
    for new_base in (base, minka, third):
        with pytest.raises(ValidationError, match="faria un cercle"):
            lists.update_list(base, by=keeper, name=base.name, based_on=new_base)
    base.refresh_from_db()
    assert base.based_on is None
    with pytest.raises(IntegrityError), transaction.atomic():
        EquipmentList.objects.filter(pk=base.pk).update(based_on=base)


def test_ca1_a_circle_in_the_database_hangs_nothing(base, minka):
    EquipmentList.objects.filter(pk=base.pk).update(based_on=minka)
    assert set(plain(lists.effective_lines(base))) == {"Jaquet", "Llanterna", "Boia"}


class TestTwoPeopleAtOnce(CommittedDataTestCase):
    def test_ca1_two_changes_at_once_make_no_circle(self):
        from apps.core.tests.e2e.conftest import make_admin as committed_admin

        keeper = committed_admin("material.alhora", "equipment_manager")
        one = lists.create_list("Una (inventada)", by=keeper)
        other = lists.create_list("Altra (inventada)", by=keeper)
        both, refused = threading.Barrier(2, timeout=20), []

        def change(what, new_base):
            both.wait()
            try:
                lists.update_list(what, by=keeper, name=what.name, based_on=new_base)
            except ValidationError as error:
                refused.extend(error.messages)

        run_together([lambda: change(one, other), lambda: change(other, one)])
        assert len(refused) == 1 and "faria un cercle" in refused[0]
        assert EquipmentList.objects.filter(based_on__isnull=False).count() == 1


# --- Criteri 2: el canvi arriba a la filla, i no a les activitats creades -------------------------


def test_ca2_a_change_reaches_the_child_and_no_existing_activity(keeper, manager, base, minka):
    lists.set_default(minka, by=keeper, outing_type=outing_type())
    before = an_outing(manager)
    lists.set_line(base, kind("Aletes"), 2, by=keeper)
    lists.set_line(base, kind("Jaquet"), 0, by=keeper)
    assert plain(lists.effective_lines(minka)) == {
        "Aletes": (True, 2), "Boia": (True, 1), "Llanterna": (False, 1),
    }  # fmt: skip
    old = {"Boia": (True, 1), "Jaquet": (True, 1), "Llanterna": (False, 1)}
    assert plain(typical.activity_lines(before)) == old
    after = an_outing(manager)
    assert plain(typical.activity_lines(after)) == plain(lists.effective_lines(minka))
    lists.set_default(None, by=keeper, outing_type=outing_type())
    assert plain(typical.activity_lines(before)) == old
    assert typical.activity_lines(an_outing(manager)) == []


# --- Criteri 3: el mateix element, un cop ---------------------------------------------------------


def test_ca3_the_same_type_comes_once_required_if_any_with_the_largest_amount(keeper, base, minka):
    lists.set_line(minka, kind("Jaquet"), 3, by=keeper, is_required=False)
    lists.set_line(minka, kind("Llanterna"), 1, by=keeper)
    lines = {line.equipment_type.name: line for line in lists.effective_lines(minka)}
    assert plain(lines.values()) == {
        "Boia": (True, 1), "Jaquet": (True, 3), "Llanterna": (True, 1),
    }  # fmt: skip
    assert lines["Jaquet"].sources == (minka, base)
    assert lines["Boia"].sources == (minka,)
    lists.set_line(minka, kind("Jaquet"), 0, by=keeper)  # la filla no treu el que rep
    assert plain(lists.effective_lines(minka))["Jaquet"] == (True, 1)


# --- Criteri 6: en ús, s'arxiva -------------------------------------------------------------------


def test_ca6_a_list_in_use_is_archived_and_nobody_loses_a_line(keeper, manager, base, minka):
    lists.set_default(base, by=keeper, outing_type=outing_type())
    with pytest.raises(ProtectedError):
        base.delete()
    lists.set_active(base, False, by=keeper)
    assert set(plain(lists.effective_lines(minka))) == {"Boia", "Jaquet", "Llanterna"}
    assert set(plain(typical.activity_lines(an_outing(manager)))) == {"Jaquet", "Llanterna"}
    # Qui ja la fa servir es pot desar igual; ningú de nou no la pot triar.
    base.refresh_from_db()
    lists.update_list(minka, by=keeper, name="MINKA 2 (inventada)", based_on=base)
    with pytest.raises(ValidationError, match="arxivada"):
        lists.create_list("Nova (inventada)", by=keeper, based_on=base)
    with pytest.raises(ValidationError, match="arxivada"):
        lists.set_default(
            base, by=keeper, outing_type=OutingType.objects.get(name="Jornada oberta")
        )
    lists.set_active(base, True, by=keeper)
    assert lists.create_list("Nova (inventada)", by=keeper, based_on=base)


# --- Un altre tipus d'activitat -------------------------------------------------------------------


@pytest.fixture
def two_types(keeper, base, minka):
    lists.set_default(base, by=keeper, outing_type=outing_type())
    other = OutingType.objects.get(name="Jornada oberta")
    lists.set_default(minka, by=keeper, outing_type=other)
    return other


def test_another_type_brings_its_list_only_if_nothing_was_touched(manager, two_types):
    outing = an_outing(manager)
    services.update_activity(outing, by=manager, outing_type=two_types)
    assert set(plain(typical.activity_lines(outing))) == {"Boia", "Jaquet", "Llanterna"}


def test_another_type_keeps_the_lines_changed_by_hand(keeper, manager, two_types):
    outing = an_outing(manager)
    typical.set_activity_lines(outing, {kind("Ploms"): 1}, by=keeper)
    services.update_activity(outing, by=manager, outing_type=two_types)
    assert set(plain(typical.activity_lines(outing))) == {"Jaquet", "Llanterna", "Ploms"}


def test_another_type_keeps_the_lines_once_someone_is_enrolled(manager, two_types):
    outing, member = an_open_outing(manager), a_member()
    enrolment.enrol(outing, member.person, channel="account", actor=member, now=BEFORE_DEADLINE)
    services.update_activity(outing, by=manager, outing_type=two_types)
    assert set(plain(typical.activity_lines(outing))) == {"Jaquet", "Llanterna"}


# --- Noms, permís i registre ----------------------------------------------------------------------


def test_names_are_needed_and_not_repeated(keeper, base):
    for name in ("", "   ", "x" * 151, "  BASE   (inventada) "):
        with pytest.raises(ValidationError):
            lists.create_list(name, by=keeper)
    with pytest.raises(ValidationError):
        lists.set_line(base, kind("Aletes"), 101, by=keeper)
    with pytest.raises(ValidationError):
        lists.set_default(base, by=keeper)
    with pytest.raises(IntegrityError), transaction.atomic():
        EquipmentListLine.objects.create(
            equipment_list=base, equipment_type=kind("Jaquet"), quantity_per_participant=1
        )


def test_every_change_is_recorded_with_the_value_before(keeper, base):
    assert changes() == [
        ("name", None, "Base (inventada)"),
        ("Jaquet", "0", "obligatori × 1"),
        ("Llanterna", "0", "opcional × 1"),
    ]
    lists.set_line(base, kind("Jaquet"), 1, by=keeper)  # el mateix: cap entrada
    lists.set_line(base, kind("Jaquet"), 0, by=keeper)
    lists.update_list(base, by=keeper, name="Nova base (inventada)", based_on=None)
    lists.set_active(base, False, by=keeper)
    lists.set_active(base, True, by=keeper)
    lists.set_default(base, by=keeper, outing_type=outing_type())
    assert changes()[3:] == [
        ("Jaquet", "obligatori × 1", "0"),
        ("name", "Base (inventada)", "Nova base (inventada)"),
        ("active", True, False),
        ("active", False, True),
        ("equipment_list", "Busseig", "Nova base (inventada)"),
    ]


def test_without_mt5_nothing_changes(make_admin, base):  # noqa: F811
    other = make_admin(Role.Code.SECRETARY)
    for change in (
        lambda: lists.create_list("Nova (inventada)", by=other),
        lambda: lists.update_list(base, by=other, name="Nova", based_on=None),
        lambda: lists.set_active(base, False, by=other),
        lambda: lists.set_line(base, kind("Jaquet"), 0, by=other),
        lambda: lists.set_default(base, by=other, outing_type=outing_type()),
    ):
        with pytest.raises(Http404):
            change()


def test_a_copy_keeps_what_is_optional(keeper, manager, base):
    from apps.activities import duplicate

    lists.set_default(base, by=keeper, outing_type=outing_type())
    original = an_outing(manager)
    typical.set_activity_lines(original, {kind("Jaquet"): (2, False)}, by=keeper)
    copy = duplicate.duplicate(original, original.starts_on.replace(year=2028), by=manager)
    assert plain(typical.activity_lines(copy)) == {"Jaquet": (False, 2), "Llanterna": (False, 1)}
    assert ActivityTypicalEquipment.objects.filter(activity=copy).count() == 2
