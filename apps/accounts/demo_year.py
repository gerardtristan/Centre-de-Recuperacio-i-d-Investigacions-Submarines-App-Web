"""Comptes i textos legals del conjunt «any» (docs/guies/dades-demo-any.md, apartat 2): els dotze
comptes d'administració, amb el rol i el doble factor de proves, i els comptes personals. La
contrasenya és la de la càrrega, calculada una sola vegada (`Year.password_hash`)."""

import re

from django.utils import timezone

from apps.activities import guests
from apps.core import consents, demo_year
from apps.core.crypto import encrypt
from apps.core.models import Consent, Role
from apps.core.roles import assign_role, grant_initial_administrator

from . import email_links, tokens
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


def plan(year):
    for row in demo_year.table("2.1"):
        founder = row["Usuari"] == FOUNDER
        # El primer administrador obre la plataforma; la resta, després de la importació dels socis.
        year.at(demo_year.START, "08:05" if founder else "08:30", open_admin, year, row)
    year.at(demo_year.START, "08:10", publish_texts, year)


def _with_password(year, account):
    account.password = year.password_hash
    account.save(update_fields=["password"])
    return account


def open_admin(year, row):
    login, role = row["Usuari"], ROLES[row["Rol"]]
    person = year.get("person", re.search(r"\((\d+)\)", row["Persona (núm. de soci)"])[1])
    account = _with_password(
        year,
        Account.objects.create_admin(person, login, notification_email=person.contact_email),
    )
    TotpDevice.objects.create(
        account=account, secret_encrypted=encrypt(year.totp_secret), confirmed_at=timezone.now()
    )
    year.put("admin", login, account)
    if role == Role.Code.ADMINISTRATOR:
        grant_initial_administrator(account, origin=ORIGIN)
    else:
        assign_role(account, role, by=year.get("admin", FOUNDER), note="Obertura dels comptes.")


def publish_texts(year):
    """Els de la junta, el del mandat SEPA i el «Soc major d'edat» de les activitats."""
    texts = consents.board_texts() | {
        "sepa_mandate": SEPA_TEXT, guests.ADULT: guests.ADULT_PROPOSAL,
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
