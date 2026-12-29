"""ENC-022 (b) al navegador: el responsable de material posa el material típic d'un tipus de
sortida i, en una sortida nova d'aquest tipus, la inscripció pregunta el material (T-M03-06, C-81).
ENC-036: la llista d'una activitat concreta. Pantalles a 1280, 390 i 320 px. Només dades
inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import states
from apps.activities.tests.helpers import a_personal_account, an_outing
from apps.core.models import LegalText
from apps.equipment import typical
from apps.equipment.models import EquipmentType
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
    page.get_by_role("link", name="Sortida de busseig").click()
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


def test_the_material_of_one_activity_is_edited_apart_from_the_template(
    page, live_server, transactional_db, review
):
    """ENC-036: el responsable de material hi arriba des de «Material típic»; qui gestiona
    l'activitat, des de la seva fitxa."""
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(manager, title="Sortida inventada d'abans de la plantilla")
    states.publish(outing, by=manager)
    for name, quantity in (("Jaquet", 1), ("Ploms", 2)):
        kind = EquipmentType.objects.get(name=name)
        typical.set_template_line(kind, quantity, by=keeper, outing_type=outing.outing_type)
    # Un tipus propi: desactivar-ne un dels inicials no es desfaria en acabar la prova.
    buoy = EquipmentType.objects.create(name="Boia inventada", sizing="none")
    typical.set_template_line(buoy, 1, by=keeper, outing_type=outing.outing_type)
    EquipmentType.objects.filter(pk=buoy.pk).update(active=False)

    login_admin(page, live_server.url, keeper.login)
    page.goto(f"{live_server.url}{reverse('administration:equipment_typical')}")
    row = page.get_by_role("row", name=outing.title)
    expect(row).to_contain_text("Segueix la plantilla")
    expect(row).to_contain_text("Boia inventada × 1 (desactivat)")
    review("material-tipic-activitats")
    row.get_by_role("link").click()
    expect(page.get_by_text("Aquesta activitat encara no té llista pròpia.")).to_be_visible()
    # ENC-044: un tipus desactivat que encara hi és ho diu, i amb un zero es treu.
    expect(page.get_by_label("Boia inventada")).to_have_accessible_description(
        "Tipus desactivat: no es demana a les inscripcions noves. Per treure'l, posa-hi un zero."
    )
    expect(page.get_by_label("Jaquet")).to_have_value("1")
    page.get_by_label("Aletes").fill("1")
    review("material-activitat-plantilla")
    page.get_by_label("Boia inventada").fill("0")
    page.get_by_role("button", name="Desa el material de l'activitat").click()
    expect(page.get_by_text("Material típic de l'activitat desat.")).to_be_visible()
    expect(page.get_by_text("Aquesta activitat encara no té llista pròpia.")).to_have_count(0)
    expect(page.get_by_label("Boia inventada")).to_have_count(0)
    review("material-activitat-propia")

    page.get_by_role("button", name="Surt").click()
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    review("fitxa-activitat")
    page.get_by_role("main").get_by_role("link", name="Material típic").click()
    expect(page.get_by_label("Aletes")).to_have_value("1")
