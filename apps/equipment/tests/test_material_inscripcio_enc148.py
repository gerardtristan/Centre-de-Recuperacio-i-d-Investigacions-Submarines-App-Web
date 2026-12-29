"""ENC-148 (b), criteri 4: sense respondre els obligatoris no hi ha inscripció, i els opcionals no
bloquegen; igual al web (soci, i no soci amb compte) i a la inscripció presencial. I el material
d'una activitat: hi cap una altra llista, i qui ja és inscrit no perd cap resposta. Només dades
inventades."""

import datetime
import html

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import enrolment
from apps.activities.models import Enrolment
from apps.activities.tests.helpers import (
    BEFORE_DEADLINE,
    POLICY_PUBLISHED,
    a_member,
    a_personal_account,
    an_open_outing,
    desk_post,
    desk_shows,
    desk_url,
    outing_type,
)
from apps.core.models import LegalText, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import grid, lists, needs, typical
from apps.equipment.models import EquipmentNeed, EquipmentType
from apps.equipment.tests.helpers import default_line

pytestmark = pytest.mark.django_db
R = Role.Code
PATHS = ("soci", "no soci", "presencial")


def kind(name):
    return EquipmentType.objects.get(name=name)


def key(prefix, name):
    return f"{prefix}_{kind(name).pk}"


def text(response):
    return html.unescape(response.content.decode())


def saved():
    rows = EquipmentNeed.objects.order_by("equipment_type__name")
    return [(n.equipment_type.name, n.brings_own, n.size) for n in rows]


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


@pytest.fixture
def outing(manager):
    """Jaquet (amb talla) i ploms, obligatoris; llanterna i aletes (amb talla), opcionals."""
    LegalText.objects.get_or_create(
        kind="privacy",
        version=1,
        defaults={"content": "Política inventada.", "published_at": POLICY_PUBLISHED},
    )
    for name, required in (("Jaquet", 1), ("Ploms", 1), ("Llanterna", 0), ("Aletes", 0)):
        default_line(name, required=bool(required), outing_type=outing_type())
    return an_open_outing(manager, open_to_non_members=True)


@pytest.fixture(params=PATHS)
def path(request, login_as, manager, outing):
    """El mateix camí per a cada persona: `send(dades)` envia el pas del material i, si va bé, acaba
    la inscripció; torna la resposta d'aquell pas."""
    if request.param == "presencial":
        client, person = login_as(manager, AREA_ADMIN), a_member().person_id
        desk_shows(client, person)
        first = desk_post(client, outing, "", {"persona": person, "dades_de": person}, "?nou=0")
        assert first.status_code == 303

        def send(data):
            response = desk_post(client, outing, "material", data)
            if response.status_code == 303:
                assert desk_post(client, outing, "opcions").status_code == 303
                page = client.get(desk_url(outing, "resum"))
                last = {"id": page.context["id"], "vist": page.context["seen"]}
                assert client.post(desk_url(outing, "resum"), last).status_code == 303
            return response

        return send
    account = a_member() if request.param == "soci" else a_personal_account()
    account.person.birth_date = datetime.date(1990, 5, 1)  # RN-M02-35: a un no soci, li cal
    account.person.save()
    client, url = (
        login_as(account, AREA_PERSONAL),
        reverse("activities:member_enrol", args=[outing.pk]),
    )
    return lambda data: client.post(url, data)


def test_without_the_required_answers_nobody_is_enrolled(path):
    for data in (
        {},
        {key("need", "Jaquet"): "own"},  # en falta un
        {key("need", "Jaquet"): "potser", key("need", "Ploms"): "own"},
        {key("need", "Jaquet"): "need", key("need", "Ploms"): "own"},  # sense talla
        {"opcional": [kind("Llanterna").pk]},
    ):
        response = path(data)
        assert response.status_code == 200 and "errorlist" in text(response)
        assert not Enrolment.objects.exists()


