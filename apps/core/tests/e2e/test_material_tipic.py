"""ENC-148 al navegador: el responsable de material fa una llista que parteix d'una altra, la posa
per defecte a un tipus d'activitat i, en una activitat nova, la inscripció pregunta el material
(RN-M03-17, C-81). ENC-036: el material d'una activitat concreta. Pantalles a 1280, 390 i 320 px.
Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import states
from apps.activities.tests.helpers import a_personal_account, an_outing, own_type
from apps.core.models import LegalText
from apps.equipment import lists
from apps.equipment.models import EquipmentList, EquipmentType
from apps.equipment.tests.helpers import default_line
from conftest import PASSWORD

from .conftest import login_admin, make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def add(page, kind, required="Obligatori"):
    """La fila nova, a sota de l'última, sense sortir de la pantalla."""
    page.get_by_role("button", name="Afegeix material").click()
    page.get_by_label("Material nou", exact=True).select_option(label=kind)
    page.locator(".llista-material-nova label", has_text=required).click()
    page.get_by_role("button", name="Desa la llista").click()
    expect(page.get_by_text("Llista desada.")).to_be_visible()
    expect(page.get_by_role("row", name=kind)).to_be_visible()


def test_a_list_makes_the_enrolment_ask_for_material(page, live_server, transactional_db, review):
    keeper = make_admin("material.prova", "equipment_manager")
    base = lists.create_list("Base (inventada)", by=keeper)
    for name, required in (("Jaquet", True), ("Llanterna", False)):
        kind = EquipmentType.objects.get(name=name)
        lists.set_line(base, kind, 1, by=keeper, is_required=required)
    diving = own_type()
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_typical')}")
    expect(page.get_by_role("heading", name="Llistes de material", level=1)).to_be_visible()
    review("llistes-material")
    page.get_by_role("link", name="Llista nova").click()
    # La finestra s'obre després d'un `fetch`: `expect` només espera 5 s.
    page.get_by_role("dialog").get_by_role("heading", name="Llista nova").wait_for()
    review("llista-nova")
    page.get_by_label("Nom de la llista").fill("MINKA (inventada)")
    page.get_by_label("Parteix de").select_option(label="Base (inventada)")
    page.get_by_role("button", name="Crea la llista").click()
    expect(page.get_by_text("Llista creada.")).to_be_visible()
    add(page, "Ampolla")
    add(page, "Boia", "Opcional")
    table = page.locator(".llista-material table")
    expect(table.get_by_role("row", name="Jaquet")).to_contain_text("Base (inventada)")
    expect(table.get_by_role("row", name="Jaquet").get_by_role("button")).to_have_count(0)
    expect(table.get_by_role("row", name="Ampolla")).to_contain_text("Pròpia de MINKA (inventada)")
    review("llista-minka")
    # Una altra persona canvia la mateixa línia mentrestant: no es desa res i es diu què hi ha ara.
    bottle = EquipmentType.objects.get(name="Ampolla")
    lists.set_line(EquipmentList.objects.get(name="MINKA (inventada)"), bottle, 3, by=keeper)
    page.get_by_label("Quantitat: Ampolla").fill("2")
    page.get_by_role("button", name="Desa la llista").click()
    expect(page.get_by_text("Una altra persona ha canviat això")).to_contain_text("(ara, 3)")
    review("llista-canviada-per-dues")
    table.get_by_role("row", name="Boia").get_by_role("button").click()
    expect(table.get_by_role("row", name="Boia")).to_have_count(0)

    page.get_by_role("link", name="Tria a quines activitats es posa sola").click()
    page.get_by_label(diving.name).select_option(label="MINKA (inventada)")
    page.get_by_role("button", name="Desa les llistes per defecte").click()
    expect(page.get_by_text("Llistes per defecte desades.")).to_be_visible()
    page.get_by_role("link", name="MINKA (inventada)", exact=True).click()
    expect(page.get_by_text("Es posa sola a les activitats noves de:")).to_be_visible()
    page.locator("summary", has_text="Arxiva la llista").click()
    expect(page.get_by_role("button", name="Arxiva-la")).to_be_visible()
    review("llista-arxiva")

    LegalText.objects.create(kind="privacy", version=1, content="Política inventada.")
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(manager, outing_type=diving, open_to_non_members=True)
    states.publish(outing, by=manager)
    account = a_personal_account()
    account.set_password(PASSWORD)
    account.save()
    page.reload()
    page.get_by_role("button", name="Surt").click()
    enrol = reverse("activities:member_enrol", args=[outing.pk])
    page.goto(f"{live_server.url}/entrar/?next={enrol}")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}{enrol}")
    expect(page.get_by_text("El porto").first).to_be_visible()
    expect(page.get_by_role("rowheader", name="Jaquet")).to_be_visible()
    review("material-tipic-inscripcio")


