"""ENC-126 (decisió 134) al navegador: «Afegeix-ne un de nou» als desplegables de catàleg.
Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.contrib.sessions.models import Session
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import catalogue
from apps.activities.tests.helpers import an_open_outing

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
HTMX = 30_000
ADD = "+ Afegeix-ne un de nou"
SAVE = "Afegeix-lo i tria'l"
OPEN = "s => { for (let d = s; (d = d.closest('details:not([open])')); ) d.open = true }"


def chosen(select):
    return select.locator("option:checked")


def test_a_place_is_added_without_losing_the_form(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    catalogue.create_place(by=manager, name="Cala inventada")
    login_admin(page, live_server.url, manager.login)
    url = f"{live_server.url}{reverse('administration:activity_outing_add')}"
    page.goto(url)
    page.get_by_label("Tipus d'activitat").select_option(label="Sortida de busseig")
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
    repeated = dialog.get_by_text("Ja n'hi ha un que es diu «Cala inventada».")
    expect(repeated).to_be_visible(timeout=HTMX)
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
    expect(place).to_be_focused()
    expect(page.get_by_label("Títol")).to_have_value("Sortida inventada")
    expect(page).to_have_url(url)
    review("lloc-nou-triat")


def test_the_new_place_is_in_every_dropdown_of_the_page(page, live_server, transactional_db):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager)
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    session, block = page.locator("#id_sessio-place"), page.locator("#id_bloc-place")
    session.evaluate(OPEN)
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
    kind.evaluate(OPEN)
    page.get_by_label("Notes").fill("Compra inventada")
    kind.select_option(label=ADD)
    dialog = page.get_by_role("dialog", name="Tipus de material nou")
    dialog.get_by_label("Nom del tipus").fill("Càmera inventada")
    review("material-nou-finestra")
    dialog.get_by_role("button", name=SAVE).click()
    expect(dialog).to_be_hidden(timeout=HTMX)
    expect(chosen(kind)).to_have_text("Càmera inventada")
    expect(page.get_by_label("Notes")).to_have_value("Compra inventada")


def test_without_javascript_the_link_goes_to_the_catalogue(browser, live_server, transactional_db):
    keeper = make_admin("material.prova", "equipment_manager")
    plain = browser.new_page(java_script_enabled=False)
    login_admin(plain, live_server.url, keeper.login)
    plain.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    expect(plain.locator("option", has_text="Afegeix-ne un de nou")).to_have_count(0)
    plain.get_by_role("link", name="Afegeix-ne un de nou").click()
    expect(plain).to_have_url(f"{live_server.url}{reverse('administration:equipment_types')}")
    plain.close()


# --- Després de la revisió: l'enllaç directe, el teclat i no perdre el formulari ------------


@pytest.fixture
def outing_form(page, live_server, transactional_db):
    """El formulari d'una sortida amb el títol escrit (amb tecles: sense cap gest, el navegador no
    pregunta mai abans de marxar) i les preguntes del navegador, que es contesten «queda't»."""
    manager = make_admin("cursos.prova", "courses_manager")
    catalogue.create_place(by=manager, name="Cala inventada")
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_outing_add')}")
    page.get_by_label("Tipus d'activitat").select_option(label="Sortida de busseig")
    page.get_by_label("Títol").press_sequentially("Sortida inventada")
    page.asked = []
    page.on("dialog", lambda question: (page.asked.append(question.type), question.dismiss()))
    page.windows = []  # les peticions de la finestra
    page.on("request", lambda r: page.windows.append(r.url) if "/llocs/afegeix/" in r.url else None)
    return page


def test_the_link_itself_chooses_in_its_own_dropdown(page, live_server, transactional_db):
    """Un lector de pantalla pot activar l'enllaç sense passar per l'opció."""
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager)
    login_admin(page, live_server.url, manager.login)
    url = f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}"
    page.goto(url)
    dialog = page.get_by_role("dialog", name="Lloc nou")
    for field, name in (("sessio", "Illa inventada"), ("bloc", "Cova inventada")):
        select = page.locator(f"#id_{field}-place")
        select.evaluate(OPEN)
        select.evaluate("s => s.nextElementSibling.querySelector('a').click()")
        dialog.get_by_label("Nom").fill(name)
        dialog.get_by_role("button", name=SAVE).click()
        expect(chosen(select)).to_have_text(name, timeout=HTMX)
        expect(page).to_have_url(url)
    expect(chosen(page.locator("#id_sessio-place"))).to_have_text("Illa inventada")


