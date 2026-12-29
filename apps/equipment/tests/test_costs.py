"""T-M03-27: el cost d'una unitat de cada línia (RN-M03-25; CA-M03-24), tal com arriba al cost de
material previst (RN-M09-06; ENC-149), que segueix sol la llista, les dates, el lloc i el tipus.
Només dades inventades."""

import datetime

import pytest
from django.db import IntegrityError, transaction

from apps.activities import duplicate, extensions, services
from apps.activities.models import Activity, OutingType, Place
from apps.activities.tests.helpers import (
    STARTS,
    a_place,
    an_open_outing,
    outing_data,
    outing_type,
    without_busseig,
)
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import costs, places
from apps.equipment.models import (
    ActivityTypicalEquipment,
    CentreRate,
    DiveCentre,
    EquipmentType,
    PlaceUsualCentre,
    UsageRate,
)
from apps.equipment.tests.helpers import default_line
from apps.equipment.typical import set_activity_lines

pytestmark = pytest.mark.django_db
START = datetime.date(2027, 6, 14)


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin("administrator")


@pytest.fixture
def place(admin):
    return Place.objects.create(name="Lloc de prova", created_by=admin)


@pytest.fixture
def activity(place):
    # Una sortida d'un dia (14/6/2027), sense material.
    return without_busseig(Activity.objects.create(**outing_data(place)))


def suit():
    return EquipmentType.objects.get(name="Neoprè")


def typical(activity, quantity=1, equipment_type=None):
    return ActivityTypicalEquipment.objects.create(
        activity=activity,
        equipment_type=equipment_type or suit(),
        quantity_per_participant=quantity,
    )


def per_place(activity):
    """Sense ningú inscrit, el material obligatori d'una plaça."""
    cents, rest = divmod(costs.forecast_material_cost(activity).total_cents, activity.max_places)
    assert rest == 0
    return cents


def test_ca_m03_24_amb_la_tarifa_del_centre_habitual(activity, place, admin):
    typical(activity)
    centre = DiveCentre.objects.create(name="Centre A")
    PlaceUsualCentre.objects.create(place=place, centre=centre, changed_by=admin)
    CentreRate.objects.create(centre=centre, label="Equip complet", equipment_type=suit(),
                              cost_cents=2500, member_price_cents=3000, valid_from=START,
                              created_by=admin)  # fmt: skip
    assert per_place(activity) == 2500


def test_ca_m03_24_sense_tarifa_el_cost_d_us_per_dies(activity):
    typical(activity)
    UsageRate.objects.create(equipment_type=suit(), cost_per_day_cents=200, valid_from=START)
    assert per_place(activity) == 200
    Activity.objects.filter(pk=activity.pk).update(ends_on=START + datetime.timedelta(days=1))
    activity.refresh_from_db()
    assert per_place(activity) == 400  # dos dies


def test_ca_m03_24_sense_material_tipic_zero(activity):
    assert per_place(activity) == 0
    assert extensions.material_forecast(activity).total_cents == 0  # el calculador, registrat al 02


def test_sense_cost_d_us_vigent_zero_i_es_suma_per_linia(activity):
    typical(activity, quantity=2)
    typical(activity, equipment_type=EquipmentType.objects.get(name="Ampolla"))
    UsageRate.objects.create(
        equipment_type=suit(), cost_per_day_cents=150, valid_from=START + datetime.timedelta(days=1)
    )  # encara no vigent
    assert per_place(activity) == 0
    UsageRate.objects.create(equipment_type=suit(), cost_per_day_cents=100, valid_from=START)
    assert per_place(activity) == 200  # 2 × 100 × 1; l'ampolla, 0


def test_un_curs_fa_servir_el_material_de_la_seva_fitxa(place):
    from apps.activities.models import TrainingCatalogueEntry

    data = outing_data(place, kind=Activity.Kind.COURSE, outing_type=None, place=None)
    entry = TrainingCatalogueEntry.objects.create(
        kind="course",
        name="Curs inventat",
        default_places=8,
        price_member_cents=0,
        price_non_member_cents=0,
        department=data["department"],
    )
    default_line("Neoprè", catalogue_entry=entry)
    course = Activity.objects.create(**{**data, "catalogue_entry": entry})
    UsageRate.objects.create(equipment_type=suit(), cost_per_day_cents=300, valid_from=START)
    assert per_place(course) == 300  # sense lloc: el cost d'ús


def test_the_forecast_follows_the_material_the_dates_the_place_and_the_type(admin):
    """El que abans demanava recalcular a mà (P-1072 i P-1231, substituïdes a la decisió 138)."""
    for name, cents in (("Jaquet", 500), ("Ploms", 100)):
        UsageRate.objects.create(
            equipment_type=EquipmentType.objects.get(name=name), cost_per_day_cents=cents,
            valid_from=datetime.date(2020, 1, 1),
        )  # fmt: skip
    jacket, weights = (EquipmentType.objects.get(name=n) for n in ("Jaquet", "Ploms"))
    open_day = OutingType.objects.get(name="Jornada oberta")
    default_line("Jaquet", 1, outing_type=outing_type())
    default_line("Ploms", 1, outing_type=open_day)
    outing = an_open_outing(admin, responsible=admin.person, ends_on=STARTS)

    def cost():
        return per_place(Activity.objects.get(pk=outing.pk))

    assert cost() == 500
    services.update_activity(outing, by=admin, outing_type=open_day)
    assert cost() == 100  # les línies encara eren les inicials
    services.update_activity(outing, by=admin, outing_type=outing_type())
    set_activity_lines(outing, {weights: 2}, by=admin)
    assert cost() == 700
    services.update_activity(outing, by=admin, ends_on=STARTS + datetime.timedelta(days=1))
    assert cost() == 1400
    place, centre = a_place(admin), DiveCentre.objects.create(name="Centre inventat")
    places.set_usual_centre(place, centre, by=admin)
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=800,
        member_price_cents=900, valid_from=datetime.date(2020, 1, 1), note="Inventada",
        created_by=admin,
    )  # fmt: skip
    services.update_activity(outing, by=admin, place=place)
    assert cost() == 1200  # 800 del centre i dos dies de ploms
    # La còpia costa el que costa el seu material, no la llista d'avui (RN-M02-44).
    default_line("Jaquet", 0, outing_type=outing_type())
    assert per_place(duplicate.duplicate(outing, datetime.date(2028, 6, 13), by=admin)) == 1200


def test_restriccions(activity):
    assert str(typical(activity)) == "Neoprè × 1"
    rate = UsageRate.objects.create(equipment_type=suit(), cost_per_day_cents=1, valid_from=START)
    assert str(rate) == "Neoprè: 1 c/dia"
    with pytest.raises(IntegrityError), transaction.atomic():
        UsageRate.objects.create(equipment_type=suit(), cost_per_day_cents=2, valid_from=START)
