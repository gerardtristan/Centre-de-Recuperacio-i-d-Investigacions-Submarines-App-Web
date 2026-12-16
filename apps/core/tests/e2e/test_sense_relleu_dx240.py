"""Sense relleu (T-DX-240; auditoria T-DX-220, CF1b; decisió 118): els botons, els camps i el
selector de tema són plans, sense cap ombra, als dos temes i a 1280 i 390 px. El botó canvia de
fons en passar-hi el ratolí. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import SETTLED_JS
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e

SHADOWS = """(selectors) => selectors.flatMap(sel => [...document.querySelectorAll(sel)]
  .filter(e => e.getClientRects().length)
  .map(e => [sel, getComputedStyle(e).boxShadow]))"""
PIECES = [
    ".boto",
    ".boto-principal",
    ".camp input:not([type=radio], [type=checkbox])",
    ".selector-tema",
    ".selector-tema input:checked + .opcio",
]


def flat(page):
    found = page.evaluate(SHADOWS, PIECES)
    assert {sel for sel, _ in found} >= {".boto", ".boto-principal"}, found
    return [f for f in found if f[1] != "none"]


@pytest.mark.parametrize(
    ("route", "shot"),
    [("members:profile", "perfil"), ("accounts:security", "seguretat")],
    ids=["perfil", "seguretat"],
)
def test_buttons_fields_and_selectors_are_flat(
    page, live_server, builder, member, review, route, shot
):
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}{reverse(route)}")
    review(shot)
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 900})
        for theme in ("light", "dark"):
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            page.wait_for_function(SETTLED_JS)
            assert not flat(page), (width, theme, flat(page))


def test_a_button_changes_its_background_on_hover(page, live_server, builder, member):
    login_personal(page, live_server.url, builder.personal(member.person))
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"{live_server.url}{reverse('members:profile')}")
    button = page.locator("main .boto:not(.boto-principal)").first
    expect(button).to_be_visible()
    before = button.evaluate("b => getComputedStyle(b).backgroundColor")
    button.hover()
    page.wait_for_function(SETTLED_JS)
    assert button.evaluate("b => getComputedStyle(b).backgroundColor") != before
