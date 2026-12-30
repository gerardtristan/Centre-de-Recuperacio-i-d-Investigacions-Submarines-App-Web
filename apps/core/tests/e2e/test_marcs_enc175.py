"""ENC-175: al navegador, entrar, el doble factor, els permisos i la seguretat del compte no es
poden obrir mai dins d'un marc, ni des de l'administració mateixa; i una web de fora no hi pot posar
cap pantalla nostra. Dades inventades."""

import pyotp
import pytest
from django.urls import reverse

from .conftest import PASSWORD, TOTP_KEY, login_admin

pytestmark = pytest.mark.e2e

# Obre l'adreça en un marc i diu si s'hi veu: el navegador hi deixa una pàgina d'error, de fora.
FRAMED = """(url) => new Promise((done) => {
  const frame = document.createElement("iframe");
  frame.onload = () => {
    let seen = null;
    try { seen = frame.contentDocument && frame.contentDocument.querySelector("h1, form") !== null;
    } catch (error) { seen = null; }
    frame.remove();
    done(seen === true);
  };
  frame.src = url;
  document.body.append(frame);
})"""


def test_security_screens_never_open_inside_a_frame(page, live_server, texts):
    base = live_server.url
    url = lambda name, *args: base + reverse(name, args=args)  # noqa: E731
    # Sense sessió: entrar (administració i socis), la contrasenya oblidada i el codi.
    page.goto(url("administration:login"))
    for name in ("administration:login", "accounts:login", "accounts:password_reset_request"):
        assert page.evaluate(FRAMED, url(name)) is False, name
    page.get_by_label("Nom d'usuari").fill(texts.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.get_by_label("Codi").wait_for()
    assert page.evaluate(FRAMED, url("administration:login_totp")) is False
    page.get_by_label("Codi").fill(pyotp.TOTP(TOTP_KEY).now())
    page.get_by_role("button", name="Verificar").click()
    page.wait_for_url(url("administration:home"))
    page.wait_for_load_state()

    # Amb sessió: una pantalla de cada dia sí que s'hi obre; els comptes i els permisos, no.
    assert page.evaluate(FRAMED, url("administration:members_list")) is True
    for closed in (
        url("administration:accounts"),
        url("administration:account_create"),
        url("administration:account_roles", texts.pk),
        url("administration:reset_credentials", texts.pk),
        url("administration:permission_matrix"),
        url("administration:totp_enrol"),
        url("administration:change_temporary_credential"),
        url("accounts:security"),
        url("accounts:passkeys"),
    ):
        assert page.evaluate(FRAMED, closed) is False, closed


def test_a_foreign_site_cannot_frame_anything(page, live_server, texts):
    login_admin(page, live_server.url, texts.login)
    outside = "<!doctype html><title>Fora</title><body></body>"
    page.route(
        "http://fora.example/",
        lambda route: route.fulfill(content_type="text/html", body=outside),
    )
    blocked = []
    page.on("console", lambda message: blocked.append(message.text))
    page.goto("http://fora.example/")
    for name in ("administration:members_list", "administration:login", "core:home"):
        page.evaluate(FRAMED, live_server.url + reverse(name))
    refused = [text for text in blocked if "X-Frame-Options" in text]
    assert len(refused) == 3, blocked
