"""Color dels avisos (T-DX-231; auditoria T-DX-220, P0-8, CF1c; P-981 A): un avís té el fons
neutre (`--c-superficie-2`) i la barra ambre (`--c-avis`). El daurat queda per al botó principal
i per a l'entrada activa. Es mira a «La sessió ha caducat», en clar i en fosc, a 1280 i 390 px.
Només dades inventades."""

import pytest
from django.conf import settings
from django.contrib.sessions.models import Session
from playwright.sync_api import expect

from .conftest import login_admin

pytestmark = pytest.mark.e2e

# El color que el navegador resol per a un token, amb una mostra temporal.
RESOLVE = """token => {
  const mostra = document.createElement('div');
  mostra.style.backgroundColor = `var(${token})`;
  document.body.append(mostra);
  const color = getComputedStyle(mostra).backgroundColor;
  mostra.remove();
  return color;
}"""


def test_a_warning_is_neutral_with_an_amber_bar(page, live_server, page_checks, secretary, review):
    login_admin(page, live_server.url, secretary.login)
    Session.objects.all().delete()
    page.context.clear_cookies(name=settings.SESSION_COOKIE_NAME)
    path = f"/{settings.ADMIN_URL_PATH}/socis/"
    page_checks.expect(401, path)
    page.goto(f"{live_server.url}{path}")
    alert = page.get_by_role("alert")
    expect(alert).to_contain_text("Per seguretat, torna a entrar.")
    review("avis-neutre")

    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 900})
        for theme in ("light", "dark"):
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            style = alert.evaluate(
                "e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).borderLeftColor]"
            )
            neutral, amber, gold = (
                page.evaluate(RESOLVE, token)
                for token in ("--c-superficie-2", "--c-avis", "--c-accent")
            )
            assert style == [neutral, amber], (width, theme, style)
            assert style[0] != gold, (width, theme)
