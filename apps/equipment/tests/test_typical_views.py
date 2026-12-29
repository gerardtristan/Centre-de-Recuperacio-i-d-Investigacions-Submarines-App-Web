"""ENC-148: les pantalles de les llistes de material (RN-M03-17; MT5): el llistat, la llista per
defecte de cada fitxa i de cada tipus, una llista i les adreces d'abans (ENC-022 b). Només dades
inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities.models import OutingType
from apps.activities.tests.helpers import a_member, an_open_outing
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import kinds, lists, typical
from apps.equipment.models import EquipmentList, EquipmentListDefault, EquipmentType

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_typical")


def page(equipment_list):
    return reverse("administration:equipment_typical", args=[equipment_list.pk])


def kind(name):
    return EquipmentType.objects.get(name=name)


def dive():
    return OutingType.objects.get(name="Sortida de busseig")


def own(equipment_list):
    rows = equipment_list.lines.order_by("equipment_type__name")
    return [
        (r.equipment_type.name, "1" if r.is_required else "0", r.quantity_per_participant)
        for r in rows
    ]


def shown(equipment_list, **changes):
    """El que envia el formulari d'una llista sense canviar res, i `changes`."""
    data = {"parteix": equipment_list.based_on_id or ""}
    for name, required, quantity in own(equipment_list):
        data |= {f"obligatori_{kind(name).pk}": required, f"quantitat_{kind(name).pk}": quantity}
    return data | changes


def text(response):
    return main_of(response.content.decode()).replace("&#x27;", "'")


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
def minka(keeper, base):
    return lists.create_list("MINKA (inventada)", by=keeper, based_on=base)


def test_from_a_new_list_to_the_enrolment(client_, login_as, make_admin):  # noqa: F811
    response = client_.post(LIST, {"nom": "Immersions (inventada)", "parteix": ""})
    created = EquipmentList.objects.get(name="Immersions (inventada)")
    assert (response.status_code, response.url) == (303, page(created))
    assert 'name="nou_tipus"' in text(client_.get(page(created)))  # buida, ja l'ensenya
    jacket = shown(created, nou_tipus=kind("Jaquet").pk, nova_quantitat="2")
    response = client_.post(page(created), jacket)
    assert (response.status_code, response.url) == (303, page(created))
    assert own(created) == [("Jaquet", "1", 2)]
    data = {"per_defecte": "1", f"defecte-sortida_{dive().pk}": created.pk}
    assert client_.post(LIST, data).status_code == 303
    assert "Es posa sola a les activitats noves de: Sortida de busseig" in text(
        client_.get(page(created))
    )
    outing = an_open_outing(make_admin(R.COURSES_MANAGER))
    member = login_as(a_member(), AREA_PERSONAL)
    html = member.get(reverse("activities:member_enrol", args=[outing.pk])).content.decode()
    assert "El porto" in html and "Jaquet" in html


def test_asking_for_the_new_row_saves_nothing_and_keeps_the_writing(client_, base):
    assert 'name="nou_tipus"' not in text(client_.get(page(base)))
    data = shown(base, afegeix_fila="1") | {f"quantitat_{kind('Jaquet').pk}": "7"}
    response = client_.post(page(base), data)
    html = text(response)
    assert response.status_code == 200 and 'name="nou_tipus"' in html and 'value="7"' in html
    assert own(base)[0] == ("Jaquet", "1", 1)


def test_the_name_changes_on_its_own(client_, base):
    assert client_.post(page(base), {"nom": "  Un altre   nom "}).status_code == 303
    base.refresh_from_db()
    assert base.name == "Un altre nom" and len(own(base)) == 2
    response = client_.post(page(base), {"nom": "busseig"})  # el de la llista inicial
    assert response.status_code == 200 and "Ja hi ha una llista" in text(response)


def test_a_child_shows_where_each_line_comes_from_and_cannot_take_it_out(client_, base, minka):
    # Encara que algú ho enviï a mà, una línia que ve d'una altra llista no es treu.
    assert client_.post(page(minka), shown(minka, treu=kind("Jaquet").pk)).status_code == 200
    data = shown(minka, nou_tipus=kind("Boia").pk) | {f"quantitat_{kind('Jaquet').pk}": "5"}
    assert client_.post(page(minka), data).status_code == 303
    assert own(minka) == [("Boia", "1", 1)] and len(own(base)) == 2
    html = text(client_.get(page(minka)))
    assert f'<a href="{page(base)}">Base (inventada)</a>' in html
    assert "Pròpia de MINKA (inventada)" in html and "fes una llista a part" in html
    assert html.count('name="treu"') == 1 and f'name="treu" value="{kind("Boia").pk}"' in html


def test_a_line_that_is_its_own_and_also_comes_from_another_says_so(client_, keeper, base, minka):
    lists.set_line(minka, kind("Llanterna"), 2, by=keeper)
    html = text(client_.get(page(minka)))
    assert "Llanterna (també ve de «Base (inventada)»)" in html


