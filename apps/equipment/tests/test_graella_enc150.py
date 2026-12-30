"""ENC-150 (decisió 134): la graella de la pestanya «Material» d'una activitat. Cada cel·la diu què
va demanar la persona i d'on surt el que té; des d'una cel·la s'assigna, es lliura i es retorna.
Només dades inventades."""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, grid, handover, inventory, rentals
from apps.equipment.models import (
    ActivityTypicalEquipment,
    DiveCentre,
    EquipmentAssignment,
    EquipmentNeed,
)
from apps.equipment.views_assignments import _with_material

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


def page(activity, cell=""):
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    return f"{url}?casella={cell}" if cell else url


def key(enrolment, name="Jaquet"):
    return f"{enrolment.pk}-{kind(name).pk}"


def asks(activity, *names, quantity=1, required=True):
    for name in names:
        ActivityTypicalEquipment.objects.create(
            activity=activity, equipment_type=kind(name), quantity_per_participant=quantity,
            is_required=required,
        )  # fmt: skip


def says(enrolment, name="Jaquet", *, own=False, size=""):
    return EquipmentNeed.objects.create(
        enrolment=enrolment, equipment_type=kind(name), brings_own=own, size=size
    )


def cells(activity):
    """{(participant, tipus): cel·la}."""
    found = grid.build(activity, _with_material(activity))
    return {
        (person["enrolment"].person.first_name, cell["type"].name): cell
        for person in found["people"]
        for cell in person["cells"]
    }


def words(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_each_cell_says_what_was_asked_and_where_it_comes_from(manager, keeper):  # noqa: F811
    activity = outing(manager)
    asks(activity, "Jaquet", "Aletes")
    centre = DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)
    club, rent, own, waits, silent = (
        enrolled(activity, name) for name in ("Ana", "Biel", "Carla", "Dora", "Emma")
    )
    for enrolment in (club, rent, waits):
        says(enrolment, size="M")
    says(own, own=True)
    says(own, "Tub", own=True)  # no és a la llista de l'activitat: té columna igual
    item = jacket(keeper)
    assignments.assign_club(club, item, by=keeper)
    assignments.assign_rented(rent, kind("Jaquet"), centre, by=keeper)
    found = cells(activity)
    states = {name: found[name, "Jaquet"]["state"] for name in ("Ana", "Biel", "Carla", "Dora")}
    assert states == {"Ana": "assigned", "Biel": "assigned", "Carla": "own", "Dora": "missing"}
    # Qui no va contestar no en porta: «sense resposta», mai «propi».
    assert found["Emma", "Jaquet"]["state"] == found["Ana", "Aletes"]["state"] == "unanswered"
    assert (found["Carla", "Tub"]["state"], found["Ana", "Tub"]["state"]) == ("own", "none")
    assert found["Ana", "Jaquet"]["rows"][0].item == item
    assert found["Biel", "Jaquet"]["rows"][0].centre == centre
    # El mateix, en la forma de la peça de la graella.
    shown = {
        file["nom"].split()[0]: [(c["estat"], c["detall"], c["nota"]) for c in file["celles"]]
        for file in grid.piece(grid.build(activity, _with_material(activity)), False)["files"]
    }
    code = f"{item.code} · M"
    silence, nothing = ("sense_resposta", "", ""), ("no_demanat", "", "")
    assert shown["Ana"][1] == ("club", code, "Prevista") and shown["Ana"][2] == nothing
    assert shown["Biel"][1] == ("centre", "Centre inventat · M", "Prevista")
    assert shown["Carla"] == [silence, ("propi", "", ""), ("propi", "", "")]
    assert shown["Dora"][1] == ("per_assignar", "talla M", "") and shown["Emma"][1] == silence


