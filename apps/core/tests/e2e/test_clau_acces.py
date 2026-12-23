"""Claus d'accés (T-M01-55; decisió 108, D.3) al navegador, amb l'autenticador virtual de
Chromium (cap dispositiu ni dada biomètrica): afegir una clau des de «Seguretat del compte»,
sortir i tornar a entrar amb la clau. El compte té el doble factor: amb contrasenya es demana el
codi i amb la clau, no (P-792 B, T-M01-55c). Pantalles a 1280, 390 i 320 px. Dades inventades."""

import pyotp
import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.accounts import passkeys
from apps.accounts.models import Account, Passkey, TotpDevice
from apps.core.crypto import encrypt
from apps.core.models import Person, Setting
from apps.core.tests.e2e.conftest import TOTP_KEY
from conftest import PASSWORD

pytestmark = pytest.mark.e2e


def test_a_member_adds_a_passkey_and_enters_with_it(page, live_server, transactional_db, review):
    Setting.objects.filter(key=passkeys.SWITCH).update(initial_value=True)
    cdp = page.context.new_cdp_session(page)
    cdp.send("WebAuthn.enable")
    options = {"protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
               "hasUserVerification": True, "isUserVerified": True}  # fmt: skip
    cdp.send("WebAuthn.addVirtualAuthenticator", {"options": options})
    person = Person.objects.create(first_name="Visitant", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, "visitant.prova@example.org", PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    TotpDevice.objects.create(
        account=account, secret_encrypted=encrypt(TOTP_KEY), confirmed_at=timezone.now()
    )
    page.goto(f"{live_server.url}{reverse('accounts:login')}")
    page.get_by_label("Correu electrònic").fill("visitant.prova@example.org")
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.get_by_label("Codi").fill(pyotp.TOTP(TOTP_KEY).now())  # amb contrasenya, el codi
    page.get_by_role("button", name="Verificar").click()
    page.goto(f"{live_server.url}{reverse('accounts:security')}")
    page.get_by_role("link", name="Gestiona les claus d'accés").click()
    expect(page.get_by_text("Encara no tens cap clau d'accés.")).to_be_visible()
    expect(page.get_by_text("no et demanarem el codi del doble factor")).to_be_visible()
    review("claus-acces-buida")
    page.get_by_label("Nom de la clau").fill("Mòbil de prova")
    # Dues peticions seguides (el repte i desar la clau) amb l'autenticador al mig: s'espera la
    # resposta de l'última. Tot plegat no cabia sempre en els 5 s d'un `expect` (ENC-060).
    with page.expect_response(f"**{reverse('accounts:passkey_register')}") as saved:
        page.get_by_role("button", name="Afegeix la clau").click()
    assert saved.value.ok
    expect(page.get_by_text("Clau d'accés afegida.")).to_be_visible()
    review("claus-acces-una")
    assert Passkey.objects.get().name == "Mòbil de prova"
    page.locator("summary", has_text="Canvia el nom…").click()  # T-DX-196: plegat
    page.get_by_label("Nom nou").fill("Mòbil de la feina")
    review("claus-acces-canvia-nom")
    page.get_by_role("button", name="Desa el nom").click()
    expect(page.get_by_role("cell", name="Mòbil de la feina", exact=True)).to_be_visible()
    assert Passkey.objects.get().name == "Mòbil de la feina"
    page.get_by_role("button", name="Surt").first.click()
    page.goto(f"{live_server.url}{reverse('accounts:login')}")
    review("claus-acces-entrada")
    with page.expect_response(f"**{reverse('accounts:passkey_login')}") as entered:
        page.get_by_role("button", name="Entra amb una clau d'accés").click()
    assert entered.value.ok
    expect(page.get_by_role("button", name="Surt").first).to_be_visible()  # sense el codi
    assert Passkey.objects.get().sign_count >= 0 and Passkey.objects.get().last_used_at
