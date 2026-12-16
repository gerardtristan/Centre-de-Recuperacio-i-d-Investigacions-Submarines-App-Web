"""Paleta del tema clar (T-DX-232; auditoria T-DX-220, P1-1, CF1a i CF1b; P-980 A, decisió 118): les
targetes són més clares que el fons i planes, sense relleu. Es mira al perfil i a la seguretat del
compte del soci, a 1280 i 390 px. Al fosc, la targeta ja era més clara que el fons. Només dades
inventades."""

import pytest
from playwright.sync_api import expect

from conftest import PASSWORD

pytestmark = pytest.mark.e2e

# Luminància relativa (WCAG) del fons de la pàgina i de cada targeta visible, i les seves ombres.
CARDS = """() => {
  const lum = c => {
    const [r, g, b] = c.match(/[\\d.]+/g).slice(0, 3).map(v => {
      v = v / 255;
      return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const page = lum(getComputedStyle(document.body).backgroundColor);
  const cards = [...document.querySelectorAll('.targeta')].filter(e => e.offsetParent);
  const style = e => getComputedStyle(e);
  return [page, cards.map(e => [lum(style(e).backgroundColor), style(e).boxShadow])];
}"""


def test_cards_are_lighter_than_the_page_and_flat(page, live_server, builder, member, review):
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    for path, name in (("/socis/perfil/", "perfil"), ("/compte/seguretat/", "seguretat")):
        page.goto(f"{live_server.url}{path}")
        expect(page.locator(".targeta").first).to_be_visible()
        review(f"paleta-{name}")
        page.evaluate("() => document.documentElement.setAttribute('data-theme', 'light')")
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 900})
            background, cards = page.evaluate(CARDS)
            assert cards, (path, width)
            for luminance, shadow in cards:
                assert luminance > background and shadow == "none", (path, width, luminance, shadow)
