"""ENC-175: al navegador, entrar, el doble factor, els permisos i la seguretat del compte no es
poden obrir mai dins d'un marc, ni des de l'administració mateixa; i una web de fora no hi pot posar
cap pantalla nostra. Dades inventades."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pyotp
import pytest
from django.urls import reverse

from apps.accounts.models import TotpDevice

from .conftest import PASSWORD, TOTP_KEY, login_admin, login_visitor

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


@pytest.fixture(autouse=True)
def blocked_is_expected(page_checks):
    # El que es prova és que el navegador ho bloqueja; i, en treure un marc, s'avorta el que demana.
    page_checks.ignore("ERR_BLOCKED_BY_RESPONSE", "X-Frame-Options", "/pestanyes/titols/")


def closed(page, base, *screens):
    """Cap d'aquestes pantalles es veu dins d'un marc de la mateixa web."""
    for name, *args in screens:
        assert page.evaluate(FRAMED, base + reverse(name, args=args)) is False, name


def enter_password(page, account):
    page.get_by_label("Nom d'usuari").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()


def test_login_second_factor_and_permissions_never_open_inside_a_frame(page, live_server, texts):
    base = live_server.url
    page.goto(base + reverse("administration:login"))
    closed(
        page, base, ("administration:login",), ("accounts:login",),
        ("accounts:password_reset_request",),
    )  # fmt: skip
    enter_password(page, texts)
    page.get_by_label("Codi").wait_for()
    closed(page, base, ("administration:login_totp",))
    page.get_by_label("Codi").fill(pyotp.TOTP(TOTP_KEY).now())
    page.get_by_role("button", name="Verificar").click()
    page.wait_for_url(base + reverse("administration:home"))
    page.wait_for_load_state()

    # Una pantalla de cada dia sí que s'hi obre; els comptes, els rols i els permisos, no.
    assert page.evaluate(FRAMED, base + reverse("administration:members_list")) is True
    closed(
        page, base, ("administration:accounts",), ("administration:account_create",),
        ("administration:account_roles", texts.pk), ("administration:reset_credentials", texts.pk),
        ("administration:account_deactivate", texts.pk), ("administration:permission_matrix",),
    )  # fmt: skip


def test_the_first_second_factor_never_opens_inside_a_frame(page, live_server, texts):
    TotpDevice.objects.filter(account=texts).delete()
    page.goto(live_server.url + reverse("administration:login"))
    enter_password(page, texts)
    page.wait_for_url(live_server.url + reverse("administration:totp_enrol"))
    closed(page, live_server.url, ("administration:totp_enrol",))


def test_the_security_of_a_personal_account_never_opens_inside_a_frame(page, live_server, texts):
    login_visitor(page, live_server.url)
    page.goto(live_server.url + reverse("accounts:security"))
    closed(page, live_server.url, ("accounts:security",))


class Outside(BaseHTTPRequestHandler):
    """Una web de fora: un altre servidor, amb una pàgina buida."""

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"<!doctype html><title>Fora</title><link rel=icon href=data:,><body>")

    def log_message(self, *args):
        pass


def test_a_foreign_site_cannot_frame_anything(page, live_server, texts):
    """Ni una pantalla que l'administració sí que pot posar de costat, i encara que hi hagi la
    sessió oberta (un altre port de `localhost` és un altre origen, però hi va la galeta)."""
    login_admin(page, live_server.url, texts.login)
    names = ("administration:members_list", "administration:login", "accounts:login")
    urls = {live_server.url + reverse(name) for name in names}
    failed = {}
    page.on("requestfailed", lambda request: failed.update({request.url: request.failure}))
    with ThreadingHTTPServer(("localhost", 0), Outside) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        page.goto(f"http://localhost:{server.server_port}/")
        for url in urls:
            page.evaluate(FRAMED, url)
        server.shutdown()
    # Amb la sessió oberta, entrar porta a l'inici, i és l'inici el que queda bloquejat.
    assert len(failed) == len(urls), failed
    assert set(failed.values()) == {"net::ERR_BLOCKED_BY_RESPONSE"}, failed
