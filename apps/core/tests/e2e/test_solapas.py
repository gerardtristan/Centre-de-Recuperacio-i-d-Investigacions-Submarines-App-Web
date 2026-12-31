"""Solapas, la barra de pestanyes de tota l'administració (T-DX-07, ENC-155; §6.11; RN-M01-110).

El menú canvia la pestanya on ets; una fitxa n'obre una de nova o salta a la que hi ha; «+» obre
l'inici. Al navegador només hi ha adreces: els noms els dona el servidor cada cop i el que ja no es
pot obrir perd la pestanya. En tornar-hi, la pantalla és al mateix punt.
"""

import json

import pytest
from django.conf import settings
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e

STORED = "sessionStorage.getItem('cris-solapes')"
TITLES = "**/pestanyes/titols/"
FITS = "a => a.scrollWidth <= a.clientWidth"


@pytest.fixture
def other(builder):
    return builder.paid_member(
        "Rita",
        "Prova Inventada",
        "rita.prova@example.org",
        builder.full,
        privacy=True,
        membership_terms=True,
    )


def paths(member, other):
    base = f"/{settings.ADMIN_URL_PATH}/"
    return base, f"{base}socis/", f"{base}socis/{member.pk}/", f"{base}socis/{other.pk}/"


def names(member, other):
    _, lst, one, two = paths(member, other)
    return {
        lst: "Llistat de socis",
        one: f"Soci {member.member_number:04d} · {member.person}",
        two: f"Soci {other.member_number:04d} · {other.person}",
    }


def tabs(page):
    return page.get_by_role("navigation", name="Pestanyes obertes").locator(".solapes-llista a")


def cross(page, box, title):
    """La × d'una pestanya, dins la tira o la llista del mòbil."""
    entry = page.locator(f"{box} li").filter(has_text=title)
    return entry.get_by_role("button", name="Tanca la pestanya")


def test_tabs_for_every_screen_without_names_in_the_browser(
    page, live_server, secretary, member, other, review, page_checks
):
    home, lst, one, two = paths(member, other)
    titles = names(member, other)
    login_admin(page, live_server.url, secretary.login)
    page.goto(live_server.url + home)
    expect(tabs(page)).to_have_text(["Pàgina nova"])

    # El menú canvia la pestanya on ets; una fitxa n'obre una de nova.
    page.goto(live_server.url + lst)
    expect(tabs(page)).to_have_text(["Llistat de socis"])
    page.goto(live_server.url + one)
    expect(tabs(page)).to_have_text(["Llistat de socis", titles[one]])
    page.goto(live_server.url + two)
    expect(tabs(page)).to_have_text(["Llistat de socis", titles[one], titles[two]])
    # P-1420 C: totes de la mateixa mida, menys l'oberta si el títol no hi cap, que creix.
    widths = tabs(page).evaluate_all("l => l.map(a => a.parentElement.offsetWidth)")
    assert widths[0] == widths[1] < widths[2], widths
    assert tabs(page).nth(2).evaluate(FITS)
    assert not tabs(page).nth(1).evaluate(FITS)
    review("tres-pestanyes")

    # Una pestanya porta a la seva pantalla, i una fitxa ja oberta s'hi salta.
    tabs(page).first.click()
    expect(page).to_have_url(live_server.url + lst)
    expect(tabs(page).nth(2)).to_have_text(titles[two])
    widths = tabs(page).evaluate_all("l => l.map(a => a.parentElement.offsetWidth)")
    assert len(set(widths)) == 1, widths  # el títol de l'oberta ja s'hi llegeix: cap no creix
    page.goto(live_server.url + one)
    expect(tabs(page)).to_have_count(3)
    expect(tabs(page).nth(1)).to_have_attribute("aria-current", "page")

    stored = page.evaluate(STORED)
    assert "Pere" not in stored and "Rita" not in stored  # cap nom al navegador

    # Teclat: fletxes, Inici, Fi i Supr; Maj+fletxa reordena.
    tabs(page).nth(1).focus()
    page.keyboard.press("End")
    expect(tabs(page).nth(2)).to_be_focused()
    page.keyboard.press("Home")
    expect(tabs(page).first).to_be_focused()
    page.keyboard.press("ArrowLeft")
    expect(tabs(page).nth(2)).to_be_focused()
    page.keyboard.press("Shift+ArrowLeft")  # Alt+fletxa és del navegador
    expect(tabs(page)).to_have_text(["Llistat de socis", titles[two], titles[one]])
    expect(tabs(page).nth(1)).to_be_focused()

    # El nom d'una altra pestanya que no hi cap corre amb el focus; amb el moviment reduït, no.
    long = tabs(page).nth(1)
    running = "a => getComputedStyle(a.firstChild).animationName"
    assert long.evaluate(running) == "solapa-corre"
    page.emulate_media(reduced_motion="reduce")
    assert long.evaluate(running) == "none"
    page.emulate_media(reduced_motion="no-preference")
    page.keyboard.press("Delete")
    expect(tabs(page)).to_have_text(["Llistat de socis", titles[one]])

    # «+» obre l'inici en una pestanya nova.
    page.get_by_role("link", name="Pestanya nova").click()
    expect(tabs(page)).to_have_text(["Llistat de socis", titles[one], "Pàgina nova"])

    # «Surt» ho buida.
    page.get_by_role("button", name="Surt").click()
    expect(page.locator("[data-entrada-admin]")).to_have_count(1)
    assert page.evaluate(STORED) is None


