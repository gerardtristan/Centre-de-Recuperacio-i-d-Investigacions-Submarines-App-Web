"""ENC-006 (b): assignar material a un participant i lliurar-lo, retornar-lo o marcar-lo com a no
fet servir (T-M03-08, 09 i 12; RN-M03-02 i 12; MT6, MT7 i MT10, per objecte). Només dades
inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import cancellation
from apps.activities.models import Activity
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover
from apps.equipment.models import DiveCentre, EquipmentAssignment, EquipmentItem

from .test_assignments import (  # noqa: F401 (fixtures)
    JUNE,
    jacket,
    keeper,
    kind,
    manager,
    outing,
    rented_jacket,
)

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_assignments")


def page(activity):
    return reverse("administration:equipment_activity_assignments", args=[activity.pk])


def test_the_keeper_assigns_delivers_and_returns(login_as, manager, keeper):  # noqa: F811
    activity, item = outing(manager), jacket(keeper)
    student = enrolled(activity, "Ana")
    client = login_as(keeper, AREA_ADMIN)
    assert activity.title in main_of(client.get(LIST).content.decode())
    html = main_of(client.get(page(activity)).content.decode())
    assert "Ana" in html and item.code in html  # la peça lliure surt al selector
    data = {"inscripcio": student.pk, "origen": "club", "peca": item.pk}
    assert client.post(page(activity), data).status_code == 303
    row = EquipmentAssignment.objects.get()
    assert (row.item, row.status) == (item, "planned")
    assert client.post(page(activity), {"lliura": row.pk}).status_code == 303
    row.refresh_from_db()
    assert row.status == "delivered"
    response = client.post(page(activity), {"retorna": row.pk, "revisio": "1"})
    assert response.status_code == 303
    row.refresh_from_db()
    item.refresh_from_db()
    assert (row.status, item.status) == ("returned", "in_review")
    assert AuditEntry.objects.filter(
        action="equipment.assignment_status_changed", old_value="delivered", new_value="returned"
    ).exists()


def test_a_piece_already_taken_those_days_says_it_clearly(login_as, manager, keeper):  # noqa: F811
    item = jacket(keeper)
    other = outing(manager)
    assignments.assign_club(enrolled(other, "Primer"), item, by=keeper)
    activity = outing(manager)  # els mateixos dies
    student = enrolled(activity, "Segon")
    client = login_as(keeper, AREA_ADMIN)
    data = {"inscripcio": student.pk, "origen": "club", "peca": item.pk}
    html = main_of(client.post(page(activity), data).content.decode())
    assert "Aquesta peça ja és assignada aquells dies." in html
    assert EquipmentAssignment.objects.count() == 1


def test_rented_and_own_and_not_used(login_as, manager, keeper):  # noqa: F811
    centre = DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)
    activity = outing(manager)
    student = enrolled(activity, "Ana")
    client = login_as(keeper, AREA_ADMIN)
    jacket_type = kind("Jaquet")
    rent = {"inscripcio": student.pk, "origen": "rented", "tipus": jacket_type.pk}
    html = main_of(client.post(page(activity), rent).content.decode())
    assert "Tria el centre" in html  # ni triat ni habitual del lloc
    assert client.post(page(activity), {**rent, "centre": centre.pk}).status_code == 303
    own = {"inscripcio": student.pk, "origen": "own", "tipus": kind("Aletes").pk}
    assert client.post(page(activity), own).status_code == 303
    rented = EquipmentAssignment.objects.get(origin="rented")
    assert rented.charge is None  # el cobrament del lloguer continua apagat (P-531)
    assert client.post(page(activity), {"no_fet_servir": rented.pk}).status_code == 303
    rented.refresh_from_db()
    assert rented.status == "not_used"
    # Una peça del club sense dir quina, no.
    html = main_of(client.post(page(activity), {**own, "origen": "club"}).content.decode())
    assert "Tria la peça" in html


def test_ca_m03_20_the_instructor_types_the_cost_and_sees_the_student_price(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
    make_admin,  # noqa: F811
):
    """ENC-032 (MT6b i C4): escriu el cost, veu el preu per a l'alumne i mai el marge."""
    centre, teacher = DiveCentre.objects.create(name="Centre inventat"), make_admin(R.INSTRUCTOR)
    rented_jacket(centre, keeper)  # tarifa: cost 10,00 i preu 12,00
    activity = outing(manager)
    a_session(manager, activity, JUNE, teacher.person)
    student = enrolled(activity, "Ana")
    client = login_as(teacher, AREA_ADMIN)
    assert "Cost del centre" in main_of(client.get(page(activity)).content.decode())
    data = {"inscripcio": student.pk, "origen": "rented", "tipus": kind("Jaquet").pk,
            "centre": centre.pk, "cost": "11,50"}  # fmt: skip
    assert client.post(page(activity), data).status_code == 303
    row = EquipmentAssignment.objects.get()
    assert (row.cost_cents, row.participant_price_cents) == (1150, 1200)
    cell = f"{page(activity)}?casella={student.pk}-{row.equipment_type_id}"  # ENC-150
    assert "12,00" in main_of(client.get(cell).content.decode())
    for url in (cell, page(activity)):
        html = main_of(client.get(url).content.decode())
        for hidden in ("11,50", "10,00", "0,50"):  # ni el cost ni el marge (MT12)
            assert hidden not in html
    # Un cost amb material del club o propi no vol dir res: ho diu i no desa res.
    own = {**data, "origen": "own"}
    html = main_of(client.post(page(activity), own).content.decode())
    assert "Només per al material llogat." in html
    assert EquipmentAssignment.objects.count() == 1