def test_an_optional_thing_nobody_asked_for_is_not_a_silence(manager, keeper):  # noqa: F811
    """ENC-148: qui no marca un opcional no el demana; qui el marca, el necessita."""
    activity = outing(manager)
    asks(activity, "Jaquet", quantity=2, required=False)
    wants, _not, given = (enrolled(activity, name) for name in ("Ana", "Biel", "Carla"))
    says(wants, size="M")
    assignments.assign_club(given, jacket(keeper), by=keeper)
    found = cells(activity)
    assert {who: cell["state"] for (who, _kind), cell in found.items()} == {
        "Ana": "missing", "Biel": "none", "Carla": "assigned",
    }  # fmt: skip
    assert found["Ana", "Jaquet"]["wanted"] == 2
    shown = grid.piece(grid.build(activity, _with_material(activity)), False)["files"]
    assert [file["celles"][0]["estat"] for file in shown] == ["per_assignar", "no_demanat", "club"]
    assert "No el demana" in shown[2]["celles"][0]["nota"]


def test_the_material_of_a_reinforcement_class_does_not_cover_the_activity(manager, keeper):  # noqa: F811
    activity = outing(manager)
    student = enrolled(activity, "Ana")
    says(student, size="M")
    session = a_session(manager, activity, JUNE)
    session.reinforcement_for = student
    session.save()
    assignments.assign_club(student, jacket(keeper), by=keeper, session=session)
    cell = cells(activity)["Ana", "Jaquet"]
    assert cell["state"] == "missing" and len(cell["rows"]) == 1


def test_who_cancelled_only_stays_for_what_has_to_come_back(manager, keeper):  # noqa: F811
    activity = outing(manager)
    asks(activity, "Jaquet", "Aletes")
    student = enrolled(activity, "Ana")
    says(student, "Aletes")
    handover.deliver(assignments.assign_club(student, jacket(keeper), by=keeper), by=keeper)
    Enrolment.objects.filter(pk=student.pk).update(
        status=Enrolment.Status.CANCELLED, cancelled_reason="No pot venir (inventat)."
    )
    found = cells(activity)
    assert found["Ana", "Jaquet"]["state"] == "assigned"
    assert found["Ana", "Aletes"]["state"] == "none"  # ja no se li pot assignar


def test_the_grid_writes_it_in_words(login_as, manager, keeper):  # noqa: F811
    activity = outing(manager)
    asks(activity, "Jaquet")
    waits, silent, own = (enrolled(activity, name) for name in ("Ana", "Biel", "Carla"))
    says(waits, size="S")
    says(own, own=True)
    client = login_as(keeper, AREA_ADMIN)
    text = words(main_of(client.get(page(activity)).content.decode()))
    assert "Per assignar talla S : Jaquet, Ana Prova" in text
    assert "Sense resposta : Jaquet, Biel Prova" in text
    assert "Propi : Jaquet, Carla Prova" in text


def test_a_cell_assigns_delivers_and_returns(login_as, manager, keeper):  # noqa: F811
    activity = outing(manager)
    student, other = enrolled(activity, "Ana"), enrolled(activity, "Biel")
    says(student, size="L")
    medium, large = jacket(keeper), jacket(keeper, "L")
    client = login_as(keeper, AREA_ADMIN)
    url = page(activity, key(student))
    html = main_of(client.get(url).content.decode())
    assert "talla L" in html and "data-dialeg-contingut" in html
    assert html.index(large.code) < html.index(medium.code)  # la talla que va demanar, primer
    data = {"inscripcio": student.pk, "tipus": kind("Jaquet").pk, "origen": "club"}
    html = main_of(client.post(url, data).content.decode())
    assert "Tria la peça del club." in html and "data-dialeg-contingut" in html
    # Ni un altre participant ni una peça d'un altre tipus: la casella és d'aquest.
    fins = inventory.create_item(equipment_type=kind("Aletes"), by=keeper, size="40")
    assert client.post(url, {**data, "peca": fins.pk}).status_code == 200
    assert client.post(url, {**data, "inscripcio": other.pk, "peca": large.pk}).status_code == 200
    assert not EquipmentAssignment.objects.exists()
    response = client.post(url, {**data, "peca": large.pk})
    assert response.status_code == 303
    assert response["Location"] == f"{page(activity)}#participant-{student.pk}"
    row = EquipmentAssignment.objects.get()
    assert (row.enrolment, row.item) == (student, large)
    for action, status in (("lliura", "delivered"), ("retorna", "returned")):
        assert f'name="{action}" value="{row.pk}"' in main_of(client.get(url).content.decode())
        assert client.post(url, {action: row.pk}).status_code == 303
        row.refresh_from_db()
        assert row.status == status


