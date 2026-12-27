"""Botó de perill (T-DX-237; auditoria T-DX-220, P1-13): «Sol·licita la baixa» i «Sol·licita
l'esborrat» no són el botó daurat de l'acció principal sinó `boto-perill`, amb el fons i el text
d'error. A 1280 i 390 px, en clar i en fosc. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from .conftest import SETTLED_JS
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e

COLOUR = """(name) => {
  const mostra = document.createElement('span');
  mostra.style.backgroundColor = `var(${name})`;
  document.body.append(mostra);
  const valor = getComputedStyle(mostra).backgroundColor;
  mostra.remove();
  return valor;
}"""


@pytest.mark.parametrize(
    ("route", "label", "shot"),
    [
        ("members:leave", "Demana la baixa", "perill-baixa"),
        ("members:erase", "Sol·licita l'esborrat", "perill-esborrar"),
    ],
    ids=["baixa", "esborrar"],  # sense «:» ni «·»: són el nom de la carpeta de les captures
)
def test_the_irreversible_action_is_a_danger_button(
    page, live_server, builder, member, review, route, label, shot
):
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}{reverse(route)}")
    if route == "members:leave":  # ENC-169: el botó de perill és dins la reconfirmació
        page.locator("summary", has_text="Sol·licita la baixa").click()
    button = page.get_by_role("button", name=label)
    expect(button).to_be_visible()
    review(shot)
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 900})
        for theme in ("light", "dark"):
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            page.wait_for_function(SETTLED_JS)  # el botó té transició de color
            background = button.evaluate("b => getComputedStyle(b).backgroundColor")
            assert background == page.evaluate(COLOUR, "--c-error-fons"), (width, theme)
            assert background != page.evaluate(COLOUR, "--c-accent"), (width, theme)
            assert button.bounding_box()["height"] >= 44