def test_the_optional_ones_never_block_and_leave_no_row(path):
    path({key("need", "Jaquet"): "need", key("size", "Jaquet"): "M", key("need", "Ploms"): "own"})
    assert Enrolment.objects.count() == 1
    assert saved() == [("Jaquet", False, "M"), ("Ploms", True, "")]


def test_a_wanted_optional_asks_for_its_size_and_is_needed(path):
    own = {key("need", "Jaquet"): "own", key("need", "Ploms"): "own"}
    wanted = {"opcional": [kind("Llanterna").pk, kind("Aletes").pk]}
    response = path(own | wanted)
    assert response.status_code == 200 and "Escriu la talla." in text(response)
    assert f'name="opcional" value="{kind("Aletes").pk}" checked' in text(response)
    assert not Enrolment.objects.exists()
    path(own | wanted | {key("size", "Aletes"): "42"})
    assert saved() == [
        ("Aletes", False, "42"), ("Jaquet", True, ""), ("Llanterna", False, ""), ("Ploms", True, "")
    ]  # fmt: skip


def test_an_answer_to_what_is_not_asked_is_refused(path):
    own = {key("need", "Jaquet"): "own", key("need", "Ploms"): "own"}
    for wrong in (
        {key("need", "Boia"): "need"},  # no és de l'activitat
        {"opcional": [kind("Boia").pk]},
        {"opcional": ["jo"]},
        {key("need", "Llanterna"): "need"},  # és opcional
    ):
        response = path(own | wrong)
        assert response.status_code == 200 and "ha canviat mentre" in text(response)
        assert not Enrolment.objects.exists()


def test_when_the_list_changes_while_filling_it_in_the_person_is_told(path, keeper, outing):
    typical.set_activity_lines(outing, {kind("Boia"): (1, True), kind("Llanterna"): 0}, by=keeper)
    own = {key("need", "Jaquet"): "own", key("need", "Ploms"): "own"}
    response = path(own)  # la boia, que ara és obligatòria, no hi era
    assert response.status_code == 200 and "Boia" in text(response)
    response = path(own | {key("need", "Boia"): "own", "opcional": [kind("Llanterna").pk]})
    assert response.status_code == 200 and "ha canviat mentre" in text(response)
    assert not Enrolment.objects.exists()
    path(own | {key("need", "Boia"): "own"})
    assert [name for name, *_rest in saved()] == ["Boia", "Jaquet", "Ploms"]


def test_the_service_looks_again_with_the_activity_locked(outing):
    account = a_member()

    def enrol(answers):
        return enrolment.enrol(
            outing, account.person, channel="account", actor=account, answers=answers,
            now=BEFORE_DEADLINE,
        )  # fmt: skip

    own = {key("need", "Jaquet"): "own", key("need", "Ploms"): "own"}
    for data in ({}, own | {key("want", "Boia"): True}, own | {key("need", "Llanterna"): "own"}):
        with pytest.raises(ValidationError):
            enrol({needs.SECTION_KEY: data})
    with pytest.raises(ValidationError):
        enrol({})  # s'ha preguntat i no hi ha cap resposta
    assert not Enrolment.objects.exists()
    enrol(None)  # no s'ha preguntat: dades de demostració
    assert Enrolment.objects.count() == 1 and saved() == []


def test_the_list_that_changes_before_confirming_at_the_desk_asks_again(
    login_as, manager, keeper, outing
):
    client, person = login_as(manager, AREA_ADMIN), a_member().person_id
    desk_shows(client, person)
    who = {"persona": person, "dades_de": person}
    desk_post(client, outing, "", who, "?nou=0")
    own = {key("need", "Jaquet"): "own", key("need", "Ploms"): "own"}
    desk_post(client, outing, "material", own | {"opcional": [kind("Llanterna").pk]})
    desk_post(client, outing, "opcions")
    page = client.get(desk_url(outing, "resum"))
    assert "El vol" in text(page) and "El porta" in text(page)
    typical.set_activity_lines(outing, {kind("Llanterna"): 0}, by=keeper)
    last = {"id": page.context["id"], "vist": page.context["seen"]}
    client.post(desk_url(outing, "resum"), last)
    assert not Enrolment.objects.exists()
    assert "han canviat" in text(client.get(desk_url(outing, "resum")))
    # Tornar a desar la persona porta al material, i no s'hi queda encallat.
    again = desk_post(client, outing, "", who, "?nou=0")
    assert again["Location"] == desk_url(outing, "material")


