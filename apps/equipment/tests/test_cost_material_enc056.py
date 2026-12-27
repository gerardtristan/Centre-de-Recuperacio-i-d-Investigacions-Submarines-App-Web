"""ENC-056 (P-1072 C, decisió 130; RN-M02-43; CA-M02-62): si el material de l'activitat canvia, el
cost previst no es mou sol; la fitxa n'avisa i qui té AC23 el torna a calcular. Dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import duplicate, material_cost, services
from apps.activities.models import Activity, OutingType
from apps.activities.tests.helpers import STARTS, a_place, an_open_outing, outing_type
from apps.core.models import AuditEntry, Charge, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import places, typical
from apps.equipment.models import CentreRate, DiveCentre, EquipmentType, UsageRate

pytestmark = pytest.mark.django_db
R = Role.Code
NOTICE = "El material de l'activitat ha canviat."
BUTTON = "Sí, recalcula'l"


def kind(name):
    return EquipmentType.objects.get(name=name)


def fresh(activity):
    return Activity.objects.get(pk=activity.pk)


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def outing(manager, keeper):
    """Una sortida seva d'un dia amb un jaquet (5,00 €) per participant a la llista i al cost."""
    for name, cents in (("Jaquet", 500), ("Ploms", 100)):
        UsageRate.objects.create(
            equipment_type=kind(name), cost_per_day_cents=cents,
            valid_from=datetime.date(2020, 1, 1),
        )  # fmt: skip
    typical.set_template_line(kind("Jaquet"), 1, by=keeper, outing_type=outing_type())
    outing = an_open_outing(manager, responsible=manager.person, ends_on=STARTS)
    assert (outing.material_cost_cents, outing.material_cost_outdated) == (500, False)
    return outing


@pytest.fixture
def changed(outing, keeper):
    typical.set_activity_lines(outing, {kind("Ploms"): 2}, by=keeper)
    return fresh(outing)


def a_copy(activity, by):
    """El cost de la còpia, tal com queda a la base de dades i a l'objecte que torna el servei."""
    copy = duplicate.duplicate(activity, datetime.date(2028, 6, 13), by=by)
    cost = [getattr(copy, name) for name in material_cost.SAVED]
    assert cost == [getattr(fresh(copy), name) for name in material_cost.SAVED]
    return tuple(cost)


def detail(activity):
    return reverse("administration:activity_detail", args=[activity.pk])


def shown(client, activity):
    return main_of(client.get(detail(activity)).content.decode()).replace("&#x27;", "'")


def test_a_change_leaves_the_cost_and_says_what_it_would_be(changed):
    assert changed.material_cost_cents == 500
    assert material_cost.new_cost(changed) == 700


def test_saving_the_same_list_or_going_back_says_nothing(outing, keeper):
    typical.set_activity_lines(outing, {kind("Jaquet"): 1}, by=keeper)
    assert not fresh(outing).material_cost_outdated
    typical.set_activity_lines(outing, {kind("Jaquet"): 3}, by=keeper)
    typical.set_activity_lines(outing, {kind("Jaquet"): 1}, by=keeper)
    assert material_cost.new_cost(fresh(outing)) is None


def test_another_price_without_a_change_of_material_says_nothing(outing):
    UsageRate.objects.filter(equipment_type=kind("Jaquet")).update(cost_per_day_cents=900)
    assert material_cost.new_cost(fresh(outing)) is None


def test_the_template_only_touches_who_follows_it(outing, manager, keeper):
    typical.set_template_line(kind("Jaquet"), 0, by=keeper, outing_type=outing_type())
    follower = an_open_outing(manager, ends_on=STARTS)  # sense plantilla: cap línia pròpia
    assert follower.material_cost_cents == 0
    typical.set_template_line(kind("Ploms"), 1, by=keeper, outing_type=outing_type())
    assert material_cost.new_cost(fresh(follower)) == 100
    assert not fresh(outing).material_cost_outdated  # té la seva llista


