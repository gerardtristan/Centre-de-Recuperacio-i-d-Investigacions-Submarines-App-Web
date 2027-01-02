"""ENC-169 (§6.39): la finestra comuna, amb el mostrari i només amb teclat: l'acció destructiva no
té el focus en obrir, Tab no passa al fons, Esc tanca només la capa de dalt, el focus torna a qui
l'ha obert i a 390 px surt de baix."""

import pyotp
import pytest
from django.utils import timezone
from playwright.sync_api import expect

from .conftest import TOTP_KEY, login_admin, make_admin, menu_entry
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e

IN_DIALOG = "!!document.activeElement.closest('dialog') || document.activeElement === document.body"


def test_dialog_layers_and_focus(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.emulate_media(reduced_motion="reduce")
    page.goto(f"{live_server.url}/en-construccio/peces-llistat/")
    opener = page.locator("summary", has_text="Treu el document")
    opener.focus()
    page.keyboard.press("Enter")

    first = page.get_by_role("dialog", name="Vols treure el document?")
    expect(first.get_by_role("button", name="Deixa'l")).to_be_focused()
    for _ in range(5):
        page.keyboard.press("Tab")
        assert page.evaluate(IN_DIALOG)

    first.locator("summary").click()
    second = page.get_by_role("dialog", name="Què hi ha a dins?")
    expect(second).to_be_visible()
    review("dialeg-dues-capes")
    page.keyboard.press("Escape")
    expect(second).to_be_hidden()
    expect(first).to_be_visible()
    page.keyboard.press("Escape")
    expect(first).to_be_hidden()
    expect(opener).to_be_focused()

    page.set_viewport_size({"width": 390, "height": 844})
    opener.click()
    box = first.bounding_box()
    assert box["x"] == 0 and box["width"] == 390 and round(box["y"] + box["height"]) == 844
    review("dialeg-mobil")
    first.get_by_role("button", name="Deixa'l").click()
    expect(first).to_be_hidden()
    expect(page.locator("details", has=opener).get_by_text("Deixa de veure's")).to_be_hidden()


def test_a_slow_link_takes_the_layer_that_is_free_when_it_arrives(
    page, live_server, builder, member, settings
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/peces-llistat/")
    held = []
    page.route("**/tarda/", lambda route: held.append(route))
    link = '<a href="/tarda/" data-dialeg>Tarda</a>'
    page.locator("main").evaluate("(m, html) => m.insertAdjacentHTML('beforeend', html)", link)
    page.get_by_role("link", name="Tarda").click()
    opener = page.locator("summary", has_text="Treu el document")
    opener.click()
    first = page.get_by_role("dialog", name="Vols treure el document?")
    expect(first).to_be_visible()
    held[0].fulfill(
        content_type="text/html", body="<div data-dialeg-contingut><h2>Ha arribat</h2></div>"
    )
    late = page.get_by_role("dialog", name="Ha arribat")
    expect(late).to_be_visible()
    page.keyboard.press("Escape")
    expect(late).to_be_hidden()
    expect(first.locator("summary")).to_be_visible()  # la primera no s'ha tocat
    page.keyboard.press("Escape")
    expect(first).to_be_hidden()
    opener.click()
    expect(first.locator("summary")).to_be_visible()  # el plegable ha recuperat el que hi havia


def open_roles(page, base_url, texts):
    make_admin("bernat.prova", "instructor")
    login_admin(page, base_url, texts.login)
    menu_entry(page, "Comptes d'administrador").click()
    page.get_by_role("link", name="Rols de bernat.prova").click()
    return page.get_by_role("link", name="Retira el rol")


def test_role_removal_in_the_dialog_asks_before_losing_text(page, live_server, texts, review):
    link = open_roles(page, live_server.url, texts)
    link.click()
    dialog = page.get_by_role("dialog", name="Què canviarà")
    expect(dialog.get_by_role("link", name="Deixa el rol")).to_be_focused()
    dialog.get_by_label("Nota").fill("Plega del club")
    page.keyboard.press("Escape")
    question = page.get_by_role("dialog", name="Vols sortir sense fer res?")
    review("rol-sortir-amb-text")
    question.get_by_role("button", name="Continua escrivint").click()
    expect(dialog.get_by_label("Nota")).to_have_value("Plega del club")

    dialog.get_by_role("link", name="Deixa el rol").click()
    question.get_by_role("button", name="Surt i perd el text").click()
    expect(dialog).to_be_hidden()
    expect(link).to_be_focused()

    # Només una casella marcada també és un canvi: Esc ho demana.
    link.click()
    dialog.get_by_label("He revisat el resum i el compte afectat").check()
    page.keyboard.press("Escape")
    question.get_by_role("button", name="Surt i perd el text").click()
    expect(dialog).to_be_hidden()

    link.click()
    expect(dialog.get_by_label("Nota")).to_have_value("")
    dialog.get_by_label("Nota").fill("Plega del club")
    dialog.get_by_label("El teu codi TOTP").fill(
        pyotp.TOTP(TOTP_KEY).at(timezone.now(), counter_offset=1)
    )
    dialog.get_by_label("He revisat el resum i el compte afectat").check()
    review("rol-retirar-finestra")
    dialog.get_by_role("button", name="Retira el rol").click()
    expect(page.get_by_text("Canvi desat.")).to_be_visible()


@pytest.mark.parametrize("case", ["sense_guio", "sessio_caducada", "no_trobat"])
def test_the_link_navigates_when_there_is_no_dialog(page, live_server, texts, page_checks, case):
    if case == "sense_guio":
        page_checks.ignore("net::ERR_FAILED")  # el guió que la prova talla
        page.route("**/js/dialeg*", lambda route: route.abort())
    link = open_roles(page, live_server.url, texts)
    if case == "sessio_caducada":
        page.wait_for_load_state("networkidle")  # les pestanyes ja han demanat els noms
        page.context.clear_cookies()
    if case == "no_trobat":
        page_checks.expect(404, "/gestio/no-hi-es/")
        link.evaluate("a => a.setAttribute('href', '/gestio/no-hi-es/')")
    link.click()
    if case == "sense_guio":
        expect(page.get_by_role("heading", name="Què canviarà")).to_be_visible()
    elif case == "sessio_caducada":
        expect(page.get_by_role("heading", name="Entrada d'administració")).to_be_visible()
    else:
        expect(page).to_have_url(f"{live_server.url}/gestio/no-hi-es/")
    expect(page.locator("dialog.dialeg-comu[open]")).to_have_count(0)


def test_member_bar_hides_while_typing(page, live_server, builder, member):
    page.set_viewport_size({"width": 390, "height": 844})
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/socis/perfil/")
    bar = page.locator(".ramillete")
    expect(bar).to_be_visible()
    field = page.locator("main input[type=email]").first
    field.focus()
    expect(bar).to_be_hidden()
    field.blur()
    expect(bar).to_be_visible()
