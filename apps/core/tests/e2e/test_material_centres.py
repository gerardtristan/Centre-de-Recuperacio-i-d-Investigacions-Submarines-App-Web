"""ENC-022 (a) al navegador: el responsable de material crea un centre i n'entra la tarifa d'un
tipus; amb la tarifa vigent, «Llogat» s'assigna a «Material dels participants» i la línia surt a la
llista de lloguer del centre (T-M03-05, T-M03-10; RN-M03-06). Pantalles a 1280, 390 i 320 px.
Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_attendance import enrolled
from apps.equipment.models import CentreRate

from .conftest import login_admin, make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_a_centre_tariff_makes_the_rental_work(page, live_server, transactional_db, review):
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    activity = an_outing(manager)
    enrolled(activity, "Alumna")
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_centres')}")
    expect(page.get_by_role("heading", name="Centres de busseig", level=1)).to_be_visible()
    page.get_by_label("Nom del centre").fill("Centre inventat")
    page.get_by_role("button", name="Afegeix el centre").click()
    expect(page.get_by_role("heading", name="Centre inventat", level=1)).to_be_visible()
    page.get_by_label("Material", exact=True).select_option(label="Jaquet")
    page.get_by_label("Cost per al club").fill("10")
    page.get_by_label("Preu de soci").fill("12,50")
    page.get_by_label("Motiu del canvi").fill("Tarifa del centre (inventada).")
    review("material-centre-tarifa-formulari")
    page.get_by_role("button", name="Desa la fila").click()
    expect(page.get_by_text("Tarifa desada.")).to_be_visible()
    expect(
        page.get_by_role("table", name="El que cobra el centre per cada tipus de material")
    ).to_contain_text("12,50")
    review("material-centre")
    assert CentreRate.objects.get().member_price_cents == 1250

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    page.get_by_label("Participant").select_option(label="Alumna Prova")
    page.get_by_label("Llogat").check()
    page.get_by_label("Tipus de material").select_option(label="Jaquet")
    page.get_by_label("Centre", exact=True).select_option(label="Centre inventat")
    page.get_by_role("button", name="Assigna", exact=True).click()
    expect(page.get_by_text("Material assignat.")).to_be_visible()
    page.get_by_role("link", name="Llista de lloguer").click()
    page.get_by_role("button", name="Genera la llista: Centre inventat").click()
    expect(page.get_by_role("table", name="Material per llogar")).to_contain_text("Jaquet")
    review("material-centre-llista-lloguer")
