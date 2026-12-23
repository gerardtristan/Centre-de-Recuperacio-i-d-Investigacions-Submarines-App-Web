"""ENC-036 (MAN-46): el material típic d'una activitat concreta (RN-M03-17; MT5 sobre l'activitat).
Canviar-lo no toca les necessitats de qui ja està inscrit, el cost previst ni cap càrrec. Només
dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import enrolment
from apps.activities.models import Activity
from apps.activities.tests.helpers import (
    BEFORE_DEADLINE,
    a_member,
    an_open_outing,
    outing_type,
)
from apps.core.models import AuditEntry, Charge, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import needs, typical
from apps.equipment.models import ActivityTypicalEquipment, EquipmentNeed, EquipmentType, UsageRate

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_typical")


def kind(name):
    return EquipmentType.objects.get(name=name)


def field(name):
    return f"tipus_{kind(name).pk}"


def page(activity):
    return reverse("administration:equipment_activity_typical", args=[activity.pk])


def own(activity):
    rows = ActivityTypicalEquipment.objects.filter(activity=activity)
    return {row.equipment_type.name: row.quantity_per_participant for row in rows}


def changes(activity):
    rows = AuditEntry.objects.filter(
        action=typical.ACTIVITY_TYPICAL_CHANGED, target_id=str(activity.pk)
    )
    return [(e.field, e.old_value, e.new_value) for e in rows.order_by("pk")]


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def older(manager, keeper):
    """Una sortida oberta d'abans de la plantilla: no té llista pròpia."""
    outing = an_open_outing(manager)
    typical.set_template_line(kind("Jaquet"), 1, by=keeper, outing_type=outing_type())
    typical.set_template_line(kind("Ploms"), 2, by=keeper, outing_type=outing_type())
    return outing


def test_an_older_activity_already_follows_the_template(login_as, older):
    assert own(older) == {}
    client = login_as(a_member(), AREA_PERSONAL)
    html = client.get(reverse("activities:member_enrol", args=[older.pk])).content.decode()
    assert "Porto el meu" in html and "Jaquet" in html and "Ploms" in html


def test_saving_copies_the_template_and_stops_following_it(login_as, keeper, older):
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(page(older)).content.decode())
    assert older.title in html and "encara no té llista pròpia" in html
    assert client.post(page(older), {field("Jaquet"): "1", field("Ploms"): "2"}).status_code == 303
    assert own(older) == {"Jaquet": 1, "Ploms": 2}
    assert changes(older) == [("Jaquet", 0, 1), ("Ploms", 0, 2)]
    typical.set_template_line(kind("Jaquet"), 3, by=keeper, outing_type=outing_type())
    assert dict(typical.lines_for(older))[kind("Jaquet")] == 1
    assert "encara no té llista pròpia" not in main_of(client.get(page(older)).content.decode())


def test_one_change_keeps_the_rest_of_the_template(keeper, older):
    typical.set_activity_lines(older, {kind("Aletes"): 1, kind("Ploms"): 0}, by=keeper)
    assert own(older) == {"Aletes": 1, "Jaquet": 1}
    assert changes(older) == [
        ("Jaquet", 0, 1),
        ("Ploms", 0, 2),
        ("Aletes", 0, 1),
        ("Ploms", 2, 0),
    ]


def test_the_lines_come_in_the_same_order_after_a_change(keeper, manager):
    """Sense ordre, la base de dades en pot tornar primer la fila que no s'ha canviat."""
    outing = an_open_outing(manager)
    for name in ("Ploms", "Jaquet", "Aletes"):
        typical.set_activity_lines(outing, {kind(name): 1}, by=keeper)
    typical.set_activity_lines(outing, {kind("Aletes"): 2}, by=keeper)
    assert [t.name for t, _quantity in typical.lines_for(outing)] == ["Aletes", "Jaquet", "Ploms"]


def test_an_empty_list_is_refused_while_the_template_has_lines(login_as, keeper, older):
    client = login_as(keeper, AREA_ADMIN)
    response = client.post(page(older), {field("Jaquet"): "0", field("Ploms"): ""})
    assert response.status_code == 200
    assert "Deixa almenys un tipus" in main_of(response.content.decode())
    assert own(older) == {} and changes(older) == []


def test_without_a_template_the_last_line_can_go(keeper, manager):
    outing = an_open_outing(manager)
    typical.set_activity_lines(outing, {kind("Jaquet"): 1}, by=keeper)
    typical.set_activity_lines(outing, {kind("Jaquet"): 0}, by=keeper)
    assert typical.lines_for(outing) == []


