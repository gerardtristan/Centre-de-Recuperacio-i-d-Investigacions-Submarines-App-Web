"""P-1348 B (decisió 139): la migració 0017 posa «Busseig» als tipus d'activitat de busseig que no
tenen cap llista, i res més. Només dades inventades."""

from importlib import import_module
from types import SimpleNamespace

import pytest
from django.apps import apps
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.activities.models import OutingType
from apps.activities.tests.helpers import an_entry, an_outing, general
from apps.core import audit
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import lists, typical
from apps.equipment.models import EquipmentList, EquipmentListDefault
from conftest import CommittedDataTestCase

migration = import_module("apps.equipment.migrations.0017_busseig_by_default")
EDITOR = SimpleNamespace(connection=connection)
INITIAL = {"Jornada oberta", "Sèniors", "Sortida de busseig", "Sortida de medi ambient"}


def forwards():
    migration.forwards(apps, EDITOR)


def backwards():
    migration.backwards(apps, EDITOR)


def by_type(name="Busseig") -> set:
    rows = EquipmentListDefault.objects.filter(equipment_list__name=name)
    return set(rows.filter(outing_type__isnull=False).values_list("outing_type__name", flat=True))


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(Role.Code.EQUIPMENT_MANAGER)


def diving(name):
    return OutingType.objects.get(name=name)


@pytest.mark.django_db
def test_a_new_installation_has_busseig_on_the_diving_types_only():
    assert by_type() == INITIAL
    assert not EquipmentListDefault.objects.exclude(equipment_list__name="Busseig").exists()


@pytest.mark.django_db
def test_nothing_already_chosen_nor_created_changes(make_admin, keeper):  # noqa: F811
    manager = make_admin(Role.Code.COURSES_MANAGER)
    backwards()
    assert by_type() == set()
    outing, entry = an_outing(manager), an_entry(manager)
    own = lists.create_list("Pròpia (inventada)", by=keeper)
    lists.set_default(own, by=keeper, outing_type=diving("Sèniors"))
    lists.set_default(own, by=keeper, catalogue_entry=entry)
    # «Cap llista» també és una decisió, si algú l'ha pres a la pantalla.
    lists.set_default(own, by=keeper, outing_type=diving("Jornada oberta"))
    lists.set_default(None, by=keeper, outing_type=diving("Jornada oberta"))
    other_entry = an_entry(manager, name="Una altra fitxa inventada")
    OutingType.objects.create(name="Xerrada (inventada)", default_department=general(),
                              is_diving=False)  # fmt: skip

    forwards()

    assert by_type() == {"Sortida de busseig", "Sortida de medi ambient"}
    assert by_type(own.name) == {"Sèniors"}
    assert EquipmentListDefault.objects.get(catalogue_entry=entry).equipment_list == own
    assert not EquipmentListDefault.objects.filter(catalogue_entry=other_entry).exists()
    assert typical.activity_lines(outing) == []
    assert (
        len(typical.activity_lines(an_outing(manager, busseig=True))) == 14
    )  # la nova sí que la copia


@pytest.mark.django_db
def test_taking_all_the_material_out_before_the_lists_is_also_a_choice(keeper):
    """Abans de la 0016, el registre deia el nom del material, no el de cap llista."""
    backwards()
    audit.record(
        lists.CHANGED, actor=keeper, target=diving("Sèniors"), field="Jaquet", old=1, new=0
    )
    forwards()
    assert by_type() == INITIAL - {"Sèniors"}


@pytest.mark.django_db
def test_undoing_it_keeps_what_was_chosen_later(keeper):
    busseig = EquipmentList.objects.get(name="Busseig")
    own = lists.create_list("Pròpia (inventada)", by=keeper)
    lists.set_default(own, by=keeper, outing_type=diving("Sèniors"))
    lists.set_default(own, by=keeper, outing_type=diving("Jornada oberta"))
    lists.set_default(busseig, by=keeper, outing_type=diving("Jornada oberta"))  # triada a mà
    backwards()
    assert by_type() == {"Jornada oberta"} and by_type(own.name) == {"Sèniors"}
    forwards()
    assert by_type() == INITIAL - {"Sèniors"}


@pytest.mark.django_db
@pytest.mark.parametrize("change", [{"active": False}, {"name": "Una altra (inventada)"}])
def test_without_busseig_or_archived_it_does_nothing(change):
    backwards()
    EquipmentList.objects.filter(name="Busseig").update(**change)
    forwards()
    assert not EquipmentListDefault.objects.exists()


class TestTheMigration(CommittedDataTestCase):
    def test_back_and_forth(self):
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(leaves))
        MigrationExecutor(connection).migrate([("equipment", "0016_equipment_lists")])
        assert by_type() == set()
        MigrationExecutor(connection).migrate([("equipment", "0017_busseig_by_default")])
        assert by_type() == INITIAL