def test_the_material_of_one_activity_is_edited_apart_from_the_list(
    page, live_server, transactional_db, review
):
    """ENC-036: el responsable de material hi arriba des de «Llistes de material»; qui gestiona
    l'activitat, des de la seva fitxa."""
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    # Un tipus propi: desactivar-ne un dels inicials no es desfaria en acabar la prova.
    buoy = EquipmentType.objects.create(name="Boia inventada", sizing="none")
    for name, quantity in (("Jaquet", 1), ("Ploms", 2), (buoy.name, 1)):
        default_line(name, quantity, outing_type=own_type())
    outing = an_outing(manager, title="Sortida inventada", outing_type=own_type())
    states.publish(outing, by=manager)
    EquipmentType.objects.filter(pk=buoy.pk).update(active=False)

    login_admin(page, live_server.url, keeper.login)
    page.goto(f"{live_server.url}{reverse('administration:equipment_typical')}")
    row = page.get_by_role("row", name=outing.title)
    expect(row).to_contain_text("Boia inventada × 1 (desactivat)")
    review("llistes-material-activitats")
    row.get_by_role("link").click()
    # ENC-044: un tipus desactivat que encara hi és ho diu, i es pot treure.
    expect(page.get_by_role("row", name="Boia inventada")).to_contain_text("tipus desactivat")
    expect(page.get_by_label("Jaquet: quantitat")).to_have_value("1")
    page.get_by_label("Material nou", exact=True).select_option(label="Aletes")
    page.get_by_label("Material nou: obligatori o opcional").select_option(label="Opcional")
    page.get_by_role("row", name="Boia inventada").get_by_role("checkbox").check()
    page.get_by_role("button", name="Desa el material de l'activitat").click()
    expect(page.get_by_text("Material de l'activitat desat.")).to_be_visible()
    expect(page.get_by_role("row", name="Boia inventada")).to_have_count(0)
    review("material-activitat-propia")

    page.get_by_role("button", name="Surt").click()
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    review("fitxa-activitat")
    page.get_by_role("main").get_by_role("link", name="Llista de material").click()
    expect(page.get_by_label("Aletes: obligatori o opcional")).to_have_value("0")


def test_another_type_says_what_happened_to_the_material(
    page, live_server, transactional_db, review
):
    """P-1350 (decisió 139)."""
    manager = make_admin("cursos.prova", "courses_manager")
    default_line("Jaquet", outing_type=own_type())
    outing = an_outing(manager, title="Sortida inventada", busseig=True)
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_edit', args=[outing.pk])}")
    page.get_by_label("Tipus d'activitat").select_option(label=own_type().name)
    # El formulari del tipus nou arriba sol: fins llavors, el botó encara és el de l'altre.
    asked = page.locator('[name="camps_de"]')
    expect(asked).to_have_value(str(own_type().pk), timeout=15_000)
    page.get_by_role("button", name="Desa l'activitat").click()
    notice = page.get_by_role("status").filter(has_text="El material s'ha canviat")
    expect(notice).to_be_visible()
    review("avis-canvi-de-tipus")
    notice.get_by_role("link", name="Material de l'activitat").click()
    expect(page.get_by_label("Jaquet: quantitat")).to_have_value("1")


def test_enrolling_in_a_diving_outing_with_the_initial_list(
    page, live_server, transactional_db, review
):
    """P-1348 (decisió 139): «Busseig» tal com ve, 12 obligatoris i 2 opcionals, fins al final."""
    LegalText.objects.create(kind="privacy", version=1, content="Política inventada.")
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(manager, title="Sortida inventada", open_to_non_members=True, busseig=True)
    states.publish(outing, by=manager)
    account = a_personal_account()
    account.set_password(PASSWORD)
    account.save()
    enrol = reverse("activities:member_enrol", args=[outing.pk])
    page.goto(f"{live_server.url}/entrar/?next={enrol}")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page).to_have_url(f"{live_server.url}{enrol}")
    own = page.locator("label", has=page.locator('input[type="radio"][value="own"]'))
    expect(own).to_have_count(12)
    expect(page.get_by_label("en vull")).to_have_count(2)
    review("inscripcio-busseig")
    for choice in own.all():
        choice.click()
    page.get_by_label("Data de naixement").fill("1990-05-01")
    page.get_by_role("button", name="Inscriu-me").click()
    expect(page.get_by_text("Inscripció feta")).to_be_visible()