def test_going_back_to_a_tab_keeps_your_place_and_losing_permission_drops_it(
    page, live_server, secretary, member, other, page_checks
):
    _, lst, one, _ = paths(member, other)
    denied = []
    login_admin(page, live_server.url, secretary.login)

    def without_the_denied(route):
        response = route.fetch()
        answer = response.json()
        answer["tabs"] = [tab for tab in answer["tabs"] if tab["url"] not in denied]
        route.fulfill(response=response, body=json.dumps(answer))

    page.route(TITLES, without_the_denied)
    filtered = f"{lst}?estat=unpaid"
    page.goto(live_server.url + filtered)
    page.set_viewport_size({"width": 1280, "height": 500})
    page.goto(live_server.url + one)
    section = page.locator("details.seccio-plegable").last
    section.locator("summary").first.click()
    expect(section).to_have_attribute("open", "")
    page.evaluate("window.scrollTo(0, 300)")
    where = page.evaluate("window.scrollY")
    assert where > 100

    # Sense `click()`: a WebKit, el de Playwright mou abans la pàgina (el ratolí i el teclat, no).
    tabs(page).first.dispatch_event("click")
    expect(page).to_have_url(live_server.url + filtered)  # amb els mateixos filtres
    tabs(page).nth(1).click()
    expect(page).to_have_url(live_server.url + one)
    expect(section).to_have_attribute("open", "")
    page.wait_for_function(f"Math.abs(window.scrollY - {where}) < 5")

    denied.append(one)
    tabs(page).first.click()
    expect(tabs(page)).to_have_text(["Llistat de socis"])


def test_searched_text_never_stays_in_the_browser(
    page, live_server, secretary, member, other, page_checks
):
    _, lst, one, _ = paths(member, other)
    login_admin(page, live_server.url, secretary.login)
    page.goto(f"{live_server.url}{lst}?nom=Aina&estat=unpaid")
    page.goto(f"{live_server.url}{lst}?correu=aina%40example.org&estat=unpaid")
    page.goto(live_server.url + one)
    page.goto(f"{live_server.url}{lst}?estat=unpaid&nom=Aina")
    page.goto(live_server.url + one)

    kept = page.evaluate("JSON.stringify([{...sessionStorage}, {...localStorage}])")
    assert "Aina" not in kept and "aina" not in kept, kept  # ni el nom ni el correu
    tabs(page).first.click()
    expect(page).to_have_url(f"{live_server.url}{lst}?estat=unpaid")  # el filtre sí que torna

    # Ni a les fixades, ni a les tancades, ni al recorregut de cada pestanya.
    page.goto(f"{live_server.url}{lst}?nom=Aina&estat=unpaid")
    action(page, "Fixa aquesta pestanya").click()
    expect(bar(page).locator(".solapa.es-fixada")).to_have_count(1)
    action(page, "Tanca-les totes").click()
    expect(action(page, "Tanca-les totes")).to_be_disabled()
    kept = page.evaluate("JSON.stringify([{...sessionStorage}, {...localStorage}])")
    assert "Aina" not in kept and "aina" not in kept, kept


