"""Entrar i crear el compte personal amb Google, OpenID Connect (T-M01-54; decisió 108, D.2).

- Només comptes personals: les rutes són de l'entrada personal i només es busquen comptes
  personals; l'entrada d'administració continua amb nom d'usuari i TOTP. Un compte amb doble
  factor continua demanant el codi.
- `state`, `nonce` i PKCE (S256) els genera i comprova authlib, lligats a la sessió. El testimoni
  d'identitat es valida (signatura amb les claus de Google, emissor, audiència, caducitat i
  `nonce`); sense testimoni validat no hi ha identitat. Només se'n fan servir `sub`, el nom i el
  correu, i només si Google diu que el correu és verificat. Cap testimoni ni clau al registre.
- Si el correu ja té un compte personal, s'hi enllaça només després d'escriure'n la contrasenya
  (P-790): Google demostra el correu, no que el compte de la plataforma sigui seu.
- Darrere de l'ajust `accounts.google_login_enabled` (apagat) i de les dues variables d'entorn.
"""

import functools
import time

from authlib.integrations.django_client import OAuth
from django.conf import settings
from django.db import transaction

from apps.core import audit, business_settings, consents
from apps.core.models import Consent, Person
from apps.core.normalization import normalize_email

from . import invitations, signals, signup
from .models import Account, GoogleIdentity

SWITCH = "accounts.google_login_enabled"
METADATA_URL = "https://accounts.google.com/.well-known/openid-configuration"
CLIENT_KWARGS = {"scope": "openid email profile", "code_challenge_method": "S256"}
LINKED = "accounts.google_linked"
CREATED = "accounts.google_signup"
USED = "auth.google_login_used"
SESSION_KEY = "google_identity"
IDENTITY_SECONDS = 10 * 60  # temps per confirmar l'enllaç o acabar el compte nou


def enabled() -> bool:
    keys = settings.GOOGLE_OIDC_CLIENT_ID and settings.GOOGLE_OIDC_CLIENT_SECRET
    return bool(keys) and bool(business_settings.get(SWITCH))


@functools.lru_cache(maxsize=1)
def _client(client_id, client_secret):
    # Un client per procés: les metadades i les claus de Google es baixen una vegada (authlib
    # les torna a baixar si arriba una clau nova).
    return OAuth().register(
        "google",
        client_id=client_id,
        client_secret=client_secret,
        server_metadata_url=METADATA_URL,
        client_kwargs=CLIENT_KWARGS,
    )


def client():
    return _client(settings.GOOGLE_OIDC_CLIENT_ID, settings.GOOGLE_OIDC_CLIENT_SECRET)


def identity_from(token) -> dict | None:
    """Del testimoni validat per authlib (`userinfo`), només el que cal; None si no n'hi ha o si
    el correu no és verificat."""
    claims = token.get("userinfo") or {}
    email = normalize_email(claims.get("email") or "")
    if claims.get("email_verified") is not True or "@" not in email or not claims.get("sub"):
        return None
    return {
        "sub": str(claims["sub"]),
        "email": email,
        "first_name": (claims.get("given_name") or claims.get("name") or "")[:100],
        "last_name": (claims.get("family_name") or "")[:150],
        "at": time.time(),
    }


def remember(request, identity: dict) -> None:
    request.session[SESSION_KEY] = identity


def remembered(request) -> dict | None:
    identity = request.session.get(SESSION_KEY)
    if not identity or time.time() - identity["at"] > IDENTITY_SECONDS:
        request.session.pop(SESSION_KEY, None)
        return None
    return identity


def forget(request) -> None:
    request.session.pop(SESSION_KEY, None)


def linked_account(sub: str):
    link = (
        GoogleIdentity.objects.select_related("account__totp_device")
        .filter(subject=sub, account__kind=Account.Kind.PERSONAL)
        .first()
    )
    return link.account if link else None


def personal_account(email: str):
    return Account.objects.filter(kind=Account.Kind.PERSONAL, login=email).first()


def link(account, sub: str, *, request) -> None:
    """Després que la persona hagi escrit la contrasenya del compte. Si el compte ja tenia un
    altre compte de Google, el substitueix."""
    GoogleIdentity.objects.update_or_create(account=account, defaults={"subject": sub})
    audit.record(LINKED, actor=account, target=account, request=request)


def create_account(request, identity: dict, data: dict, texts: dict):
    """Compte personal nou amb el correu verificat per Google: actiu, sense contrasenya (la pot
    triar amb «He oblidat la contrasenya») i enllaçat. Torna el compte, o None si mentrestant
    l'adreça ja té compte o persona (llavors, com a «Crea el compte», cap persona nova: la
    persona sense compte rep la invitació)."""
    email = identity["email"]
    with transaction.atomic():
        if Account.objects.select_for_update().filter(login=email).exists():
            return None
        known = signup._person_without_account(email)
        if known is not None:
            invitations.send(known, request=request)
            return None
        person = Person.objects.create(
            origin=Person.Origin.WEB,
            first_name=data["first_name"],
            last_name=data["last_name"],
            contact_email=email,
        )
        account = Account.objects.create_personal(person, email)
        account.status = Account.Status.ACTIVE
        account.save(update_fields=["status", "updated_at"])
        wanted = ["privacy"] + (["newsletter"] if data.get("accept_newsletter") else [])
        for kind in wanted:
            consents.grant_accepted(
                person, texts[kind], channel=Consent.Channel.WEB, by=account, request=request
            )
        GoogleIdentity.objects.create(account=account, subject=identity["sub"])
        audit.record(
            CREATED,
            actor=account,
            target=account,
            details={"newsletter": "newsletter" in wanted},
            request=request,
        )
        # El correu ja és verificat: el 07 subscriu al butlletí si s'ha marcat (T-M07-32).
        signals.email_verified.send(sender=Account, account=account, request=request)
    return account