def test_change_take_out_and_what_does_not_arrive_stays(client_, base):
    jacket, torch = kind("Jaquet").pk, kind("Llanterna").pk
    data = shown(base) | {f"obligatori_{torch}": "1", f"quantitat_{jacket}": "3"}
    client_.post(page(base), data)
    assert own(base) == [("Jaquet", "1", 3), ("Llanterna", "1", 1)]
    # Una línia que una altra persona ha posat mentrestant no arriba: es queda.
    data = {"parteix": "", "treu": jacket, f"quantitat_{jacket}": ""}
    assert client_.post(page(base), data).status_code == 303
    assert own(base) == [("Llanterna", "1", 1)]


def test_the_new_list_form_only_comes_when_asked_for(client_):
    assert 'name="nom"' not in text(client_.get(LIST))
    assert "data-dialeg-contingut" in text(client_.get(LIST + "?nova=1"))


def test_with_an_error_nothing_is_saved_and_the_writing_stays(client_, base, minka):
    data = shown(base, parteix=minka.pk, nou_tipus=kind("Boia").pk)
    data |= {f"quantitat_{kind('Jaquet').pk}": "4"}
    response = client_.post(page(base), data)
    html = text(response)
    assert response.status_code == 200 and "faria un cercle" in html
    assert f'<option value="{minka.pk}" selected>' in html and 'value="4"' in html
    base.refresh_from_db()
    assert base.based_on is None and own(base)[0] == ("Jaquet", "1", 1) and len(own(base)) == 2
    for value in ("", "0", "101"):
        data = shown(base) | {f"quantitat_{kind('Jaquet').pk}": value}
        assert client_.post(page(base), data).status_code == 200
    assert own(base)[0] == ("Jaquet", "1", 1)
    assert client_.post(LIST, {"nom": "BASE (inventada)", "parteix": ""}).status_code == 200
    assert client_.post(LIST, {"nom": "Altra", "parteix": "999999"}).status_code == 200


def test_archiving_says_first_who_uses_it(client_, keeper, base, minka):
    lists.set_default(base, by=keeper, outing_type=dive())
    html = text(client_.get(page(base)))
    assert "Es continuarà posant sola a les activitats noves de: Sortida de busseig" in html
    assert "En continuaran rebent les línies" in html and minka.name in html
    assert client_.post(page(base), {"activa": "0"}).status_code == 303
    base.refresh_from_db()
    assert not base.active and "Recupera la llista" in text(client_.get(page(base)))
    html = text(client_.get(LIST))
    # Al costat i al desplegable de qui ja la tenia; als altres, no es pot triar.
    assert html.count("Base (inventada) (arxivada)") == 2
    # Desar les altres llistes per defecte no la treu; triar-ne cap, sí.
    client_.post(LIST, {"per_defecte": "1", f"defecte-sortida_{dive().pk}": base.pk})
    assert EquipmentListDefault.objects.get(outing_type=dive()).equipment_list == base
    client_.post(LIST, {"per_defecte": "1"})
    assert EquipmentListDefault.objects.get(outing_type=dive()).equipment_list == base
    client_.post(LIST, {"per_defecte": "1", f"defecte-sortida_{dive().pk}": ""})
    assert not EquipmentListDefault.objects.filter(outing_type=dive()).exists()
    client_.post(page(base), {"activa": "1"})
    base.refresh_from_db()
    assert base.active


def test_the_old_addresses_lead_to_the_list(client_, keeper, base):
    old = LIST.replace("llistes", "material-tipic")
    assert client_.get(old).url == LIST
    url = reverse("administration:equipment_typical_owner", args=["sortida", dive().pk])
    assert client_.get(url).url == page(EquipmentList.objects.get(name="Busseig"))  # P-1348
    lists.set_default(None, by=keeper, outing_type=dive())
    assert client_.get(url).url == LIST
    lists.set_default(base, by=keeper, outing_type=dive())
    assert client_.get(url).url == page(base)
    url = reverse("administration:equipment_typical_owner", args=["curs", 1])
    assert client_.get(url).status_code == 404
    assert client_.get(LIST.rstrip("/") + "/999999/").status_code == 404


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD, R.INSTRUCTOR])
def test_without_mt5_not_found(login_as, make_admin, base, role):  # noqa: F811
    client = login_as(make_admin(role), AREA_ADMIN)
    owner = reverse("administration:equipment_typical_owner", args=["sortida", dive().pk])
    for url in (LIST, page(base), owner):
        assert client.get(url).status_code == 404
    for url in (LIST, page(base)):
        assert client.post(url, {"nom": "Nova", "activa": "0"}).status_code == 404
    base.refresh_from_db()
    assert base.active and EquipmentList.objects.filter(name="Nova").count() == 0


def test_a_deactivated_type_still_on_a_list_says_so(client_, keeper, make_admin, base):  # noqa: F811
    """ENC-044: un tipus desactivat no es demana a ningú; les pantalles ho diuen perquè algú el
    tregui."""
    lists.set_default(base, by=keeper, outing_type=dive())
    outing = an_open_outing(make_admin(R.COURSES_MANAGER))
    typical.set_activity_lines(outing, {kind("Ploms"): 1}, by=keeper)
    kinds.update_type(kind("Jaquet"), by=keeper, active=False)
    assert text(client_.get(LIST)).count("Jaquet × 1 (desactivat)") == 1  # l'activitat
    assert "Jaquet (desactivat)" in text(client_.get(page(base)))
    activity_page = reverse("administration:equipment_activity_typical", args=[outing.pk])
    assert text(client_.get(activity_page)).count("tipus desactivat") == 1