def test_a_cell_that_is_not_in_the_grid_is_not_found(login_as, manager, keeper):  # noqa: F811
    activity, other = outing(manager), outing(manager)
    student, stranger = enrolled(activity, "Ana"), enrolled(other, "Biel")
    says(student, size="M")
    client = login_as(keeper, AREA_ADMIN)
    assert client.get(page(activity, key(student))).status_code == 200
    for wrong in (key(stranger), key(student, "Aletes"), "x", ""):
        url = f"{page(activity)}?casella={wrong}"
        assert client.get(url).status_code == 404, wrong


def test_criterion_5_the_instructor_only_sees_his_sessions(login_as, manager, keeper, make_admin):  # noqa: F811
    teacher = make_admin(R.INSTRUCTOR)
    mine, other = outing(manager), outing(manager)
    a_session(manager, mine, JUNE, teacher.person)
    student, stranger = enrolled(mine, "Ana"), enrolled(other, "Biel")
    for enrolment in (student, stranger):
        says(enrolment, size="M")
    client = login_as(teacher, AREA_ADMIN)
    assert client.get(page(mine, key(student))).status_code == 200
    assert client.get(page(other)).status_code == 404
    assert client.get(page(other, key(stranger))).status_code == 404


def test_the_tab_only_shows_to_who_can_open_it(login_as, make_admin, manager, keeper):  # noqa: F811
    activity = outing(manager)
    detail = reverse("administration:activity_detail", args=[activity.pk])
    link = f'href="{page(activity)}"'
    html = main_of(login_as(manager, AREA_ADMIN).get(detail).content.decode())  # AC7 i MT7
    assert f"{link}>Material</a>" in html and 'aria-current="page">Resum</a>' in html
    html = main_of(login_as(manager, AREA_ADMIN).get(page(activity)).content.decode())
    assert f'{link} aria-current="page">Material</a>' in html and f'href="{detail}">Resum' in html
    without = make_admin(R.COURSES_MANAGER, without=("equipment.participants.view",))
    assert link not in main_of(login_as(without, AREA_ADMIN).get(detail).content.decode())


def test_the_rental_list_has_the_rentals_of_the_grid(manager, keeper):  # noqa: F811
    activity, centre = outing(manager), DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)
    people = [enrolled(activity, name) for name in ("Ana", "Biel", "Carla")]
    for student, size in zip(people, "SMM", strict=True):
        says(student, size=size)
        assignments.assign_rented(student, kind("Jaquet"), centre, by=keeper)
    listed = {
        (name, size): quantity
        for name, size, quantity, _refs in rentals.generate(activity, centre, by=keeper).lines
    }
    shown = {}
    for (_person, name), cell in cells(activity).items():
        for _row in cell["rows"]:
            place = (name, cell["need"].size)
            shown[place] = shown.get(place, 0) + 1
    assert listed == shown == {("Jaquet", "S"): 1, ("Jaquet", "M"): 2}


def test_the_queries_do_not_grow_with_the_people(login_as, manager, keeper):  # noqa: F811
    activity = outing(manager)
    asks(activity, "Jaquet", "Aletes")
    client = login_as(keeper, AREA_ADMIN)

    def join(name):
        student = enrolled(activity, name)
        says(student, size="M")
        says(student, "Aletes", own=True)
        assignments.assign_club(student, jacket(keeper), by=keeper)

    def queries():
        with CaptureQueriesContext(connection) as seen:
            assert client.get(page(activity)).status_code == 200
        return len(seen)

    join("Ana")
    queries()  # la primera omple les memòries cau
    one = queries()
    for name in ("Biel", "Carla", "Dora", "Emma"):
        join(name)
    assert queries() == one