def test_unsaved_changes_mark_the_tab_and_leaving_asks_first(
    page, live_server, secretary, member, other, page_checks
):
    home, lst, one, _ = paths(member, other)
    login_admin(page, live_server.url, secretary.login)
    asked = []
    page.on("dialog", lambda dialog: (asked.append(dialog.type), dialog.dismiss()))
    # El que es busca no es desa: se'n marxa sense preguntar.
    page.goto(live_server.url + lst)
    page.locator("#llistat-form input[type=search]").fill("Prova")
    page.get_by_role("link", name="Pestanya nova").click()
    expect(page).to_have_url(live_server.url + home)
    assert asked == []

    page.goto(live_server.url + one)
    page.locator("summary", has_text="Revoca el carnet").click()
    page.get_by_label("Motiu de la revocació").fill("Motiu inventat")
    expect(page.locator(".solapa.es-activa")).to_have_class("solapa es-activa es-bruta")

    # En tancar-la, es pregunta; si es diu que no, la fitxa es queda.
    cross(page, ".solapes-llista", names(member, other)[one]).click()
    ask = page.get_by_role("dialog", name="Vols tancar la pestanya?")
    expect(ask.get_by_role("button", name="Continua editant")).to_be_focused()
    ask.get_by_role("button", name="Continua editant").click()
    expect(tabs(page).filter(has_text=names(member, other)[one])).to_have_count(1)

    # En marxar pel menú, avisa el navegador.
    page.get_by_role("link", name="Pestanya nova").click()
    page.wait_for_timeout(300)
    assert asked == ["beforeunload"]
    expect(page.get_by_label("Motiu de la revocació")).to_have_value("Motiu inventat")


def test_at_390_a_button_with_the_number_opens_the_list(
    page, live_server, secretary, member, other, review, page_checks
):
    home, lst, one, two = paths(member, other)
    titles = names(member, other)
    page.set_viewport_size({"width": 390, "height": 900})
    login_admin(page, live_server.url, secretary.login)
    for path in (lst, one, two):
        page.goto(live_server.url + path)
    button = page.get_by_role("button", name="3 pestanyes obertes")
    expect(button).to_be_visible()
    expect(tabs(page).first).to_be_hidden()
    button.press("Enter")
    menu = page.locator("#solapes-menu")
    expect(menu.get_by_role("link")).to_have_text(["Llistat de socis", titles[one], titles[two]])
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    review("llista-al-mobil")
    page.set_viewport_size({"width": 390, "height": 900})  # la captura el deixa a 1280
    page.set_viewport_size({"width": 390, "height": 900})
    for label in ("Fixa aquesta pestanya", "Torna a obrir l'última", "Tanca-les totes"):
        expect(menu.get_by_role("button", name=label)).to_be_visible()
    cross(page, "#solapes-menu", titles[one]).press("Enter")
    expect(page.get_by_role("button", name="2 pestanyes obertes")).to_be_visible()
    page.keyboard.press("Escape")
    expect(menu).to_be_hidden()


def bar(page):
    return page.get_by_role("navigation", name="Pestanyes obertes")


def action(page, name):
    return bar(page).locator(".solapes-accions").get_by_role("button", name=name)


def test_a_pinned_tab_stays_first_keeps_its_screen_and_follows_the_account(
    page, live_server, secretary, member, other, review, page_checks
):
    _, lst, one, _ = paths(member, other)
    unpaid = f"{lst}?estat=unpaid"
    login_admin(page, live_server.url, secretary.login)
    page.goto(live_server.url + unpaid)
    pin = action(page, "Fixa aquesta pestanya")
    pin.press("Enter")
    expect(pin).to_have_attribute("aria-pressed", "true")
    pinned = bar(page).locator(".solapa.es-fixada")
    expect(pinned).to_have_count(1)
    expect(tabs(page).first).to_have_attribute("aria-description", "Fixada")
    expect(pinned.locator(".solapa-tanca")).to_have_count(0)

    # Una altra pantalla des d'una fixada obre una pestanya a part: la fixada no se'n va.
    page.goto(live_server.url + one)
    page.goto(live_server.url + lst)
    tabs(page).first.click()
    expect(page).to_have_url(live_server.url + unpaid)
    page.goto(live_server.url + one)
    expect(tabs(page).first).to_have_attribute("href", unpaid)
    expect(tabs(page)).to_have_text(  # els noms ja han arribat
        ["Llistat de socis", names(member, other)[one], "Llistat de socis"]
    )
    review("fixada")
    page.set_viewport_size({"width": 1280, "height": 900})

    # En una altra finestra (res al navegador, com en un altre ordinador) hi torna a ser, amb el
    # títol del servidor.
    window = page.context.new_page()
    window.goto(live_server.url + one)
    expect(tabs(window)).to_have_text(["Llistat de socis", names(member, other)[one]])
    expect(bar(window).locator(".solapa.es-fixada")).to_have_count(1)
    window.close()

    tabs(page).first.click()
    expect(page).to_have_url(live_server.url + unpaid)
    expect(pinned).to_have_count(1)  # la barra ja és pintada
    before = tabs(page).count()
    action(page, "Fixa aquesta pestanya").click()
    expect(pinned).to_have_count(0)
    expect(tabs(page)).to_have_count(before)  # deixar-la anar no la tanca


