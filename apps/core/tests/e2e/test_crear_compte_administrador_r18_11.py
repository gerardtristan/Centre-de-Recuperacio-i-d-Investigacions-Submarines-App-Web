"""Crear un compte d'administrador i fer-hi el primer accés, al navegador (R18-11; P-1107;
RN-M01-108; decisió 126): l'administrador tria una persona amb el selector, escriu el nom d'usuari
i els rols, revisa el resum, el confirma amb la nota i un codi TOTP nou i veu la contrasenya
temporal una sola vegada; la persona entra amb aquesta contrasenya, dona d'alta el doble factor i
en tria una de pròpia. Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades.
"""

from datetime import datetime

import pyotp
import pytest
from django.conf import settings
from playwright.sync_api import expect

from apps.accounts import totp
from apps.accounts.models import Account, TotpDevice
from apps.core import roles
from apps.core.models import Person
from conftest import NEW_PASSWORD

from .conftest import TOTP_KEY, login_admin, make_admin

pytestmark = pytest.mark.e2e

USERNAME = "marta.secretaria"
NOTE = "Nova secretaria; alta acordada a la junta"


def test_administrator_creates_an_administrator_account(page, live_server, texts, review):
    Person.objects.create(first_name="Marta", last_name="Roca Inventada", origin="in_person")
    login_admin(page, live_server.url, texts.login)
    page.get_by_role("main").get_by_role("link", name="Comptes d'administrador").click()
    page.get_by_role("main").get_by_role("link", name="Crea un compte d'administrador").click()
    expect(page.get_by_role("heading", name="Crea un compte d'administrador")).to_be_visible()
    # El menú marca l'entrada pròpia.
    expect(
        page.locator("#barra-lateral").get_by_role("link", name="Crea un compte d'administrador")
    ).to_have_attribute("aria-current", "page")
    review("dades")

    page.wait_for_load_state()  # sense selector-persones.js, escriure no busca (ENC-060)
    page.get_by_label("Nom o número de soci").fill("Mart")
    page.get_by_role("button", name="Marta Roca Inventada").click()
    page.get_by_label("Nom d'usuari").fill(USERNAME)
    page.get_by_label("Secretaria").check()
    page.get_by_role("button", name="Revisa el resum").click()
    expect(page.get_by_role("heading", name="Què es crearà")).to_be_visible()
    expect(page.get_by_text("El compte neix «pendent»")).to_be_visible()
    review("resum")

    page.get_by_label("Nota").fill(NOTE)
    # Un codi incorrecte no crea res: l'error és al camp i el resum continua a la pantalla.
    page.get_by_label("El teu codi TOTP").fill("000000")
    page.get_by_label("He revisat el resum i el compte afectat").check()
    page.get_by_role("button", name="Crea el compte").click()
    expect(page.get_by_text("Codi incorrecte")).to_be_visible()
    expect(page.get_by_role("heading", name="Què es crearà")).to_be_visible()
    review("codi-incorrecte")
    assert not Account.objects.filter(login=USERNAME).exists()
    # Un codi d'un interval posterior al de l'entrada: el mateix no es pot fer servir dues vegades.
    page.get_by_label("El teu codi TOTP").fill(
        pyotp.TOTP(TOTP_KEY).at(datetime.now(), counter_offset=1)
    )
    page.get_by_label("He revisat el resum i el compte afectat").check()
    page.get_by_role("button", name="Crea el compte").click()
    expect(page.get_by_role("heading", name=f"Compte {USERNAME} creat")).to_be_visible()
    expect(page.get_by_text("Aquesta contrasenya només es mostra ara.")).to_be_visible()
    credential = page.locator(".credencial code").inner_text()
    assert len(credential) == 19
    expect(page.get_by_role("button", name="Copia la contrasenya")).to_be_visible()
    review("creat")

    # «Enrere» pot restaurar la pàgina de la memòria del navegador (`pageshow` amb `persisted`):
    # llavors la credencial i el botó de copiar se'n van; una càrrega normal no els toca.
    show = "window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: %s}))"
    page.evaluate(show % "false")
    expect(page.locator(".credencial code")).to_have_text(credential)
    page.evaluate(show % "true")
    expect(page.locator(".credencial")).to_have_count(0)
    expect(page.get_by_role("button", name="Copia la contrasenya")).to_have_count(0)
    assert credential not in page.content()

    # Tornar a la pantalla no la torna a mostrar.
    page.goto(f"{live_server.url}/{settings.ADMIN_URL_PATH}/comptes/")
    expect(page.get_by_role("rowheader", name=USERNAME)).to_be_visible()
    expect(page.get_by_text("Pendent del primer accés")).to_be_visible()
    assert credential not in page.content()
    review("llista")
    account = Account.objects.get(login=USERNAME)
    assert account.status == Account.Status.PENDING and account.check_password(credential)


def test_the_new_account_makes_its_first_access(page, live_server, texts, review):
    person = Person.objects.create(first_name="Marta", last_name="Roca", origin="in_person")
    account, credential = roles.create_admin_account(
        person, USERNAME, role_codes=["secretary"], by=texts, note=NOTE
    )
    page.goto(f"{live_server.url}/{settings.ADMIN_URL_PATH}/entrar/")
    page.get_by_label("Nom d'usuari").fill(USERNAME)
    page.get_by_label("Contrasenya").fill(credential)
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_role("heading", name="Activa el doble factor")).to_be_visible()
    review("doble-factor")
    secret = totp.secret_of(TotpDevice.objects.get(account=account))
    page.get_by_role("textbox", name="Codi").fill(pyotp.TOTP(secret).now())
    page.get_by_role("button", name="Activar").click()
    expect(page.get_by_role("heading", name="Codis de recuperació")).to_be_visible()
    page.get_by_role("link", name="Ja els he guardat").click()
    expect(page.get_by_role("heading", name="Contrasenya nova")).to_be_visible()
    review("contrasenya-nova")
    page.get_by_label("Contrasenya nova").fill(NEW_PASSWORD)
    page.get_by_label("Torna-la a escriure").fill(NEW_PASSWORD)
    page.get_by_role("button", name="Desar i entrar").click()
    expect(page.get_by_role("heading", name="Administració del C.R.I.S.")).to_be_visible()
    review("inici")
    account.refresh_from_db()
    assert account.status == Account.Status.ACTIVE and account.password_temporary_until is None


def test_without_m3_the_screen_is_not_found(page, live_server, texts, page_checks, review):
    # Només l'administrador té M3: el President, com la resta de rols, rep «no trobat».
    make_admin("president.prova", "president")
    login_admin(page, live_server.url, "president.prova")
    expect(
        page.locator("#barra-lateral").get_by_text("Crea un compte d'administrador")
    ).to_have_count(0)
    path = f"/{settings.ADMIN_URL_PATH}/comptes/nou/"
    page_checks.expect(404, path)
    page.goto(f"{live_server.url}{path}")
    expect(page.get_by_role("heading", name="No s'ha trobat la pàgina")).to_be_visible()
    review("sense-permis")