def pieces(activity, can_assign=True):
    """{participant: la cel·la única, en la forma de la peça}."""
    found = grid.piece(grid.build(activity, _with_material(activity)), can_assign)
    return {row["nom"].split()[0]: row["celles"][0] for row in found["files"]}


def test_a_cell_is_assigned_only_with_all_the_units(manager, keeper):  # noqa: F811
    activity = outing(manager)
    asks(activity, "Jaquet", quantity=2)
    both, one, silent = (enrolled(activity, name) for name in ("Ana", "Biel", "Carla"))
    says(both, size="M")
    says(one, size="M")
    for student in (both, both, one, silent):
        assignments.assign_club(student, jacket(keeper), by=keeper)
    found = cells(activity)
    assert {name: (c["state"], c["have"], c["wanted"]) for (name, _k), c in found.items()} == {
        "Ana": ("assigned", 2, 2),
        "Biel": ("missing", 1, 2),
        "Carla": ("assigned", 1, 1),  # no ha dit que en necessiti cap
    }
    shown = pieces(activity)["Biel"]
    code = found["Biel", "Jaquet"]["rows"][0].item.code
    assert (shown["estat"], shown["detall"]) == ("per_assignar", "1 de 2 · talla M")
    assert shown["nota"] == f"{code} · M: Prevista"


def test_the_headline_is_the_piece_that_counts(manager, keeper):  # noqa: F811
    activity = outing(manager)
    student = enrolled(activity, "Ana")
    says(student, size="M")
    broken, good = jacket(keeper), jacket(keeper)
    row = assignments.assign_club(student, broken, by=keeper)
    handover.mark_not_used(row, by=keeper)
    assert pieces(activity)["Ana"]["estat"] == "per_assignar"  # n'hi falta una altra
    assignments.assign_club(student, good, by=keeper)
    shown = pieces(activity)["Ana"]
    assert (shown["estat"], shown["detall"]) == ("club", f"{good.code} · M")
    assert shown["nota"] == f"Prevista · {broken.code} · M: No s'ha fet servir"


def test_when_the_activity_is_done_what_was_not_used_is_not_missing(manager, keeper):  # noqa: F811
    activity = outing(manager)
    student = enrolled(activity, "Ana")
    says(student, size="M")
    handover.mark_not_used(assignments.assign_club(student, jacket(keeper), by=keeper), by=keeper)
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.DONE)
    activity.refresh_from_db()
    assert cells(activity)["Ana", "Jaquet"]["state"] == "assigned"


def test_the_grid_offers_the_next_step_only_to_who_can(login_as, manager, keeper):  # noqa: F811
    activity = outing(manager)
    student = enrolled(activity, "Ana")
    says(student, size="M")
    row = assignments.assign_club(student, jacket(keeper), by=keeper)
    assert pieces(activity, can_assign=False)["Ana"]["accio"] is None
    client = login_as(keeper, AREA_ADMIN)
    for action, status in (("lliura", "delivered"), ("retorna", "returned")):
        assert pieces(activity)["Ana"]["accio"]["camps"] == {action: row.pk}
        html = main_of(client.get(page(activity)).content.decode())
        assert (
            f'name="{action}" value="{row.pk}"' in html and f'id="participant-{student.pk}"' in html
        )
        response = client.post(page(activity), {action: row.pk})
        assert response["Location"] == f"{page(activity)}#participant-{student.pk}"
        row.refresh_from_db()
        assert row.status == status
    assert pieces(activity)["Ana"]["accio"] is None


def test_a_piece_that_cannot_be_given_warns_and_has_no_button(manager, keeper):  # noqa: F811
    activity, item = outing(manager), jacket(keeper)
    says(student := enrolled(activity, "Ana"), size="M")
    assignments.assign_club(student, item, by=keeper)
    inventory.change_status(item, "in_review", by=keeper)
    shown = pieces(activity)["Ana"]
    assert shown["alerta"] and shown["accio"] is None and "Peça en revisió" in shown["nota"]