def test_the_arrows_on_a_closed_dropdown_open_nothing(outing_form):
    page = outing_form
    place = page.get_by_label("Lloc", exact=True)
    place.focus()
    for key in ("ArrowDown", "ArrowDown", "End", "PageDown"):
        page.keyboard.press(key)
    page.wait_for_load_state("networkidle")
    expect(chosen(place)).to_have_text("Cala inventada")
    assert page.windows == []
    # Triar-la de debò, després de les fletxes, sí que obre. (La llista nativa oberta amb tecles no
    # es prova aquí: el Chromium sense finestra en perd mentre carrega i peta si es queda oberta.)
    place.select_option(label=ADD)
    expect(page.get_by_role("dialog", name="Lloc nou")).to_be_visible(timeout=HTMX)
    assert len(page.windows) == 1


def test_choosing_right_after_an_arrow_opens_even_if_the_clock_is_late(outing_form):
    page = outing_form
    page.evaluate("() => { window.setTimeout = () => 0; }")  # un ordinador molt carregat
    place = page.get_by_label("Lloc", exact=True)
    place.focus()
    page.keyboard.press("End")
    assert page.windows == []
    place.select_option(label=ADD)
    expect(page.get_by_role("dialog", name="Lloc nou")).to_be_visible(timeout=5_000)


def test_a_window_that_cannot_load_does_not_lose_the_form(outing_form, page_checks):
    page = outing_form
    page_checks.ignore("net::ERR_FAILED")
    page.route("**/llocs/afegeix/", lambda route: route.abort())
    with page.expect_event("dialog", timeout=HTMX):
        page.get_by_label("Lloc", exact=True).select_option(label=ADD)
    expect(page.get_by_label("Títol")).to_have_value("Sortida inventada")
    assert page.asked == ["beforeunload"]


def test_an_expired_session_when_saving_does_not_lose_the_form(outing_form, page_checks):
    page = outing_form
    page_checks.expect(401, reverse("administration:place_quick_add"))
    page.get_by_label("Lloc", exact=True).select_option(label=ADD)
    dialog = page.get_by_role("dialog", name="Lloc nou")
    dialog.get_by_label("Nom").fill("Illa inventada")
    page.wait_for_load_state("networkidle")  # cap petició en vol amb la sessió que s'esborra
    Session.objects.all().delete()
    with page.expect_event("dialog", timeout=HTMX):
        dialog.get_by_role("button", name=SAVE).click()
    expect(page.get_by_label("Títol")).to_have_value("Sortida inventada")
    assert page.asked == ["beforeunload"]


def test_saving_and_sending_the_form_asks_nothing(outing_form):
    page = outing_form
    page.get_by_label("Lloc", exact=True).select_option(label=ADD)
    dialog = page.get_by_role("dialog", name="Lloc nou")
    dialog.get_by_label("Nom").fill("Illa inventada")
    dialog.get_by_role("button", name=SAVE).click()
    expect(dialog).to_be_hidden(timeout=HTMX)
    with page.expect_navigation(timeout=HTMX):
        page.locator("form:has(#id_place)").evaluate(
            "f => { f.noValidate = true; f.requestSubmit() }"
        )
    expect(chosen(page.get_by_label("Lloc", exact=True))).to_have_text("Illa inventada")
    assert page.asked == []


# El navegador pot avisar que la finestra s'ha tancat quan ja se n'obre una altra.
LATE_CLOSE = """() => document.addEventListener('close', event => {
  if (!event.isTrusted) return;
  event.stopImmediatePropagation();
  setTimeout(() => event.target.dispatchEvent(new Event('close')), 1500);
}, true)"""


def test_a_window_opened_right_after_closing_is_not_emptied(outing_form):
    page = outing_form
    page.evaluate(LATE_CLOSE)
    place = page.get_by_label("Lloc", exact=True)
    name = page.get_by_role("dialog", name="Lloc nou").get_by_label("Nom")
    place.select_option(label=ADD)
    expect(name).to_be_focused(timeout=HTMX)
    page.keyboard.press("Escape")
    place.select_option(label=ADD)
    name.fill("Illa inventada", timeout=HTMX)
    page.wait_for_timeout(1600)  # l'avís que arriba tard
    expect(name).to_have_value("Illa inventada")
    expect(page.locator("dialog[open] h1")).to_have_count(1)


def test_sending_the_form_right_after_saving_asks_nothing(outing_form):
    page = outing_form
    page.evaluate(LATE_CLOSE)
    page.get_by_label("Lloc", exact=True).select_option(label=ADD)
    dialog = page.get_by_role("dialog", name="Lloc nou")
    dialog.get_by_label("Nom").fill("Illa inventada")
    dialog.get_by_role("button", name=SAVE).click()
    expect(dialog).to_be_hidden(timeout=HTMX)
    with page.expect_navigation(timeout=HTMX):
        page.locator("form:has(#id_place)").evaluate(
            "f => { f.noValidate = true; f.requestSubmit() }"
        )
    assert page.asked == []
