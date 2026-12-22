"""ENC-034 (a): pantalla de la càrrega inicial de l'inventari (T-M03-17; P-M03-G; CA-M03-17; MT13).
Només dades inventades."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.imports import bank_statement
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment.models import EquipmentItem

from .test_load_enc034 import HEADER, keeper, sheet  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
LOAD = reverse("administration:equipment_load")
CONFIRM = reverse("administration:equipment_load_confirm")
TEMPLATE = reverse("administration:equipment_load_template")
INVENTORY = reverse("administration:equipment_inventory")


def test_without_mt13_every_route_is_not_found(login_as, make_admin):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    client = login_as(treasurer, AREA_ADMIN)
    upload = SimpleUploadedFile("inventari.csv", sheet("A-1;Jaquet;M;;"))
    for response in (
        client.get(LOAD), client.post(LOAD, {"fitxer": upload}), client.get(TEMPLATE),
        client.post(CONFIRM, {"testimoni": "x"}),
    ):  # fmt: skip
        assert response.status_code == 404


def test_the_page_previews_confirms_and_gives_the_template(login_as, keeper):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    assert LOAD in main_of(client.get(INVENTORY).content.decode())
    template = client.get(TEMPLATE).content.decode("utf-8-sig")
    assert template.strip() == HEADER
    # La plantilla, tal com surt, és un fitxer vàlid quan s'hi afegeix una peça.
    data = (template + "A-1;Jaquet;M;;\r\nA-2;Trineu <b>;M;;\r\n").encode("utf-8-sig")
    response = client.post(LOAD, {"fitxer": SimpleUploadedFile("inventari.csv", data)})
    html = main_of(response.content.decode())
    assert response.status_code == 200
    assert "Trineu &lt;b&gt;" in html and "Trineu <b>" not in html
    assert not EquipmentItem.objects.exists()
    form = {"testimoni": response.context["preview"]["token"], "exclou_errors": "1"}
    assert client.get(CONFIRM).status_code == 405
    done = client.post(CONFIRM, form, follow=True)
    assert "S&#x27;ha afegit 1 peça" in done.content.decode()
    again = client.post(CONFIRM, form)
    assert again.status_code == 400 and "ja s&#x27;ha carregat" in again.content.decode()
    assert EquipmentItem.objects.get().code == "A-1"


def test_the_page_refuses_no_file_two_files_and_a_big_file(login_as, keeper):  # noqa: F811
    client = login_as(keeper, AREA_ADMIN)
    one = lambda size=9: SimpleUploadedFile("inventari.csv", b"x" * size)  # noqa: E731
    assert client.post(LOAD).status_code == 400
    assert client.post(LOAD, {"fitxer": [one(), one()]}).status_code == 400
    big = client.post(LOAD, {"fitxer": one(bank_statement.MAX_BYTES + 1)})
    assert big.status_code == 413 and "1 MB" in big.content.decode()