def test_pinning_before_the_titles_arrive_keeps_the_pin(
    page, live_server, secretary, member, other, page_checks
):
    """La llista de fixades que ja venia de camí és d'abans de fixar-la: no la pot treure."""
    login_admin(page, live_server.url, secretary.login)
    waiting = []
    page.route("**/pestanyes/titols/", lambda route: waiting.append((route, route.fetch())))
    with page.expect_request("**/pestanyes/titols/"):
        page.goto(live_server.url + paths(member, other)[1])
    pin = action(page, "Fixa aquesta pestanya")
    with page.expect_response("**/pestanyes/fixa/"):
        pin.click()
    pinned = bar(page).locator(".solapa.es-fixada")
    expect(pinned).to_have_count(1)
    route, response = waiting[0]
    with page.expect_response("**/pestanyes/titols/"):
        route.fulfill(response=response)
    expect(tabs(page)).to_have_text(["Llistat de socis"])  # els noms, sí que s'agafen
    page.evaluate("() => new Promise(requestAnimationFrame)")
    expect(pinned).to_have_count(1)


def test_back_forward_reopen_and_close_all(
    page, live_server, secretary, member, other, page_checks
):
    _, lst, one, two = paths(member, other)
    titles = names(member, other)
    login_admin(page, live_server.url, secretary.login)
    page.goto(live_server.url + lst)
    action(page, "Fixa aquesta pestanya").click()
    expect(bar(page).locator(".solapa.es-fixada")).to_have_count(1)
    page.goto(live_server.url + one)
    page.goto(f"{live_server.url}{one}edita/")  # subpàgina: la mateixa pestanya

    # Enrere i endavant de la pestanya, i les fletxes del navegador, que continuen funcionant.
    back = bar(page).get_by_role("button", name="Enrere a la pestanya")
    ahead = bar(page).get_by_role("button", name="Endavant a la pestanya")
    expect(ahead).to_be_disabled()
    back.click()
    expect(page).to_have_url(live_server.url + one)
    expect(back).to_be_disabled()
    ahead.press("Enter")
    expect(page).to_have_url(f"{live_server.url}{one}edita/")
    page.go_back()
    expect(page).to_have_url(live_server.url + one)
    expect(tabs(page)).to_have_count(2)

    # Les fletxes del navegador, després de canviar de pestanya, tornen a la que era.
    page.goto(live_server.url + two)
    page.go_back()
    expect(tabs(page)).to_have_count(3)
    expect(tabs(page).nth(1)).to_have_attribute("aria-current", "page")

    # Quan no hi caben, la tira corre: la barra continua sent d'una sola fila.
    page.set_viewport_size({"width": 700, "height": 900})
    bottoms = bar(page).evaluate(
        "n => [...n.children].filter(c => c.offsetParent).map("
        "c => Math.round(c.getBoundingClientRect().bottom))"
    )
    assert max(bottoms) - min(bottoms) < 8, bottoms
    page.set_viewport_size({"width": 1280, "height": 900})

    # Tancada i tornada a obrir.
    cross(page, ".solapes-llista", titles[two]).click()
    expect(tabs(page)).to_have_count(2)
    action(page, "Torna a obrir l'última").click()
    expect(page).to_have_url(live_server.url + two)
    expect(tabs(page)).to_have_count(3)

    # Amb canvis sense desar, «Tanca-les totes» pregunta; les fixades es queden.
    page.locator("summary", has_text="Revoca el carnet").click()
    page.get_by_label("Motiu de la revocació").fill("Motiu inventat")
    action(page, "Tanca-les totes").click()
    ask = page.get_by_role("dialog", name="Vols tancar-les totes?")
    ask.get_by_role("button", name="Continua editant").click()
    expect(tabs(page)).to_have_count(3)
    action(page, "Tanca-les totes").click()
    ask.get_by_role("button", name="Tanca-les sense desar").click()
    expect(page).to_have_url(live_server.url + lst)
    expect(tabs(page)).to_have_count(1)
    expect(action(page, "Tanca-les totes")).to_be_disabled()
    assert "Rita" not in page.evaluate(STORED)
