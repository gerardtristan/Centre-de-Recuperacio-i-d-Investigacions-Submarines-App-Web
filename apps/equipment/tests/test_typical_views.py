"""ENC-022 (b): pantalla del material típic per fitxa del catàleg o tipus de sortida (T-M03-06;
RN-M03-17; CA-M03-10; MT5). Amb una llista per defecte, el bloc «Material» surt a la inscripció
d'una activitat nova (C-81). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities.models import OutingType
from apps.activities.tests.helpers import a_member, an_open_outing
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import kinds, lists, typical
from apps.equipment.models import EquipmentListLine, EquipmentType
from apps.equipment.tests.helpers import default_line

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_typical")


def page(owner="sortida", pk=None):
    pk = pk or OutingType.objects.get(name="Sortida de busseig").pk
    return reverse("administration:equipment_typical_owner", args=[owner, pk])


def field(name):
    return f"tipus_{EquipmentType.objects.get(name=name).pk}"


def own_lines():
    """Totes les línies, menys les de «Busseig» (la crea la migració)."""
    lines = EquipmentListLine.objects.exclude(equipment_list__name="Busseig")
    return lines.order_by("equipment_type__name")


def line_changes():
    """Els canvis de línies al registre, sense la creació de la llista."""
    names = EquipmentType.objects.values("name")
    return AuditEntry.objects.filter(action=lists.CHANGED, field__in=names)


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


def test_with_a_template_the_enrolment_shows_the_material_block(login_as, keeper, make_admin):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(LIST).content.decode())
    assert "Sortida de busseig" in html and "Sense material" in html
    assert client.post(page(), {field("Jaquet"): "1", field("Ampolla"): "2"}).status_code == 303
    lines = own_lines()
    assert [(t.equipment_type.name, t.quantity_per_participant) for t in lines] == [
        ("Ampolla", 2),
        ("Jaquet", 1),
    ]
    assert line_changes().count() == 2
    assert "Jaquet × 1" in main_of(client.get(LIST).content.decode())
    # Una activitat nova d'aquest tipus copia la plantilla i la inscripció pregunta el material.
    outing = an_open_outing(make_admin(R.COURSES_MANAGER))
    client = login_as(a_member(), AREA_PERSONAL)
    html = client.get(reverse("activities:member_enrol", args=[outing.pk])).content.decode()
    assert "Porto el meu" in html and "Jaquet" in html and "Ampolla" in html


def test_zero_removes_a_line_and_unchanged_lines_are_not_audited(login_as, keeper):
    client = login_as(keeper, AREA_ADMIN)
    client.post(page(), {field("Jaquet"): "1", field("Ploms"): "1"})
    assert client.post(page(), {field("Jaquet"): "0", field("Ploms"): "1"}).status_code == 303
    assert [t.equipment_type.name for t in own_lines()] == ["Ploms"]
    assert line_changes().count() == 3


def test_a_wrong_quantity_shows_the_error(login_as, keeper):
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.post(page(), {field("Jaquet"): "101"}).content.decode())
    assert "100" in html
    assert not own_lines()


def test_an_unknown_owner_is_not_found(login_as, keeper):
    client = login_as(keeper, AREA_ADMIN)
    assert client.get(page("curs")).status_code == 404
    assert client.get(page("fitxa", 999999)).status_code == 404


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD, R.INSTRUCTOR])
def test_without_mt5_not_found(login_as, make_admin, role):  # noqa: F811
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(LIST).status_code == 404
    assert client.get(page()).status_code == 404
    assert client.post(page(), {field("Jaquet"): "1"}).status_code == 404
    assert not own_lines()


def test_a_deactivated_type_still_on_the_list_says_so(login_as, keeper, make_admin):  # noqa: F811
    """ENC-044: un tipus desactivat no es demana a ningú; la llista i els dos formularis ho diuen
    perquè algú el tregui. Els actius, sense cap avís."""
    outing = an_open_outing(make_admin(R.COURSES_MANAGER))
    for name in ("Jaquet", "Ploms"):
        kind = EquipmentType.objects.get(name=name)
        default_line(name, outing_type=outing.outing_type)
        typical.set_activity_lines(outing, {kind: 1}, by=keeper)
    kinds.update_type(EquipmentType.objects.get(name="Jaquet"), by=keeper, active=False)
    client = login_as(keeper, AREA_ADMIN)
    assert main_of(client.get(LIST).content.decode()).count("Jaquet × 1 (desactivat)") == 2
    activity_page = reverse("administration:equipment_activity_typical", args=[outing.pk])
    for url in (page(pk=outing.outing_type_id), activity_page):
        response = client.get(url)
        assert main_of(response.content.decode()).count("Tipus desactivat") == 1
        fields = response.context["form"].fields
        assert fields[field("Jaquet")].help_text and not fields[field("Ploms")].help_text
        assert client.post(url, {field("Jaquet"): "0", field("Ploms"): "1"}).status_code == 303
        assert field("Jaquet") not in client.get(url).context["form"].fields
