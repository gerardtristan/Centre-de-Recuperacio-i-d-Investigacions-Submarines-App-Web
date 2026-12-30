"""ENC-153 (§6.51; RN-M01-110): la peça de la cerca global, al mostrari, amb les respostes del
servidor simulades. Només amb teclat; el text va per POST i no queda ni a l'adreça ni al navegador;
a 390 px res no surt de la pantalla."""

from urllib.parse import quote

import pytest
from django.conf import settings as django_settings
from django.template.loader import render_to_string
from playwright.sync_api import expect

from apps.previews.screens import cerca_global

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

STORED = "JSON.stringify([{...localStorage}, {...sessionStorage}])"


def test_global_search_with_the_keyboard(
    page, live_server, transactional_db, settings, review, page_checks
):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_admin(page, live_server.url, make_admin("cerca.prova", "equipment_manager").login)

    sent, status = [], {"code": 200}

    def answer(route):
        sent.append(route.request.post_data or "")
        context = {**cerca_global.CONTEXT, "searched": "q=palamos" in sent[-1]}
        if not context["searched"]:
            context["groups"] = []
        body = render_to_string("core/_cerca_resultats.html", context)
        route.fulfill(status=status["code"], content_type="text/html", body=body)

    page.route("**/cerca-global/resultats/", answer)
    preview = f"/{django_settings.ADMIN_URL_PATH}/en-construccio/cerca-global/"
    page.goto(f"{live_server.url}{preview}")
    address = page.url
    endpoint = f"{preview}resultats/"
    page_checks.expect(429, endpoint)
    page_checks.expect(500, endpoint)
    # la peça anul·la la cerca d'abans a cada tecla i en tancar
    page_checks.ignore("cerca-global/resultats/ (net::ERR_ABORTED)")

    dialog = page.get_by_role("dialog", name="Cerca-ho tot")
    box = dialog.get_by_role("combobox")
    button = page.get_by_role("button", name="Cerca-ho tot")
    button.focus()
    page.keyboard.press("Enter")
    expect(box).to_be_focused()
    expect(dialog.locator(".cerca-estat")).to_contain_text("Escriu almenys 2 lletres")
    assert f"recent={quote(preview, safe='')}" in sent[0]  # només el camí

    page.keyboard.type("palamos")
    options = dialog.get_by_role("option")
    expect(options).to_have_count(5)
    # «Obre el llistat» no hi compta
    expect(dialog.get_by_role("status")).to_have_text("4 resultats")
    expect(options.first).to_have_attribute("aria-selected", "true")
    expect(dialog.locator("mark").first).to_have_text("Palamós")  # sense accents ni majúscules
    page.keyboard.press("ArrowDown")
    expect(options.nth(1)).to_have_attribute("aria-selected", "true")
    expect(box).to_have_attribute("aria-activedescendant", "cerca-r1-2")
    page.keyboard.press("ArrowUp")
    page.keyboard.press("ArrowUp")
    expect(options.last).to_have_attribute("aria-selected", "true")  # fa la volta
    # Teletipo (ENC-157): la marca llisca fins a la fila triada.
    page.wait_for_function(
        """() => { const q = s => document.querySelector('[data-cerca] ' + s);
                   const m = q('.cerca-marc').getBoundingClientRect();
                   const f = q('[aria-selected=true]').getBoundingClientRect();
                   return Math.abs(m.y - f.y) < 1 && Math.abs(m.height - f.height) < 1; }"""
    )
    review("cerca-global")
    assert page.url == address and "palamos" not in page.evaluate(STORED)

    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(button).to_be_focused()
    expect(page.locator("[data-cerca] [data-cerca-text]")).to_have_count(0)  # cap nom a la pàgina

    # Ctrl+K des d'un camp de text: s'obre i no es perd el que hi ha escrit
    field = "'<input id=camp>'"
    page.evaluate(f"document.querySelector('main').insertAdjacentHTML('beforeend', {field})")
    page.locator("#camp").fill("a mitges")
    page.keyboard.press("Control+k")
    expect(box).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#camp")).to_have_value("a mitges")
    expect(page.locator("#camp")).to_be_focused()

    status["code"] = 429
    page.keyboard.press("Control+k")
    expect(dialog.locator(".cerca-estat")).to_contain_text("Massa cerques seguides")
    status["code"] = 500
    page.keyboard.type("error")
    expect(dialog.locator(".cerca-estat")).to_contain_text("No s'ha pogut cercar")
    page.keyboard.press("Escape")

    status["code"] = 200
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    button.click()
    page.keyboard.type("palamos")
    expect(options).to_have_count(5)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    review("cerca-global-oberta")
