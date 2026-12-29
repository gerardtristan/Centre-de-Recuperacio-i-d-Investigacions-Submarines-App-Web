"""ENC-022 (a): pantalles dels centres de busseig i les tarifes de lloguer (T-M03-05 i T-M03-25;
RN-M03-06 i 26; CA-M03-05 i 25; MT8). Només dades inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, OutgoingEmail, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import centre_prices, centres
from apps.equipment.models import CentreRate, DiveCentre, EquipmentType

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_centres")


def page(centre):
    return reverse("administration:equipment_centre", args=[centre.pk])


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


@pytest.fixture
def centre(keeper):
    return centres.create_centre(by=keeper, name="Centre inventat")


def rate_data(**extra):
    jacket = EquipmentType.objects.get(name="Jaquet")
    data = {
        "tarifa": "1",
        "tipus": jacket.pk,
        "cost": "10",
        "preu_soci": "12,50",
        "preu_no_soci": "15",
        "des_de": timezone.localdate().isoformat(),
        "motiu": "Tarifa del 2027 (inventada).",
    }
    return {**data, **extra}


def test_the_keeper_creates_edits_and_deactivates_a_centre(login_as, keeper):
    client = login_as(keeper, AREA_ADMIN)
    assert "Afegeix el centre" in main_of(client.get(LIST).content.decode())
    response = client.post(LIST, {"nom": "Centre nou inventat"})
    centre = DiveCentre.objects.get()
    assert response.status_code == 303 and response["Location"] == page(centre)
    data = {
        "desa": "1",
        "nom": "Centre nou",
        "adreca": "Port inventat",
        "correu": "",
        "telefon": "",
    }
    assert client.post(page(centre), data).status_code == 303
    assert client.post(page(centre), {"actiu": "0"}).status_code == 303
    centre.refresh_from_db()
    assert (centre.name, centre.address, centre.active) == ("Centre nou", "Port inventat", False)
    html = main_of(client.get(LIST).content.decode())
    assert "Centre nou" in html and "Desactivat" in html
    assert 'name="tarifa"' not in main_of(client.get(page(centre)).content.decode())


def test_a_repeated_name_is_an_error_of_the_form(login_as, keeper, centre):
    """El servei dona l'error amb el nom del camp del model, que el formulari no té."""
    client = login_as(keeper, AREA_ADMIN)
    other = centres.create_centre(by=keeper, name="Un altre centre inventat")
    for url, data in ((LIST, {}), (page(other), {"desa": "1"})):
        response = client.post(url, {**data, "nom": centre.name})
        assert response.status_code == 200 and "Ja existeix" in response.content.decode()
    assert DiveCentre.objects.filter(name=centre.name).count() == 1


def test_a_new_tariff_is_a_version_with_audit_and_notice(login_as, make_admin, keeper, centre):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    treasurer.notification_email = "tresoreria@example.org"
    treasurer.save()
    client = login_as(keeper, AREA_ADMIN)
    assert client.post(page(centre), rate_data()).status_code == 303
    first = CentreRate.objects.get()
    assert (first.label, first.cost_cents, first.member_price_cents) == ("Jaquet", 1000, 1250)
    assert first.non_member_price_cents == 1500
    # Una altra del mateix tipus és la versió nova de la vigent: la vella no es toca.
    assert client.post(page(centre), rate_data(cost="11")).status_code == 303
    first.refresh_from_db()
    second = CentreRate.objects.exclude(pk=first.pk).get()
    assert first.superseded_by == second and first.cost_cents == 1000
    assert AuditEntry.objects.filter(action=centres.RATE_CREATED).count() == 2
    notices = OutgoingEmail.objects.filter(template="avis-canvi-diners")  # RN-AJ-04
    assert notices.filter(to_address="tresoreria@example.org").count() == 2
    html = main_of(client.get(page(centre)).content.decode())
    assert "11,00" in html and "Tarifa del 2027" in html


def test_a_tariff_without_note_or_in_the_past_shows_the_error(login_as, keeper, centre):
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.post(page(centre), rate_data(des_de="2020-01-01")).content.decode())
    assert "no pot ser anterior a avui" in html
    html = main_of(client.post(page(centre), rate_data(motiu="")).content.decode())
    assert "Aquest camp és obligatori" in html
    # ENC-152: el que s'ha escrit a la fila nova s'hi queda
    assert 'value="12,50"' in html and 'value="15"' in html
    assert not CentreRate.objects.exists()


def test_the_base_price_only_with_ac21(login_as, make_admin, keeper, centre, monkeypatch):  # noqa: F811
    centre_prices.set_price(
        centre, price_member_cents=3800, price_non_member_cents=4500,
        valid_from=timezone.localdate(), note="Inventat.", by=make_admin(R.COURSES_MANAGER),
    )  # fmt: skip
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(page(centre)).content.decode())
    assert "38,00" in html and "45,00" in html and "(no soci)" in html
    monkeypatch.setattr(centre_prices, "can_view", lambda by: False)
    assert "Preu base" not in main_of(client.get(page(centre)).content.decode())


def test_retire_a_line_with_a_note(login_as, keeper, centre):
    client = login_as(keeper, AREA_ADMIN)
    client.post(page(centre), rate_data())
    rate = CentreRate.objects.get()
    data = {"retira": "1", "linia": rate.pk, "data": timezone.localdate().isoformat(), "nota": ""}
    assert "Aquest camp és obligatori" in main_of(client.post(page(centre), data).content.decode())
    data["nota"] = "El centre ja no en lloga (inventat)."
    assert client.post(page(centre), data).status_code == 303
    rate.refresh_from_db()
    assert rate.retired_on == timezone.localdate()
    assert AuditEntry.objects.filter(action=centres.RATE_RETIRED).exists()


def test_the_courses_manager_only_sees(login_as, make_admin, centre):  # noqa: F811
    client = login_as(make_admin(R.COURSES_MANAGER), AREA_ADMIN)  # MT8 «Cons.»
    html = main_of(client.get(page(centre)).content.decode())
    assert "Centre inventat" in html and 'name="tarifa"' not in html
    assert "Afegeix el centre" not in main_of(client.get(LIST).content.decode())
    assert client.post(page(centre), rate_data()).status_code == 404
    assert client.post(LIST, {"nom": "Un altre"}).status_code == 404
    assert client.post(page(centre), {"actiu": "0"}).status_code == 404
    assert not CentreRate.objects.exists() and DiveCentre.objects.get().active


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD, R.INSTRUCTOR])
def test_without_mt8_not_found(login_as, make_admin, centre, role):  # noqa: F811
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(LIST).status_code == 404
    assert client.get(page(centre)).status_code == 404
    assert client.post(page(centre), rate_data()).status_code == 404
