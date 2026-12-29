"""ENC-148, després de la revisió: dues persones que canvien les llistes alhora, el que val una
línia que també ve d'una altra llista, la fila nova amb un error i els textos de la inscripció.
Només dades inventades."""

import html
from html.parser import HTMLParser

import pytest
from django.urls import reverse
from django.utils.html import strip_tags

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities.models import OutingType
from apps.activities.tests.helpers import (
    a_member,
    an_open_outing,
    desk_post,
    desk_shows,
    outing_type,
)
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import lists, typical
from apps.equipment.models import EquipmentListDefault, EquipmentType
from apps.equipment.tests.helpers import default_line

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_typical")


class _Fields(HTMLParser):
    """Els camps de la pantalla, amb el valor que enviaria el navegador sense tocar res."""

    def __init__(self, text):
        super().__init__()
        self.found, self.select = {}, None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "select":
            self.select = attrs.get("name")
            self.found[self.select] = ""
        elif tag == "option" and "selected" in attrs:
            self.found[self.select] = attrs["value"]
        elif tag == "input" and attrs.get("name"):
            if attrs.get("type") not in ("radio", "checkbox") or "checked" in attrs:
                self.found[attrs["name"]] = attrs.get("value", "")


def fields(response, *starts):
    """Els de la pantalla que comencen així, amb el que s'havia ensenyat si la pantalla ho porta."""
    found = _Fields(main_of(response.content.decode())).found
    return {k: v for k, v in found.items() if k and k.removeprefix("initial-").startswith(starts)}


def text(response):
    return " ".join(html.unescape(strip_tags(main_of(response.content.decode()))).split())


def kind(name):
    return EquipmentType.objects.get(name=name)


def page(equipment_list):
    return reverse("administration:equipment_typical", args=[equipment_list.pk])


LINES = ("parteix", "obligatori_", "quantitat_", "nou_", "nova_")


def own(target):
    rows = target.lines.order_by("equipment_type__name")
    return [
        (r.equipment_type.name, r.is_required, r.quantity_per_participant)
        for r in rows.select_related("equipment_type")
    ]


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


@pytest.fixture
def client_(login_as, keeper):
    return login_as(keeper, AREA_ADMIN)


@pytest.fixture
def base(keeper):
    base = lists.create_list("Base (inventada)", by=keeper)
    lists.set_line(base, kind("Jaquet"), 1, by=keeper)
    lists.set_line(base, kind("Llanterna"), 1, by=keeper, is_required=False)
    return base


@pytest.fixture
def other(keeper):
    return lists.create_list("Altra (inventada)", by=keeper)


# --- Dues persones alhora -------------------------------------------------------------------------


def test_the_defaults_only_change_what_this_person_changed(client_, keeper, base, other):
    first, second = OutingType.objects.filter(is_diving=True, active=True)[:2]
    shown = fields(client_.get(LIST), "defecte-")
    lists.set_default(base, by=keeper, outing_type=first)  # l'altra persona, mentrestant
    data = shown | {"per_defecte": "1", f"defecte-sortida_{second.pk}": other.pk}
    assert client_.post(LIST, data).status_code == 303
    now = dict(EquipmentListDefault.objects.values_list("outing_type_id", "equipment_list_id"))
    assert now[first.pk] == base.pk and now[second.pk] == other.pk


def test_the_same_default_changed_by_two_is_told_and_nothing_is_saved(client_, keeper, base, other):
    first, second = OutingType.objects.filter(is_diving=True, active=True)[:2]
    shown = fields(client_.get(LIST), "defecte-")
    lists.set_default(base, by=keeper, outing_type=first)
    data = shown | {
        "per_defecte": "1", f"defecte-sortida_{first.pk}": other.pk,
        f"defecte-sortida_{second.pk}": other.pk,
    }  # fmt: skip
    response = client_.post(LIST, data)
    assert response.status_code == 200 and "Una altra persona" in text(response)
    assert f"{first.name} (ara, Base (inventada))" in text(response)
    assert EquipmentListDefault.objects.get(outing_type=first).equipment_list == base
    assert EquipmentListDefault.objects.get(outing_type=second).equipment_list.name == "Busseig"
    # Ho ha llegit i torna a desar: ara sí que val el seu canvi.
    again = fields(response, "defecte-") | {"per_defecte": "1"}
    assert client_.post(LIST, again).status_code == 303
    assert EquipmentListDefault.objects.get(outing_type=first).equipment_list == other


