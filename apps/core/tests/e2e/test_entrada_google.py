"""«Continua amb Google» (T-M01-54; decisió 108, D.2) al navegador, amb el proveïdor fals de les
proves (cap crida a Google: el navegador torna a la plataforma com si Google hagués dit que sí).
Compte nou des de «Crea el compte» i enllaç d'un compte que ja existeix des de l'entrada.
Pantalles a 1280, 390 i 320 px. Dades inventades."""

from urllib.parse import parse_qs, urlencode, urlparse

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.accounts import google
from apps.accounts.models import Account
from apps.accounts.tests.test_google_108 import CLIENT_ID, FakeGoogle
from apps.core.models import Person, Setting

from .conftest import PASSWORD

pytestmark = pytest.mark.e2e


@pytest.fixture
def fake(settings, monkeypatch, transactional_db, page, live_server):
    settings.GOOGLE_OIDC_CLIENT_ID, settings.GOOGLE_OIDC_CLIENT_SECRET = CLIENT_ID, PASSWORD
    Setting.objects.filter(key=google.SWITCH).update(initial_value=True)
    provider = FakeGoogle()
    monkeypatch.setattr(google, "client", lambda: provider.app)

    def consent(route):
        # Playwright no desvia la petició d'una redirecció: es desvia el POST de la plataforma i,
        # en lloc d'anar a Google, el navegador torna amb el codi i el `state` (Google diu que sí).
        response = route.fetch(max_redirects=0)
        query = parse_qs(urlparse(response.headers["location"]).query)
        provider.nonce = query["nonce"][0]
        back = {"code": "codi-de-proves", "state": query["state"][0]}
        url = f"{live_server.url}{reverse('accounts:google_return')}?{urlencode(back)}"
        route.fulfill(response=response, headers={**response.headers, "location": url})

    page.route(f"{live_server.url}{reverse('accounts:google_start')}", consent)
    return provider


def test_a_visitor_creates_the_account_with_google(page, live_server, texts, fake, review):
    page.goto(f"{live_server.url}{reverse('accounts:signup')}?next=/fer-se-soci/")
    expect(page.get_by_role("button", name="Continua amb Google")).to_be_visible()
    review("google-crea-el-compte")
    page.get_by_role("button", name="Continua amb Google").click()
    expect(page.get_by_text("que Google ja ha confirmat")).to_be_visible()
    expect(page.get_by_label("Nom", exact=True)).to_have_value("Nura")
    expect(page.get_by_label("No vull rebre informació d'activitats del C.R.I.S.")).to_be_visible()
    review("google-compte-nou")
    page.locator("label.casella", has_text="Accepto la").locator("input").check()
    page.get_by_role("button", name="Crea el compte").click()
    expect(page).to_have_url(f"{live_server.url}/fer-se-soci/")
    account = Account.objects.get(login="nura.blau@example.org")
    assert account.status == Account.Status.ACTIVE and account.google_identity.subject == "g-1"


def test_a_member_links_google_to_her_account_with_the_password(
    page, live_server, texts, fake, review
):
    person = Person.objects.create(first_name="Nura", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, "nura.blau@example.org", PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    page.goto(f"{live_server.url}{reverse('accounts:login')}")
    review("google-entrada")
    page.get_by_role("button", name="Continua amb Google").click()
    expect(page.get_by_role("heading", name="Enllaça Google al teu compte")).to_be_visible()
    review("google-enllaca")
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Enllaça i entra").click()
    expect(page.get_by_role("button", name="Surt").first).to_be_visible()
    account.refresh_from_db()
    assert account.google_identity.subject == "g-1"
