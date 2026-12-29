"""ENC-151 (b): la pantalla «Costos i preus» i qui hi entra (decisió 134). El càlcul i el que es
desa, a `test_costos_preus_enc151.py`. Només dades inventades."""

import re
from html import unescape

import pytest

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import prices
from apps.equipment.models import EquipmentAssignment

from .test_assignments import keeper, manager  # noqa: F401 (fixtures)
from .test_costos_preus_enc151 import (  # noqa: F401 (fixtures)
    WHY,
    activity,
    amounts,
    centre,
    key,
    lend,
    save,
    three,
    treasurer,
)
from .test_graella_enc150 import page

pytestmark = pytest.mark.django_db
R = Role.Code


@pytest.mark.parametrize("status", [Activity.Status.CLOSED, Activity.Status.CANCELLED])
def test_a_closed_activity_does_not_offer_it(activity, three, treasurer, status, login_as):  # noqa: F811
    Activity.objects.filter(pk=activity.pk).update(status=status, cancellation_reason="Vent.")
    client = login_as(treasurer, AREA_ADMIN)
    assert "?costos=" not in client.get(page(activity)).content.decode()
    html = client.get(f"{page(activity)}?costos=").content.decode()
    assert "ja no es canvien" in html and "?costos=&amp;empremta" not in html


def shown(client, url):
    html = unescape(main_of(client.get(url).content.decode()))
    return re.sub(r"\s+", " ", html)


def test_the_screen_and_the_saving(activity, three, treasurer, keeper, login_as):  # noqa: F811
    lend(activity, keeper)
    client, url = login_as(treasurer, AREA_ADMIN), f"{page(activity)}?costos="
    assert 'href="?costos="' in shown(client, page(activity))
    html = shown(client, url)
    assert "El club hi guanya 2,00 € per unitat" in html and "Centre X" in html
    assert "Els càrrecs al participant estan apagats" in html
    assert html.count("boto-principal") == 1
    action = re.search(r'<form method="post" action="([^"]*costos[^"]*)"', html).group(1)
    field = f"preu_{key(three[0])}"
    lost = client.post(action, {field: "9", "motiu": WHY})
    html = unescape(lost.content.decode())
    assert lost.status_code == 200 and "Desa igualment" in html
    assert "El club hi perd 1,00\xa0€ per unitat" in html and 'value="9"' in html
    action = re.search(r'<form method="post" action="([^"]*costos[^"]*)"', html).group(1)
    assert client.post(action, {field: "9", "motiu": WHY}).status_code == 303
    assert amounts(three[0]) == [(1000, 900)]
    one = shown(client, f"{page(activity)}?costos={key(three[0])}")
    assert "Jaquet, un a un" in one
    assert "Ana Prova" in one and html.count("Un a un") == 2
    assert client.get(f"{page(activity)}?costos=res").status_code == 404


def test_who_can_change_what(activity, three, keeper, manager, make_admin, login_as):  # noqa: F811
    """El responsable de material, les tarifes i, per tant, el llogat; el cost d'ús, no. El de
    cursos i l'instructor no canvien cap tarifa: ni entren ni en veuen l'enllaç."""
    club = lend(activity, keeper)
    lines = {line.rows[0].origin: line for line in prices.screen(activity, by=keeper).lines}
    assert "No tens permís" in lines["club"].lock and not lines["rented"].lock
    assert save(activity, keeper, club, cost="1")[0] == 0
    assert save(activity, keeper, three[0], cost="9")[0] == 3
    for who in (manager, make_admin(R.INSTRUCTOR), make_admin(R.BOARD)):
        client = login_as(who, AREA_ADMIN)
        assert client.get(f"{page(activity)}?costos=").status_code == 404
        assert client.post(f"{page(activity)}?costos=", {}).status_code == 404
        assert "?costos=" not in client.get(page(activity)).content.decode()
    assert EquipmentAssignment.objects.get(pk=club.pk).cost_cents == 400