def test_a_list_only_changes_what_this_person_changed(client_, keeper, base, other):
    shown = fields(client_.get(page(base)), *LINES)
    lists.set_line(base, kind("Jaquet"), 3, by=keeper)
    lists.update_list(base, by=keeper, name="Base nova (inventada)", based_on=other)
    data = shown | {f"quantitat_{kind('Llanterna').pk}": "2"}
    assert client_.post(page(base), data).status_code == 303
    base.refresh_from_db()
    assert own(base) == [("Jaquet", True, 3), ("Llanterna", False, 2)]
    assert (base.name, base.based_on) == ("Base nova (inventada)", other)


@pytest.mark.parametrize("what", ["quantity", "take_out", "base", "gone"])
def test_the_same_thing_in_a_list_changed_by_two_is_told(client_, keeper, base, other, what):
    jacket = kind("Jaquet").pk
    third = lists.create_list("Tercera (inventada)", by=keeper)
    shown = fields(client_.get(page(base)), *LINES)
    if what == "base":
        lists.update_list(base, by=keeper, name=base.name, based_on=other)
        mine, told = {"parteix": third.pk}, "Parteix de (ara, Altra (inventada))"
    elif what == "gone":
        lists.set_line(base, kind("Jaquet"), 0, by=keeper)
        mine, told = {f"quantitat_{jacket}": "2"}, "Jaquet (ara, tret)"
    else:
        lists.set_line(base, kind("Jaquet"), 3, by=keeper)
        mine = {"treu": jacket} if what == "take_out" else {f"quantitat_{jacket}": "2"}
        told = "Jaquet: quantitat per participant (ara, 3)"
    before = own(base)
    response = client_.post(page(base), shown | mine | {f"quantitat_{kind('Llanterna').pk}": "9"})
    assert response.status_code == 200 and "Una altra persona" in text(response)
    assert told in text(response)
    base.refresh_from_db()
    assert own(base) == before and base.based_on == (other if what == "base" else None)
    # Es diu encara que en el mateix enviament hi hagi un altre error.
    wrong = shown | mine | {f"quantitat_{kind('Llanterna').pk}": "0"}
    assert told in text(client_.post(page(base), wrong))


def test_the_new_name_does_not_undo_the_one_of_another_person(client_, keeper, base):
    shown = fields(client_.get(page(base)), "nom")
    lists.update_list(base, by=keeper, name="Posat per una altra (inventat)", based_on=None)
    response = client_.post(page(base), shown | {"nom": "El meu (inventat)"})
    assert response.status_code == 200
    assert "Nom de la llista (ara, Posat per una altra (inventat))" in text(response)
    base.refresh_from_db()
    assert base.name == "Posat per una altra (inventat)"


def test_the_material_of_an_activity_too(client_, keeper, make_admin):  # noqa: F811
    for name in ("Jaquet", "Ploms"):
        default_line(name, outing_type=outing_type())
    outing = an_open_outing(make_admin(R.COURSES_MANAGER))
    url = reverse("administration:equipment_activity_typical", args=[outing.pk])
    shown = fields(client_.get(url), *LINES)
    typical.set_activity_lines(outing, {kind("Jaquet"): 3}, by=keeper)
    ploms = {f"quantitat_{kind('Ploms').pk}": "2"}
    assert client_.post(url, shown | ploms).status_code == 303
    assert [q for _kind, q in typical.lines_for(outing)] == [3, 2]
    response = client_.post(url, shown | {f"quantitat_{kind('Jaquet').pk}": "5"})
    assert response.status_code == 200 and "Una altra persona" in text(response)
    assert [q for _kind, q in typical.lines_for(outing)] == [3, 2]