def test_people_enrolled_costs_and_charges_do_not_change(keeper, manager):
    UsageRate.objects.create(
        equipment_type=kind("Ploms"), cost_per_day_cents=500, valid_from="2026-01-01"
    )
    typical.set_template_line(kind("Ploms"), 1, by=keeper, outing_type=outing_type())
    outing = an_open_outing(manager)
    before = Activity.objects.values().get(pk=outing.pk)
    assert before["material_cost_cents"] == 1000  # dos dies
    member = a_member()
    enrolment.enrol(
        outing, member.person, channel="account", actor=member, now=BEFORE_DEADLINE,
        answers={needs.SECTION_KEY: {f"need_{kind('Ploms').pk}": "need"}},
    )  # fmt: skip
    charges = list(Charge.objects.order_by("pk").values())
    typical.set_activity_lines(outing, {kind("Ploms"): 4, kind("Aletes"): 1}, by=keeper)
    # Només l'avís de la fitxa (ENC-056, P-1072 C); el cost i la resta, igual
    after = Activity.objects.values().get(pk=outing.pk)
    assert after == {**before, "material_cost_outdated": True}
    assert charges and list(Charge.objects.order_by("pk").values()) == charges
    assert [n.equipment_type.name for n in EquipmentNeed.objects.all()] == ["Ploms"]


@pytest.mark.parametrize("status", ["done", "closed", "cancelled"])
def test_a_finished_or_cancelled_activity_is_read_only(login_as, keeper, older, status):
    Activity.objects.filter(pk=older.pk).update(status=status, cancellation_reason="Inventat.")
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(page(older)).content.decode())
    assert "Desa" not in html and "Una activitat feta o cancel·lada no es canvia." in html
    response = client.post(page(older), {field("Jaquet"): "3"})
    assert response.status_code == 200 and own(older) == {}
    with pytest.raises(ValidationError):
        typical.set_activity_lines(older, {kind("Jaquet"): 3}, by=keeper)


def test_a_type_no_longer_active_stays_in_the_list(login_as, keeper, older):
    EquipmentType.objects.filter(name="Ploms").update(active=False)
    client = login_as(keeper, AREA_ADMIN)
    assert "Ploms" in main_of(client.get(page(older)).content.decode())
    client.post(page(older), {field("Jaquet"): "1", field("Ploms"): "2"})
    assert own(older) == {"Jaquet": 1, "Ploms": 2}


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD, R.INSTRUCTOR])
def test_without_mt5_not_found(login_as, make_admin, older, role):  # noqa: F811
    account = make_admin(role)
    client = login_as(account, AREA_ADMIN)
    assert client.get(page(older)).status_code == 404
    assert client.post(page(older), {field("Jaquet"): "1"}).status_code == 404
    with pytest.raises(Http404):
        typical.set_activity_lines(older, {kind("Jaquet"): 1}, by=account)
    assert own(older) == {}


def test_an_unknown_activity_is_not_found(login_as, keeper):
    url = reverse("administration:equipment_activity_typical", args=[999999])
    assert login_as(keeper, AREA_ADMIN).get(url).status_code == 404


def test_the_activity_page_links_to_its_material_only_with_mt5(login_as, make_admin, older):  # noqa: F811
    detail = reverse("administration:activity_detail", args=[older.pk])
    client = login_as(make_admin(R.COURSES_MANAGER), AREA_ADMIN)
    assert page(older) in client.get(detail).content.decode()
    assert detail in main_of(client.get(page(older)).content.decode())
    RolePermission.objects.filter(
        role__code=R.COURSES_MANAGER, permission_code="equipment.typical.manage"
    ).delete()
    assert page(older) not in client.get(detail).content.decode()
    assert client.get(page(older)).status_code == 404


def test_the_equipment_manager_finds_the_activities_in_the_material_page(
    login_as, keeper, older, manager
):
    """No té AC7: no pot obrir la fitxa de l'activitat i hi arriba des de «Material típic»."""
    typical.set_activity_lines(older, {kind("Aletes"): 1}, by=keeper)
    past = an_open_outing(manager, title="Sortida d'un altre dia")
    Activity.objects.filter(pk=past.pk).update(starts_on="2026-01-10", ends_on="2026-01-10")
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(LIST).content.decode())
    assert page(older) in html and "Aletes × 1" in html and "Llista pròpia" in html
    assert page(past) not in html
    inside = main_of(client.get(page(older)).content.decode())
    assert reverse("administration:activity_detail", args=[older.pk]) not in inside