# --- El material de l'activitat -----------------------------------------------------------------


def test_another_list_is_added_and_nobody_loses_an_answer(login_as, keeper, outing):
    account = a_member()
    row = enrolment.enrol(
        outing, account.person, channel="account", actor=account, now=BEFORE_DEADLINE,
        answers={needs.SECTION_KEY: {key("need", "Jaquet"): "own", key("need", "Ploms"): "own"}},
    )  # fmt: skip
    Enrolment.objects.filter(pk=row.pk).update(status="confirmed")
    said = saved()
    extra = lists.create_list("Càmera (inventada)", by=keeper)
    for name, amount, required in (("Boia", 1, True), ("Llanterna", 2, True), ("Ploms", 1, False)):
        lists.set_line(extra, kind(name), amount, by=keeper, is_required=required)
    client = login_as(keeper, AREA_ADMIN)
    page = reverse("administration:equipment_activity_typical", args=[outing.pk])
    assert client.post(page, {"llista_nova": extra.pk}).status_code == 303
    lines = {
        x.equipment_type.name: (x.quantity_per_participant, x.is_required)
        for x in typical.activity_lines(outing)
    }
    assert lines == {
        "Aletes": (1, False), "Boia": (1, True), "Jaquet": (1, True), "Llanterna": (2, True),
        "Ploms": (1, True),
    }  # fmt: skip
    assert saved() == said  # cap resposta perduda ni inventada
    participants = reverse("administration:equipment_activity_assignments", args=[outing.pk])
    shown = text(client.get(participants))
    # ENC-150: la graella, una columna per tipus. Un opcional no demanat no és «sense resposta».
    row.refresh_from_db()
    (person,) = grid.build(outing, [row])["people"]
    assert {cell["type"].name: cell["state"] for cell in person["cells"]} == {
        "Aletes": "none", "Boia": "unanswered", "Jaquet": "own", "Llanterna": "unanswered",
        "Ploms": "own",
    }  # fmt: skip
    assert shown.count("Sense resposta") == 2 and shown.count("No el demana") == 1


def test_an_archived_list_is_not_added(login_as, keeper, outing):
    extra = lists.create_list("Vella (inventada)", by=keeper)
    lists.set_line(extra, kind("Boia"), 1, by=keeper)
    lists.set_active(extra, False, by=keeper)
    before = typical.activity_lines(outing)
    page = reverse("administration:equipment_activity_typical", args=[outing.pk])
    client = login_as(keeper, AREA_ADMIN)
    assert client.post(page, {"llista_nova": extra.pk}).status_code == 200
    with pytest.raises(ValidationError):
        typical.add_list(outing, extra, by=keeper)
    assert typical.activity_lines(outing) == before


def test_one_line_is_added_changed_and_taken_out(login_as, keeper, outing):
    page = reverse("administration:equipment_activity_typical", args=[outing.pk])
    client = login_as(keeper, AREA_ADMIN)
    data = {
        "nou_tipus": kind("Boia").pk, "nou_obligatori": "0", "nova_quantitat": "2",
        "treu": [kind("Aletes").pk], key("obligatori", "Llanterna"): "1",
        key("quantitat", "Llanterna"): "1",
    }  # fmt: skip
    assert client.post(page, data).status_code == 303
    lines = [
        (x.equipment_type.name, x.quantity_per_participant, x.is_required)
        for x in typical.activity_lines(outing)
    ]
    assert lines == [
        ("Boia", 2, False), ("Jaquet", 1, True), ("Llanterna", 1, True), ("Ploms", 1, True)
    ]  # fmt: skip