@pytest.mark.parametrize(
    ("removed", "shown", "hidden"),
    [
        ("equipment.rentals.adhoc", "Peça del club", "Cost del centre"),
        ("equipment.assignments.manage", "Cost del centre", "Peça del club"),
    ],
)
def test_the_form_follows_mt6_and_mt6b(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
    removed,
    shown,
    hidden,
):
    """La matriu s'edita des de l'app: amb un sol dels dos permisos, el formulari només ofereix
    el que aquell permís deixa fer."""
    centre = DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)
    activity = outing(manager)
    student = enrolled(activity, "Ana")
    RolePermission.objects.filter(role__code=R.EQUIPMENT_MANAGER, permission_code=removed).delete()
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(page(activity)).content.decode())
    assert shown in html and hidden not in html
    rent = {"inscripcio": student.pk, "origen": "rented", "tipus": kind("Jaquet").pk,
            "centre": centre.pk, "cost": "11,50"}  # fmt: skip
    assert client.post(page(activity), rent).status_code == 303
    adhoc = removed != "equipment.rentals.adhoc"
    assert EquipmentAssignment.objects.get().cost_cents == (1150 if adhoc else 1000)
    if adhoc:  # sense MT6 no hi ha assignació sense cost escrit ni material propi
        assert client.post(page(activity), {**rent, "cost": ""}).status_code == 200
        assert client.post(page(activity), {**rent, "origen": "own"}).status_code == 200
        assert EquipmentAssignment.objects.count() == 1


def test_an_assignment_of_another_activity_is_not_found(login_as, manager, keeper):  # noqa: F811
    activity, other = outing(manager), outing(manager)
    row = assignments.assign_own(enrolled(other), kind("Aletes"), by=keeper)
    client = login_as(keeper, AREA_ADMIN)
    assert client.post(page(activity), {"lliura": row.pk}).status_code == 404


def test_the_instructor_only_his_activities(login_as, manager, keeper, make_admin):  # noqa: F811
    teacher = make_admin(R.INSTRUCTOR)
    mine, other = outing(manager), outing(manager)
    a_session(manager, mine, JUNE, teacher.person)
    student = enrolled(mine, "Ana")
    item = jacket(keeper)
    client = login_as(teacher, AREA_ADMIN)
    html = main_of(client.get(LIST).content.decode())
    assert page(mine) in html and page(other) not in html
    assert client.get(page(other)).status_code == 404
    assert client.post(page(other), {"inscripcio": student.pk}).status_code == 404
    data = {"inscripcio": student.pk, "origen": "club", "peca": item.pk}
    assert client.post(page(mine), data).status_code == 303


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD])
def test_without_mt7_not_found(login_as, manager, keeper, make_admin, role):  # noqa: F811
    activity = outing(manager)
    student = enrolled(activity)
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(LIST).status_code == 404
    assert client.get(page(activity)).status_code == 404
    data = {"inscripcio": student.pk, "origen": "own", "tipus": kind("Aletes").pk}
    assert client.post(page(activity), data).status_code == 404
    assert not EquipmentItem.objects.exists() and not EquipmentAssignment.objects.exists()


def test_a_cancelled_activity_stays_listed_until_its_material_comes_back(
    login_as,
    manager,  # noqa: F811
    keeper,  # noqa: F811
):
    """ENC-032 (c): el material lliurat s'ha de retornar encara que l'activitat es cancel·li i no
    s'hagi enviat cap llista de lloguer; llavors no hi ha cap centre per avisar."""
    out, planned = outing(manager), outing(manager)
    Activity.objects.filter(pk__in=[out.pk, planned.pk]).update(status="open")
    row = assignments.assign_club(enrolled(out, "Ana"), jacket(keeper), by=keeper)
    handover.deliver(row, by=keeper)
    assignments.assign_club(enrolled(planned, "Biel"), jacket(keeper), by=keeper)
    for each in (out, planned):
        each.refresh_from_db()
        cancellation.cancel_activity(each, by=manager, reason="Mala mar inventada")
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(LIST).content.decode())
    assert page(out) in html and "Avisa el centre" not in html
    assert page(planned) not in html  # res per retornar: les previstes ja són lliures
    # La inscripció també és cancel·lada, però la fila hi és i es pot retornar.
    html = main_of(client.get(page(out)).content.decode())
    assert "Ana" in html and "Assigna material" not in html  # ja no hi ha a qui assignar-ne més
    assert client.post(page(out), {"retorna": row.pk}).status_code == 303
    row.refresh_from_db()
    assert row.status == "returned"
    assert page(out) not in main_of(client.get(LIST).content.decode())
