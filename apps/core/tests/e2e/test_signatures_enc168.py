"""ENC-168 (§6.53): la signatura s'escriu, es veu i es copia al navegador, amb el teclat. El que
s'escriu no surt mai de la pàgina. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.views.signatures import ADDRESS

from .conftest import login_admin

pytestmark = pytest.mark.e2e

CLIPBOARD = """async () => {
  const [item] = await navigator.clipboard.read({ unsanitized: ['text/html'] });
  const part = async (type) => (await item.getType(type)).text();
  return [await part('text/html'), await part('text/plain')];
}"""


def test_the_club_address_from_the_settings_is_already_there(
    page, live_server, secretary, review, page_checks
):
    """ENC-182 (P-1398 B): la secretaria la posa a «Ajustos» i surt a la signatura, com a text."""
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    login_admin(page, live_server.url, secretary.login)
    signatures = live_server.url + reverse("administration:signatures")
    page.goto(signatures)
    expect(page.get_by_label("Adreça del club (opcional)")).to_have_value("")
    page.goto(live_server.url + reverse("administration:setting_detail", args=["members", ADDRESS]))
    address = "Carrer Inventat, 0 <b>baixos</b>, 00000 Vila Inventada"
    page.get_by_label("Valor nou").fill(address)
    review("ajust-adreca-postal")
    page.get_by_role("button", name="Desa").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()

    page.goto(signatures)
    expect(page.get_by_label("Adreça del club (opcional)")).to_have_value(address)
    expect(page.locator("[data-af-linies] p").last).to_have_text(address)
    review("signatures-amb-adreca")
    page.get_by_role("button", name="Copiar amb format").press("Enter")
    expect(page.get_by_role("status").filter(has_text="Copiada amb format")).to_be_visible()
    html, text = page.evaluate(CLIPBOARD)
    assert "&lt;b&gt;baixos" in html and address in text


def test_write_preview_and_copy_without_sending_anything(
    page, live_server, secretary, review, page_checks
):
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    login_admin(page, live_server.url, secretary.login)
    sent = []
    page.on("request", lambda request: sent.append(f"{request.url} {request.post_data or ''}"))
    page.goto(live_server.url + reverse("administration:signatures"))
    lines = page.locator("[data-af-linies] p")
    expect(lines.first).to_have_text("C.R.I.S.")  # buida: la signatura general del club

    page.get_by_label("Nom (opcional)").fill("Persona Inventada")
    page.get_by_label("Càrrec (opcional)").fill("Tresoreria <prova>")
    page.get_by_label("Telèfon (opcional)").fill("600 000 000")
    expect(lines).to_have_text(
        [
            "Persona Inventada",
            "Tresoreria <prova>",
            "C.R.I.S.",
            "cris@cris1954.cat · 600 000 000 · cris1954.cat",
        ]
    )
    # Plantilla i color, amb les fletxes.
    page.get_by_role("radio", name="Clàssica").focus()
    page.keyboard.press("ArrowRight")
    card = page.locator("[data-af-signatura]")
    expect(card).to_have_attribute("data-plantilla", "linia")
    page.get_by_role("radio", name="Marí").focus()
    page.keyboard.press("ArrowRight")
    expect(card).to_have_attribute("data-color", "accent")

    page.get_by_role("button", name="Copiar amb format").press("Enter")
    expect(page.get_by_role("status").filter(has_text="Copiada amb format")).to_be_visible()
    expect(card).to_have_class("antefirma-signatura antefirma-entra antefirma-signada")
    html, text = page.evaluate(CLIPBOARD)
    # Chrome torna a escriure l'HTML.
    assert "Tresoreria &lt;prova&gt;" in html and "<prova>" not in html
    assert "/static/img/marca/cris-correu-192.png" in html and "border-left:3px solid #" in html
    assert 'href="mailto:cris@cris1954.cat"' in html
    assert text.splitlines()[:2] == ["Persona Inventada", "Tresoreria <prova>"]
    review("signatures")

    # Criteri 1: ni el nom ni el telèfon surten de la pàgina ni es queden al navegador.
    assert not [request for request in sent if "Inventada" in request or "600" in request]
    stored = page.evaluate("JSON.stringify([{...localStorage}, {...sessionStorage}])")
    assert "Inventada" not in stored

    page.get_by_label("Correu", exact=True).fill("cris@")
    page.get_by_role("button", name="Copiar el text pla").press("Enter")
    expect(page.get_by_role("status").filter(has_text="Revisa el correu")).to_be_visible()