def another_type():
    return OutingType.objects.get(name="Jornada oberta")


def test_another_type_of_outing_is_another_template(outing, manager, keeper):
    """Sense llista pròpia, el material el diu la plantilla del tipus (revisió del 23/12/2026)."""
    typical.set_template_line(kind("Jaquet"), 0, by=keeper, outing_type=outing_type())
    follower = an_open_outing(manager, ends_on=STARTS)  # sense plantilla: cap línia pròpia
    typical.set_template_line(kind("Ploms"), 1, by=keeper, outing_type=another_type())
    services.update_activity(follower, by=manager, outing_type=another_type())
    assert fresh(follower).material_cost_cents == 0
    assert material_cost.new_cost(fresh(follower)) == 100
    services.update_activity(follower, by=manager, outing_type=outing_type())
    assert material_cost.new_cost(fresh(follower)) is None  # torna enrere: el cost no varia


def test_another_type_with_the_same_material_says_nothing(outing, manager, keeper):
    """Encara que el cost s'hagi corregit a mà: el material no ha canviat."""
    typical.set_template_line(kind("Ploms"), 1, by=keeper, outing_type=another_type())
    typical.set_template_line(kind("Jaquet"), 0, by=keeper, outing_type=outing_type())
    plain = OutingType.objects.create(
        name="Sense plantilla (inventat)", default_department=outing_type().default_department
    )
    follower = an_open_outing(manager, responsible=manager.person, ends_on=STARTS)
    for activity, new_type in ((outing, another_type()), (follower, plain)):
        material_cost.set_material_cost(activity, 650, by=manager, note="Pactat (inventat)")
        services.update_activity(activity, by=manager, outing_type=new_type, title="Un altre títol")
        assert not fresh(activity).material_cost_outdated  # llista pròpia; mateixa plantilla


def test_a_manual_correction_takes_the_notice_away(changed, manager):
    material_cost.set_material_cost(changed, 650, by=manager, note="Pactat (inventat)")
    assert material_cost.new_cost(fresh(changed)) is None


def test_the_page_says_it_and_recalculates_with_the_old_value_in_the_log(
    login_as, changed, manager
):
    material_cost.set_material_cost(changed, 450, by=manager, note="Oferta (inventada)")
    material_cost.mark_outdated([changed.pk])
    client, charges = login_as(manager, AREA_ADMIN), Charge.objects.count()
    page = shown(client, changed)
    assert NOTICE in page and BUTTON in page
    assert "El cost previst és 4,50\xa0€ i ara seria 7,00\xa0€." in page
    assert client.post(detail(changed), {"recalcula": "700"}).status_code == 303
    after = fresh(changed)
    assert (after.material_cost_cents, after.standard_material_cost_cents) == (700, 700)
    assert (after.material_cost_note, after.material_cost_outdated) == ("", False)
    entry = AuditEntry.objects.filter(action=material_cost.MATERIAL_COST_CHANGED).latest("pk")
    assert (entry.old_value, entry.new_value, entry.actor_account) == (450, 700, manager)
    assert entry.reason == "Recalculat amb el material, les dates i el lloc d'ara"
    assert NOTICE not in shown(client, changed) and Charge.objects.count() == charges


@pytest.mark.parametrize("value", ["699", "", "-1", "x"])
def test_only_the_confirmed_amount_is_saved(login_as, changed, manager, value):
    client = login_as(manager, AREA_ADMIN)
    client.post(detail(changed), {"recalcula": value})
    assert fresh(changed).material_cost_cents == 500
    assert "El cost ha tornat a canviar." in client.get(detail(changed)).content.decode()


def test_who_only_sees_the_cost_has_no_button(login_as, make_admin, changed):  # noqa: F811
    president = make_admin(R.PRESIDENT)  # C7 sense AC23
    client = login_as(president, AREA_ADMIN)
    page = shown(client, changed)
    assert NOTICE in page and BUTTON not in page
    assert client.post(detail(changed), {"recalcula": "700"}).status_code == 404
    other = make_admin(R.COURSES_MANAGER)  # AC23, només de les seves activitats
    assert NOTICE not in shown(login_as(other, AREA_ADMIN), changed)
    for account in (president, other):
        with pytest.raises(Http404):
            material_cost.recalculate(changed, 700, by=account)
    assert fresh(changed).material_cost_cents == 500


