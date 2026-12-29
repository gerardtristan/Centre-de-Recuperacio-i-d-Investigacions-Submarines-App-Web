"""T-M03-06: el material d'una activitat, còpia de la llista per defecte en crear-la i de l'original
en duplicar-la (RN-M03-17; CA-M03-10). Les llistes, a `test_llistes_enc148`. Només dades
inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404

from apps.activities import extensions
from apps.activities.models import Activity, OutingType, Place
from apps.activities.tests.helpers import outing_data
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import access, typical
from apps.equipment.models import ActivityTypicalEquipment, EquipmentType
from apps.equipment.tests.helpers import default_line

pytestmark = pytest.mark.django_db


@pytest.fixture
def manager(make_admin):  # noqa: F811
    # MT5 de la matriu inicial (T-M03-18).
    return make_admin("equipment_manager")


@pytest.fixture
def place(manager):
    return Place.objects.create(name="Lloc de prova", created_by=manager)


def dive():
    return OutingType.objects.get(name="Sortida de busseig")


def kind(name):
    return EquipmentType.objects.get(name=name)


def lines(activity):
    return {
        (row.equipment_type.name, row.quantity_per_participant)
        for row in ActivityTypicalEquipment.objects.filter(activity=activity)
    }


def test_en_crear_l_activitat_es_copia_la_llista(place):
    default_line("Neoprè", 1, outing_type=dive())
    default_line("Ampolla", 2, outing_type=dive())
    activity = Activity.objects.create(**outing_data(place))
    assert lines(activity) == {("Neoprè", 1), ("Ampolla", 2)}
    assert set(typical.lines_for(activity)) == {(kind("Neoprè"), 1), (kind("Ampolla"), 2)}


def test_ca_m03_10_la_copia_te_el_material_de_l_original(manager, place):
    default_line("Neoprè", 1, outing_type=dive())
    original = Activity.objects.create(**outing_data(place))
    changes = {kind("Jaquet"): 1, kind("Neoprè"): 0, kind("Aletes"): 0}  # amb zero, es treu
    typical.set_activity_lines(original, changes, by=manager)
    copy = Activity.objects.create(**outing_data(place))  # en crear-la, la llista per defecte
    extensions.activity_duplicated.send(sender=Activity, original=original, copy=copy, by=manager)
    assert lines(copy) == {("Jaquet", 1)}
    assert str(ActivityTypicalEquipment.objects.get(activity=copy)) == "Jaquet × 1"


def test_una_copia_de_la_llista_no_es_repeteix(place):
    default_line("Neoprè", 1, outing_type=dive())
    activity = Activity.objects.create(**outing_data(place))
    activity.save()  # desar-la de nou no torna a copiar res
    assert ActivityTypicalEquipment.objects.filter(activity=activity).count() == 1


@pytest.mark.parametrize("quantity", [-1, 101, 1.5, True])
def test_quantitats_que_no_valen(manager, place, quantity):
    activity = Activity.objects.create(**outing_data(place))
    with pytest.raises(ValidationError):
        typical.set_activity_lines(activity, {kind("Aletes"): quantity}, by=manager)


def test_sense_mt5_no_es_toca(make_admin, place):  # noqa: F811
    secretary = make_admin("secretary")
    activity = Activity.objects.create(**outing_data(place))
    with pytest.raises(Http404):
        typical.set_activity_lines(activity, {kind("Aletes"): 1}, by=secretary)


def test_access_nomes_amb_un_codi_del_cataleg(make_admin):  # noqa: F811
    assert access.allowed(make_admin("administrator"), "equipment.no_existeix") is False
    with pytest.raises(Http404):
        access.require(make_admin("administrator"), "equipment.no_existeix")
