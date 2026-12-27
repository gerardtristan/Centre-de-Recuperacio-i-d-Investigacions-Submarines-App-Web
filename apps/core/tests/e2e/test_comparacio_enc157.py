"""ENC-157 (§6.40): la comparació de recursos. Les fletxes mouen la fila activa i la marca la
segueix; amb el moviment reduït no hi ha cap transició ni animació."""

import pytest
from playwright.sync_api import expect

from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e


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

    page.emulate_media(reduced_motion="reduce")
    assert mark.evaluate("e => getComputedStyle(e).transitionDuration") == "0s"
    step = page.locator(".tramite-pas.es-nou")
    assert step.evaluate("e => getComputedStyle(e, '::before').animationName") == "none"
