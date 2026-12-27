"""ENC-006 (a): pantalla de l'inventari de peces (T-M03-03; RN-M03-04 i 05; MT3): alta, edició,
canvi d'estat, baixa amb motiu i historial. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import inventory
from apps.equipment.models import EquipmentItem, EquipmentType

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_inventory")
REVIEW = datetime.date(2027, 9, 1)


def page(item):
    return reverse("administration:equipment_item", args=[item.pk])


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


def tank(by):
    regulator = EquipmentType.objects.get(name="Ampolla")
    return inventory.create_item(equipment_type=regulator, litres=12, next_review_on=REVIEW, by=by)


def test_the_keeper_adds_a_piece_with_the_next_code(login_as, keeper):
    client = login_as(keeper, AREA_ADMIN)
    assert "Afegeix la peça" in main_of(client.get(LIST).content.decode())
    jacket = EquipmentType.objects.get(name="Jaquet")
    data = {"tipus": jacket.pk, "talla": "M", "cost": "120,50", "notes": "Prova"}
    response = client.post(LIST, data)
    item = EquipmentItem.objects.get()
    assert response.status_code == 303 and response["Location"] == page(item)
    assert (item.code, item.size, item.purchase_cost_cents) == ("MAT-0001", "M", 12050)
    html = main_of(client.get(LIST).content.decode())
    assert "MAT-0001" in html and "Jaquet" in html and "Disponible" in html


def test_a_piece_that_does_not_fit_its_type_shows_the_error(login_as, keeper):
    client = login_as(keeper, AREA_ADMIN)
    tank_type = EquipmentType.objects.get(name="Ampolla")
    html = main_of(client.post(LIST, {"tipus": tank_type.pk}).content.decode())
    assert "Una ampolla porta els litres" in html
    assert not EquipmentItem.objects.exists()


def test_edit_status_retire_and_history_with_old_values(login_as, keeper):
    item = tank(keeper)
    client = login_as(keeper, AREA_ADMIN)
    later = "2027-10-01"
    data = {"desa": "1", "litres": "15", "propera_revisio": later, "notes": ""}
    assert client.post(page(item), data).status_code == 303
    item.refresh_from_db()
    assert (str(item.litres), item.next_review_on.isoformat()) == ("15.0", later)
    assert client.post(page(item), {"estat": "in_review"}).status_code == 303
    item.refresh_from_db()
    assert item.status == "in_review"
    # Sense motiu, la baixa no es fa i ho diu.
    html = main_of(client.post(page(item), {"baixa": "1", "motiu": " "}).content.decode())
    assert "Motiu de la baixa" in html and "data-errata" in html
    item.refresh_from_db()
    assert item.status == "in_review"
    assert client.post(page(item), {"baixa": "1", "motiu": "Fuita"}).status_code == 303
    item.refresh_from_db()
    assert (item.status, item.retired_reason) == ("retired", "Fuita")
    html = main_of(client.get(page(item)).content.decode())
    # L'historial porta el valor anterior de cada canvi i el motiu de la baixa.
    assert "12.0" in html and "15.0" in html and "Fuita" in html and "Donada de baixa" in html
    # Una peça de baixa ja no té cap formulari.
    assert "Desa les dades" not in html and "Dona de baixa" not in html


def test_a_status_change_that_is_not_allowed_is_refused(login_as, keeper):
    item = tank(keeper)
    client = login_as(keeper, AREA_ADMIN)
    assert client.post(page(item), {"estat": "retired"}).status_code == 200  # sense motiu, no
    item.refresh_from_db()
    assert item.status == "available"


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.BOARD, R.SECRETARY])
def test_without_mt3_not_found(login_as, keeper, make_admin, role):  # noqa: F811
    item = tank(keeper)
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(LIST).status_code == 404
    assert client.post(LIST, {"tipus": item.type_id}).status_code == 404
    assert client.get(page(item)).status_code == 404
    assert client.post(page(item), {"baixa": "1", "motiu": "x"}).status_code == 404
    item.refresh_from_db()
    assert item.status == "available"


@pytest.mark.parametrize("role", [R.COURSES_MANAGER, R.TREASURER, R.PRESIDENT, R.ADMINISTRATOR])
def test_the_other_roles_with_mt3(login_as, make_admin, role):  # noqa: F811
    assert login_as(make_admin(role), AREA_ADMIN).get(LIST).status_code == 200


def test_enc_045_the_history_shows_the_cost_in_euros(login_as, keeper):
    item = tank(keeper)
    client = login_as(keeper, AREA_ADMIN)
    data = {"desa": "1", "litres": "12", "propera_revisio": REVIEW.isoformat(), "notes": ""}
    for cost in ("120,50", "99"):
        assert client.post(page(item), {**data, "cost": cost}).status_code == 303
    html = main_of(client.get(page(item)).content.decode())
    assert "Dades · Cost de compra<" in html and "cèntims" not in html
    assert ">120,50\xa0€<" in html and ">99,00\xa0€<" in html and "12050" not in html