# --- La pantalla d'una llista ---------------------------------------------------------------------


def test_an_own_line_says_what_it_is_worth_with_the_other_list(client_, keeper, base):
    child = lists.create_list("Filla (inventada)", by=keeper, based_on=base)
    lists.set_line(base, kind("Jaquet"), 2, by=keeper)
    lists.set_line(child, kind("Jaquet"), 1, by=keeper, is_required=False)
    assert "Jaquet (també ve de «Base (inventada)»: compta com a obligatori × 2)" in text(
        client_.get(page(child))
    )
    lists.set_line(child, kind("Jaquet"), 2, by=keeper)
    assert "compta com a" not in text(client_.get(page(child)))


def test_the_new_row_keeps_the_writing_after_an_error(client_, base):
    buoy = kind("Boia").pk
    shown = fields(client_.get(page(base)), *LINES)
    new = {"nou_tipus": buoy, "nou_obligatori": "0", "nova_quantitat": "101"}
    response = client_.post(page(base), shown | new)
    assert response.status_code == 200
    kept = fields(response, *LINES)
    assert {key: kept[key] for key in new} == {key: str(value) for key, value in new.items()}
    assert client_.post(page(base), kept | {"nova_quantitat": "100"}).status_code == 303
    assert ("Boia", False, 100) in own(base)


def test_a_new_row_without_the_material_is_not_said_to_be_saved(client_, base):
    shown = fields(client_.get(page(base)), *LINES)
    new = {"nou_tipus": "", "nou_obligatori": "1", "nova_quantitat": "4"}
    response = client_.post(page(base), shown | new)
    assert response.status_code == 200 and "Tria quin material hi vols afegir." in text(response)
    assert fields(response, *LINES)["nova_quantitat"] == "4"
    # La fila oberta i sense tocar no és cap error.
    assert client_.post(page(base), shown | new | {"nova_quantitat": "1"}).status_code == 303


def test_the_most_is_what_there_was_before_the_lists(client_, keeper, base):
    """Fins a la migració 0016 el màxim era 100: cap línia d'abans no pot quedar sense poder-se
    desar."""
    lists.set_line(base, kind("Jaquet"), 100, by=keeper)
    response = client_.get(page(base))
    assert 'max="100"' in response.content.decode()
    assert client_.post(page(base), fields(response, *LINES)).status_code == 303


# --- La inscripció --------------------------------------------------------------------------------


def _enrolment(login_as, make_admin, *lines):  # noqa: F811
    for name, required in lines:
        default_line(name, required=required, outing_type=outing_type())
    manager = make_admin(R.COURSES_MANAGER)
    outing, account = an_open_outing(manager), a_member()
    url = reverse("activities:member_enrol", args=[outing.pk])
    return login_as(account, AREA_PERSONAL), url, outing, manager


def test_the_member_is_spoken_to_and_the_desk_speaks_about_the_person(
    login_as, make_admin  # noqa: F811
):  # fmt: skip
    client, url, outing, manager = _enrolment(login_as, make_admin, ("Ploms", True))
    said = text(client.post(url, {}))
    assert "Falta dir si el portes o el necessites." in said and "el porta" not in said.lower()
    desk, person = login_as(manager, AREA_ADMIN), a_member().person_id
    desk_shows(desk, person)
    desk_post(desk, outing, "", {"persona": person, "dades_de": person}, "?nou=0")
    said = text(desk_post(desk, outing, "material", {}))
    assert "Falta dir si el porta o el necessita." in said


def test_with_only_optional_material_nothing_says_it_is_required(login_as, make_admin):  # noqa: F811
    client, url, *_rest = _enrolment(login_as, make_admin, ("Aletes", False))
    said = text(client.get(url))
    assert "Material opcional" in said and "Aletes en vull" in said
    assert "Material obligatori" not in said and "no demana cap material" not in said
