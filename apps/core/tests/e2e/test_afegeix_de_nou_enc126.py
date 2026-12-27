"""ENC-126 (decisió 134) al navegador: «Afegeix-ne un de nou» al final d'un desplegable obre la
finestra comuna, desa l'element i el deixa triat sense perdre el que ja s'havia escrit; un nom
repetit ofereix el que hi ha; en tancar, el focus torna al desplegable; i, sense JavaScript, hi ha
l'enllaç al catàleg. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import catalogue
from apps.activities.models import Place
from apps.activities.tests.helpers import an_open_outing
from apps.equipment.models import EquipmentType

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
HTMX = 30_000
ADD = "+ Afegeix-ne un de nou"
SAVE = "Afegeix-lo i tria'l"


def chosen(select):
    return select.locator("option:checked")


def test_a_place_is_added_without_losing_the_form(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    catalogue.create_place(by=manager, name="Cala inventada")
    login_admin(page, live_server.url, manager.login)
    url = f"{live_server.url}{reverse('administration:activity_outing_add')}"
    page.goto(url)
    page.get_by_label("Títol").fill("Sortida inventada")
    place = page.get_by_label("Lloc", exact=True)
    place.select_option(label="Cala inventada")
    expect(place.locator("option").last).to_have_text(ADD)
    expect(page.get_by_label("Departament").get_by_text(ADD)).to_have_count(0)  # sense M7
    review("formulari-amb-la-opcio")

    # Tancar sense desar: el valor d'abans i el focus al desplegable (criteri 4).
    place.focus()
    place.select_option(label=ADD)
    dialog = page.get_by_role("dialog", name="Lloc nou")
    expect(dialog.get_by_label("Nom")).to_be_focused(timeout=HTMX)
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(place).to_be_focused()
    expect(chosen(place)).to_have_text("Cala inventada")

    # Un nom repetit ofereix el que ja hi és (criteri 2).
    place.select_option(index=0)
    place.select_option(label=ADD)
    dialog.get_by_label("Nom").fill("CALA  inventada")
    dialog.get_by_role("button", name=SAVE).click()
    expect(dialog.get_by_text("Ja n'hi ha un que es diu «Cala inventada».")).to_be_visible(
        timeout=HTMX
    )
    review("lloc-repetit")
    dialog.get_by_role("button", name="Tria «Cala inventada»").click()
    expect(dialog).to_be_hidden()
    expect(chosen(place)).to_have_text("Cala inventada")
    expect(place).to_be_focused()

    # Un de nou: queda triat i la resta del formulari no es toca.
    place.select_option(label=ADD)
    dialog.get_by_label("Nom").fill("Illa inventada")
    review("lloc-nou-finestra")
    dialog.get_by_role("button", name=SAVE).click()
    expect(dialog).to_be_hidden(timeout=HTMX)
    expect(chosen(place)).to_have_text("Illa inventada")
    expect(place).to_have_value(str(Place.objects.get(name="Illa inventada").pk))
    expect(place).to_be_focused()
    expect(place.locator("option").last).to_have_text(ADD)
    expect(page.get_by_label("Títol")).to_have_value("Sortida inventada")
    expect(page).to_have_url(url)
    review("lloc-nou-triat")


def test_the_new_place_is_in_every_dropdown_of_the_page(page, live_server, transactional_db):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager)
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    session, block = page.locator("#id_sessio-place"), page.locator("#id_bloc-place")
    session.evaluate(
        "s => { for (let d = s; (d = d.closest('details:not([open])')); ) d.open = true }"
    )
    session.select_option(label=ADD)
    dialog = page.get_by_role("dialog", name="Lloc nou")
    dialog.get_by_label("Nom").fill("Illa inventada")
    dialog.get_by_role("button", name=SAVE).click()
    expect(chosen(session)).to_have_text("Illa inventada", timeout=HTMX)
    expect(block.locator("option", has_text="Illa inventada")).to_have_count(1)
    expect(chosen(block)).not_to_have_text("Illa inventada")


def test_a_kind_of_material_with_its_fields(page, live_server, transactional_db, review):
    keeper = make_admin("material.prova", "equipment_manager")
    login_admin(page, live_server.url, keeper.login)
    page.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    kind = page.get_by_label("Tipus de material", exact=True)
    kind.evaluate(
        "s => { for (let d = s; (d = d.closest('details:not([open])')); ) d.open = true }"
    )
    page.get_by_label("Notes").fill("Compra inventada")
    kind.select_option(label=ADD)
    dialog = page.get_by_role("dialog", name="Tipus de material nou")
    dialog.get_by_label("Nom del tipus").fill("Càmera inventada")
    review("material-nou-finestra")
    dialog.get_by_role("button", name=SAVE).click()
    expect(dialog).to_be_hidden(timeout=HTMX)
    expect(chosen(kind)).to_have_text("Càmera inventada")
    expect(page.get_by_label("Notes")).to_have_value("Compra inventada")
    assert EquipmentType.objects.filter(name="Càmera inventada").exists()


def test_without_javascript_the_link_goes_to_the_catalogue(browser, live_server, transactional_db):
    keeper = make_admin("material.prova", "equipment_manager")
    context = browser.new_context(java_script_enabled=False)
    plain = context.new_page()
    login_admin(plain, live_server.url, keeper.login)
    plain.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    expect(plain.locator("option", has_text="Afegeix-ne un de nou")).to_have_count(0)
    plain.get_by_role("link", name="Afegeix-ne un de nou").click()
    expect(plain).to_have_url(f"{live_server.url}{reverse('administration:equipment_types')}")
    context.close()
