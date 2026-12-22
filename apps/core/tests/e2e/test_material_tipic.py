"""ENC-022 (b) al navegador: el responsable de material posa el material típic d'un tipus de
sortida i, en una sortida nova d'aquest tipus, la inscripció pregunta el material (T-M03-06, C-81).
Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import states
from apps.activities.tests.helpers import a_personal_account, an_outing
from apps.core.models import LegalText
from conftest import PASSWORD

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_a_template_makes_the_enrolment_ask_for_material(
    page, live_server, transactional_db, review
):
    keeper = make_admin("material.prova", "equipment_manager")
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_typical')}")
    expect(page.get_by_role("heading", name="Material típic", level=1)).to_be_visible()
    review("material-tipic")
    page.get_by_role("link", name="Material típic de Immersió").click()
    page.get_by_label("Jaquet").fill("1")
    page.get_by_label("Ampolla").fill("1")
    review("material-tipic-immersio")
    page.get_by_role("button", name="Desa el material típic").click()
    expect(page.get_by_text("Material típic desat.")).to_be_visible()

    LegalText.objects.create(kind="privacy", version=1, content="Política inventada.")
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(manager, open_to_non_members=True)
    states.publish(outing, by=manager)
    account = a_personal_account()
    account.set_password(PASSWORD)
    account.save()
    page.get_by_role("button", name="Surt").click()
    enrol = reverse("activities:member_enrol", args=[outing.pk])
    page.goto(f"{live_server.url}/entrar/?next={enrol}")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}{enrol}")
    expect(page.get_by_text("Porto el meu").first).to_be_visible()
    expect(page.get_by_text("Jaquet")).to_be_visible()
    review("material-tipic-inscripcio")