def test_a_finished_activity_is_not_recalculated(changed, manager):
    Activity.objects.filter(pk=changed.pk).update(status=Activity.Status.DONE)
    assert material_cost.new_cost(fresh(changed)) is None
    with pytest.raises(ValidationError):
        material_cost.recalculate(changed, 700, by=manager)


# --- Les dates o el lloc (P-1231 B, decisió 131) --------------------------------------------------

MOVED = "Les dates o el lloc de l'activitat han canviat."


def test_p1231_longer_dates_move_the_cost_and_the_page_says_why(login_as, outing, manager):
    services.update_activity(outing, by=manager, title="Un altre títol")
    assert not fresh(outing).material_cost_moved
    services.update_activity(outing, by=manager, ends_on=STARTS + datetime.timedelta(days=1))
    after = fresh(outing)
    assert (after.material_cost_cents, after.material_cost_outdated) == (500, False)
    assert material_cost.new_cost(after) == 1000  # dos dies de jaquet
    client = login_as(manager, AREA_ADMIN)
    page = shown(client, outing)
    assert MOVED in page and NOTICE not in page and BUTTON in page
    assert client.post(detail(outing), {"recalcula": "1000"}).status_code == 303
    after = fresh(outing)
    assert (after.material_cost_cents, after.material_cost_moved) == (1000, False)
    assert MOVED not in shown(client, outing)


def test_p1231_another_place_has_another_centre_and_another_rate(outing, manager, keeper):
    place, centre = a_place(manager), DiveCentre.objects.create(name="Centre inventat")
    places.set_usual_centre(place, centre, by=manager)
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=kind("Jaquet"), cost_cents=800,
        member_price_cents=900, valid_from=datetime.date(2020, 1, 1), note="Inventada",
        created_by=keeper,
    )  # fmt: skip
    services.update_activity(outing, by=manager, place=place)
    assert fresh(outing).material_cost_moved
    assert material_cost.new_cost(fresh(outing)) == 800


def test_p1231_other_dates_with_the_same_cost_say_nothing(outing, manager):
    """Encara que el cost s'hagi corregit a mà: les dates noves no el mouen."""
    material_cost.set_material_cost(outing, 650, by=manager, note="Pactat (inventat)")
    day = STARTS + datetime.timedelta(days=7)
    services.update_activity(outing, by=manager, starts_on=day, ends_on=day)
    assert not fresh(outing).material_cost_moved
    assert material_cost.new_cost(fresh(outing)) is None


# --- RN-M02-44: la còpia torna a calcular el cost -------------------------------------------------


def test_a_copy_costs_what_its_own_material_costs(changed, manager):
    """Ni la correcció feta a mà a l'original, ni el motiu, ni l'avís passen a la còpia."""
    material_cost.set_material_cost(changed, 450, by=manager, note="Oferta (inventada)")
    material_cost.mark_outdated([changed.pk])
    before = Activity.objects.values().get(pk=changed.pk)
    assert a_copy(changed, manager) == (700, 700, "", False, False)
    assert Activity.objects.values().get(pk=changed.pk) == before


def test_a_copy_that_follows_the_template_costs_what_the_template_costs(outing, manager, keeper):
    typical.set_template_line(kind("Jaquet"), 0, by=keeper, outing_type=outing_type())
    original = an_open_outing(manager, ends_on=STARTS)  # sense plantilla: cap línia pròpia
    typical.set_template_line(kind("Ploms"), 3, by=keeper, outing_type=outing_type())
    before = fresh(original)
    assert (before.material_cost_cents, before.material_cost_outdated) == (0, True)
    assert a_copy(original, manager) == (300, 300, "", False, False)
