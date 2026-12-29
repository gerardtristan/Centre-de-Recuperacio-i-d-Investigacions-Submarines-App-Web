"""P-1350 B (decisió 139): en canviar el tipus d'una activitat, un avís diu si el material s'ha
canviat, i per quina llista, o s'ha conservat, i per què. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import enrolment
from apps.activities.models import OutingType
from apps.activities.tests.helpers import (
    BEFORE_DEADLINE,
    a_member,
    an_open_outing,
    an_outing,
    general,
)
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import lists, typical
from apps.equipment.models import EquipmentType

pytestmark = pytest.mark.django_db
R = Role.Code


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def new_type(make_admin):  # noqa: F811
    """«Jornada oberta», amb la llista «Oberta (inventada)»."""
    keeper = make_admin(R.EQUIPMENT_MANAGER)
    kind = OutingType.objects.get(name="Jornada oberta")
    own = lists.create_list("Oberta (inventada)", by=keeper)
    lists.set_line(own, EquipmentType.objects.get(name="Boia"), 1, by=keeper)
    lists.set_default(own, by=keeper, outing_type=kind)
    kind.keeper = keeper
    return kind


def change(client, activity, kind) -> str:
    """Desa el formulari amb un altre tipus i torna la fitxa, com la veu qui ho ha fet."""
    url = reverse("administration:activity_edit", args=[activity.pk])
    form = client.get(url).context["form"]
    data = {name: form[name].value() for name in form.fields}
    data = {k: "" if v is None else v for k, v in data.items() if v is not False}
    response = client.post(url, data | {"outing_type": kind.pk}, follow=True)
    assert response.redirect_chain, response.context["form"].errors
    return main_of(response.content.decode())


def link(activity):
    url = reverse("administration:equipment_activity_typical", args=[activity.pk])
    return f'<a href="{url}">Material de l&#x27;activitat</a>'


def test_the_material_changes_and_says_to_which_list(login_as, manager, new_type):
    outing = an_outing(manager, busseig=True)
    html = change(login_as(manager, AREA_ADMIN), outing, new_type)
    text = "El material s&#x27;ha canviat: ara és el de la llista «Oberta (inventada)»."
    assert f"{text} {link(outing)}" in html
    assert [x.equipment_type.name for x in typical.activity_lines(outing)] == ["Boia"]


def test_the_material_stays_because_someone_is_enrolled(login_as, manager, new_type):
    outing, member = an_open_outing(manager, busseig=True), a_member()
    enrolment.enrol(outing, member.person, channel="account", actor=member, now=BEFORE_DEADLINE)
    html = change(login_as(manager, AREA_ADMIN), outing, new_type)
    text = "El material s&#x27;ha conservat: ja s&#x27;hi ha inscrit algú."
    assert f"{text} {link(outing)}" in html


def test_the_material_stays_because_it_was_changed_by_hand(login_as, manager, new_type):
    outing = an_outing(manager, busseig=True)
    typical.set_activity_lines(outing, {EquipmentType.objects.get(name="Tub"): 0},
                               by=new_type.keeper)  # fmt: skip
    html = change(login_as(manager, AREA_ADMIN), outing, new_type)
    assert "El material s&#x27;ha conservat: ja no era el de la llista" in html


def test_without_the_permission_there_is_no_link(login_as, manager, new_type):
    RolePermission.objects.filter(
        role__code=R.COURSES_MANAGER, permission_code="equipment.typical.manage"
    ).delete()
    outing = an_outing(manager, busseig=True)
    html = change(login_as(manager, AREA_ADMIN), outing, new_type)
    assert "El material s&#x27;ha canviat" in html
    assert link(outing) not in html


@pytest.mark.parametrize(
    ("before", "after", "diving", "replaced", "expected"),
    [
        (["x"], [], True, True, "S'ha tret el material: el tipus «Nou (inventat)» no té cap"),
        ([], [], True, True, "Continua sense material: el tipus «Nou (inventat)» no té cap"),
        (["x"], [], False, True, "El tipus nou no porta material"),
        ([], [], False, True, ""),
        ([], [], True, False, "Continua sense material: la llista del tipus nou no s'hi"),
        ([], ["x"], True, False, "L'activitat torna a demanar el material que ja tenia."),
    ],
)
def test_the_other_cases(before, after, diving, replaced, expected):
    kind = OutingType.objects.create(
        name="Nou (inventat)", is_diving=diving, default_department=general()
    )
    text = typical._type_notice(kind, before, after, replaced, enrolled=False)
    assert text.startswith(expected) and bool(text) == bool(expected)


def test_an_activity_without_material_is_not_told_that_it_was_kept(login_as, manager, new_type):
    """Creada abans que el seu tipus tingués «Busseig»: no en té, i no se n'hi posa cap."""
    outing = an_outing(manager)
    html = change(login_as(manager, AREA_ADMIN), outing, new_type)
    assert "Continua sense material: la llista del tipus nou" in html
    assert "conservat" not in html and typical.activity_lines(outing) == []


def test_without_material_and_with_someone_enrolled():
    kind = OutingType.objects.get(name="Jornada oberta")
    text = typical._type_notice(kind, [], [], replaced=False, enrolled=True)
    assert text.startswith("Continua sense material: ja s'hi ha inscrit algú")


def test_the_same_material_says_so(login_as, manager):
    html = change(
        login_as(manager, AREA_ADMIN),
        an_outing(manager, busseig=True),
        OutingType.objects.get(name="Sèniors"),
    )
    assert "El material no canvia: la llista «Busseig» demana el mateix." in html


def test_saving_without_another_type_says_nothing(login_as, manager):
    outing = an_outing(manager, busseig=True)
    assert "El material" not in change(login_as(manager, AREA_ADMIN), outing, outing.outing_type)
