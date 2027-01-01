"""Comptes i textos legals del conjunt «any» (docs/guies/dades-demo-any.md, apartat 2): els dotze
comptes d'administració, amb el rol i el doble factor de proves, i els comptes personals. La
contrasenya és la de la càrrega, calculada una sola vegada (`Year.password_hash`)."""

import re
import secrets

from django.utils import timezone

from apps.activities import guests
from apps.core import consents, demo_year
from apps.core.crypto import encrypt
from apps.core.models import Consent, Role
from apps.core.roles import (
    assign_role,
    create_admin_account,
    deactivate_admin_account,
    grant_initial_administrator,
    reset_password,
)

from . import email_links, emergency, tokens
from .models import Account, TotpDevice

ORIGIN = "seed_demo_data"
FOUNDER = "admin-demo"
ROLES = {label: code for code, label in Role.Code.choices}
SEPA_TEXT = (
    "Autoritzo el C.R.I.S. a enviar al meu banc l'ordre de cobrament de la quota de soci i "
    "autoritzo el banc a carregar-la al meu compte. Puc demanar la devolució del càrrec al meu "
    "banc en les vuit setmanes següents i puc revocar el mandat quan vulgui. Text de prova: no "
    "serveix per a producció."
)

CAMPAIGN_TEXT = (
    "Renovem els mandats de domiciliació de la quota. Tria com la vols pagar: signant el mandat, "
    "amb una targeta guardada o cada vegada. Si no tries res, rebràs l'avís per pagar-la quan "
    "toqui. Text de prova: no serveix per a producció."
)


def plan(year):
    for row in demo_year.table("2.1"):
        founder = row["Usuari"] == FOUNDER
        # El primer administrador obre la plataforma; la resta, després de la importació dels socis.
        year.at(demo_year.START, "08:05" if founder else "08:30", open_admin, year, row)
    year.at(demo_year.START, "08:10", publish_texts, year)
    for row in demo_year.table("4.2"):
        year.at(row["Dia"], "08:30", ADMIN_CHANGES[row["Què passa"]], year, row)


def _with_password(year, account):
    account.password = year.password_hash
    account.save(update_fields=["password"])
    return account


def add_totp(year, account):
    """El segon factor de proves, com si ja l'hagués donat d'alta."""
    TotpDevice.objects.create(
        account=account, secret_encrypted=encrypt(year.totp_secret), confirmed_at=timezone.now()
    )


def open_admin(year, row):
    login, role = row["Usuari"], ROLES[row["Rol"]]
    person = year.get("person", re.search(r"\((\d+)\)", row["Persona (núm. de soci)"])[1])
    account = _with_password(
        year,
        Account.objects.create_admin(person, login, notification_email=person.contact_email),
    )
    add_totp(year, account)
    year.put("admin", login, account)
    if role == Role.Code.ADMINISTRATOR:
        grant_initial_administrator(account, origin=ORIGIN)
    else:
        assign_role(account, role, by=year.get("admin", FOUNDER), note="Obertura dels comptes.")


# --- Altres comptes d'administració (4.2) --------------------------------------------------------


def create_admin(year, row):
    """Com ho fa l'administrador: amb una credencial temporal, i pendent del primer accés."""
    person = year.get("person", row["Persona"].split(" ", 1)[0])
    account, _credential = create_admin_account(
        person, row["Usuari"], role_codes=[ROLES[row["Rol"]]], by=year.get("admin", FOUNDER),
        note=row["Motiu"], notification_email=person.contact_email,
    )  # fmt: skip
    return year.put("admin", row["Usuari"], account)


def create_active_admin(year, row):
    """Ja ha entrat: contrasenya pròpia i segon factor."""
    account = create_admin(year, row)
    account.password, account.password_temporary_until = year.password_hash, None
    account.status = Account.Status.ACTIVE
    account.save(update_fields=["password", "password_temporary_until", "status"])
    add_totp(year, account)


def deactivate_admin(year, row):
    account = year.get("admin", row["Usuari"])
    deactivate_admin_account(account, by=year.get("admin", FOUNDER), note=row["Motiu"])


def reset_admin(year, row):
    reset_password(
        year.get("admin", row["Usuari"]), by=year.get("admin", FOUNDER), note=row["Motiu"]
    )


def create_emergency(year, row):
    """Amb el segon factor: sense, l'app avisa que en falten."""
    add_totp(year, emergency.create(row["Usuari"], secrets.token_urlsafe(24), origin=ORIGIN))


ADMIN_CHANGES = {
    "Creat i actiu": create_active_admin,
    "Creat i pendent del primer accés": create_admin,
    "Desactivat": deactivate_admin,
    "Contrasenya restablerta": reset_admin,
    "Compte d'emergència": create_emergency,
}


def publish_texts(year):
    """Els de la junta, els del mandat SEPA i el «Soc major d'edat» de les activitats."""
    texts = consents.board_texts() | {
        "sepa_mandate": SEPA_TEXT, "mandate_campaign_invitation": CAMPAIGN_TEXT,
        guests.ADULT: guests.ADULT_PROPOSAL,
    }  # fmt: skip
    for kind, content in texts.items():
        consents.publish_text(kind, content, by=year.get("admin", FOUNDER))


def open_personal(year, code, accepts=()):
    """Compte personal actiu, amb el correu verificat i els textos que hi accepta."""
    person = year.get("person", code)
    account = _with_password(year, Account.objects.create_personal(person, person.contact_email))
    account = email_links.confirm_email(tokens.make_token(account, tokens.VERIFY_EMAIL))
    year.put("account", code, account)
    for kind in accepts:
        consents.grant(person, kind, channel=Consent.Channel.WEB, by=account)
    return account
