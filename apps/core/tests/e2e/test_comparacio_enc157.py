"""ENC-157 (§6.40): la comparació de recursos. Les fletxes mouen la fila activa i la marca la
segueix; amb el moviment reduït no hi ha cap transició ni animació."""

import re

import pytest
from playwright.sync_api import expect

from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e

ANIMATIONS_JS = "e => e.getAnimations({subtree: true}).length"
DURATION_JS = "e => getComputedStyle(e, '::details-content').transitionDuration"


def test_comparison_gestures_work_by_keyboard(page, live_server, builder, member, settings, review):
    settings.SHOW_UNDER_CONSTRUCTION = True
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/en-construccio/recursos-comparacio/")
    rows = page.get_by_role("group", name="Resultats d'exemple").get_by_role("radio")
    mark = page.locator(".gest-llisca-marc")
    rows.first.focus()
    page.keyboard.press("ArrowDown")
    expect(rows.nth(1)).to_be_checked()
    # Respecte de la primera fila: posar-hi el focus desplaça la pàgina.
    page.wait_for_function(
        """() => { const box = s => document.querySelector('.gest-llisca ' + s);
                   const y = s => box(s).getBoundingClientRect().y;
                   return y('.gest-llisca-marc') - y('label') > 40; }"""
    )
    review("comparacio")

    # Recoveco: en carregar no es mou res; en obrir la secció, el contingut baixa.
    section = page.locator("details.seccio-plegable")
    assert section.evaluate(ANIMATIONS_JS) == 0
    # A poc a poc: amb la màquina carregada, una animació curta s'acabava abans de mirar-la.
    speed = page.context.new_cdp_session(page)
    speed.send("Animation.enable")
    speed.send("Animation.setPlaybackRate", {"playbackRate": 0.1})
    section.locator("summary").press("Enter")
    assert section.evaluate(ANIMATIONS_JS) > 0
    speed.send("Animation.setPlaybackRate", {"playbackRate": 1})

    # Hojaldre: en obrir la segona finestra, la primera s'enfonsa.
    page.get_by_text("Obre una finestra").press("Enter")
    page.get_by_text("Obre'n una altra a sobre").press("Enter")
    sunk = page.locator("dialog.dialeg-enfonsat")
    expect(sunk).to_have_count(1)
    review("hojaldre")
    page.keyboard.press("Escape")
    expect(sunk).to_have_count(0)

    page.keyboard.press("Escape")  # la primera finestra continuava oberta
    expect(page.locator("dialog[open]")).to_have_count(0)
    # El focus torna una mica més tard a qui l'havia obert: s'espera abans de moure'l.
    expect(page.locator("summary", has_text="Obre una finestra")).to_be_focused()
    # Vistazo (ENC-160): amb ratolí, una llista (un per fila) i la foto surt en apuntar-hi.
    project = page.locator(".bloc-projecte").first
    first, second = (page.locator(".bloc-projecte").nth(i).bounding_box() for i in (0, 1))
    assert second["y"] >= first["y"] + first["height"]
    photo = project.locator("img")
    expect(photo).to_have_css("opacity", "0")
    project.hover()
    expect(photo).to_have_css("opacity", "1")
    review("vistazo")
    # El tauler d'afegir blocs de l'editor (Montaje), sense desar res.
    page.get_by_role("button", name="Obre el tauler d'afegir blocs").press("Enter")
    expect(page.locator("dialog.tauler")).to_be_visible()
    review("tauler-comparacio")
    page.locator("dialog.tauler button[value=text]").press("Enter")
    expect(page.locator("dialog[open]")).to_have_count(0)
    page.keyboard.press("Tab")  # amb el teclat, els projectes tornen a ser un carril
    expect(page.locator("html")).not_to_have_class(re.compile("es-vistazo"))
    expect(photo).to_have_css("opacity", "1")
    # Reflujo (ENC-177): en estrènyer, les peces es recol·loquen.
    pieces = page.locator(".reflujo-mostra")
    wide = pieces.bounding_box()["width"]
    page.get_by_role("radio", name="Ample").focus()
    page.keyboard.press("ArrowRight")
    expect(page.get_by_role("radio", name="Estret")).to_be_checked()
    page.wait_for_function(
        "w => document.querySelector('.reflujo-mostra').getBoundingClientRect().width < w",
        arg=wide / 2,
    )
    # Archivo (ENC-154): amb el focus al botó, la fletxa cau i la carpeta baixa el davant.
    folder = page.get_by_role("button", name="Carpeta")
    folder.focus()
    flap = folder.locator(".icona-viva-davant")
    expect(flap).not_to_have_css("transform", "none")
    download = page.get_by_role("button", name="Descàrrega")
    speed.send("Animation.setPlaybackRate", {"playbackRate": 0.1})
    download.focus()
    assert download.evaluate(ANIMATIONS_JS) > 0

    page.emulate_media(reduced_motion="reduce")
    assert flap.evaluate("e => getComputedStyle(e).transitionDuration") == "0s"
    arrow = download.locator(".icona-viva-fletxa")
    assert arrow.evaluate("e => getComputedStyle(e).animationName") == "none"
    assert mark.evaluate("e => getComputedStyle(e).transitionDuration") == "0s"
    assert set(section.evaluate(DURATION_JS).split(", ")) == {"0s"}
    step = page.locator(".tramite-pas.es-nou")
    assert step.evaluate("e => getComputedStyle(e, '::before').animationName") == "none"

    # Montaje (ENC-162): per la nansa, una peça s'arrossega sota una altra. Va al final: amb el
    # ratolí, el focus posat des del codi ja no es marca.
    pieces = page.locator("[data-arrossega-mostra] > li")
    pieces.first.hover()
    pieces.first.locator(".editor-agafa").hover()
    page.mouse.down()
    box = pieces.first.bounding_box()
    page.mouse.move(box["x"] + 60, box["y"] + 40, steps=4)
    page.wait_for_timeout(200)  # Sortable comença l'arrossegament al torn següent
    last = pieces.last.bounding_box()
    page.mouse.move(last["x"] + 60, last["y"] + last["height"] - 4, steps=20)
    page.wait_for_timeout(200)
    page.mouse.up()
    expect(pieces.last).to_contain_text("Portada")
