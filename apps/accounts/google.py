"""Entrar i crear el compte personal amb Google, OpenID Connect (T-M01-54; decisió 108, D.2).

- Només comptes personals: les rutes són de l'entrada personal i només es busquen comptes
  personals; l'entrada d'administració continua amb nom d'usuari i TOTP. Un compte amb doble
  factor continua demanant el codi.
- `state`, `nonce` i PKCE (S256) els genera i comprova authlib, lligats a la sessió. El testimoni
  d'identitat es valida (signatura amb les claus de Google, emissor, audiència, caducitat i
  `nonce`); sense testimoni validat no hi ha identitat. Només se'n fan servir `sub`, el nom i el
  correu, i només si Google diu que el correu és verificat. Cap testimoni ni clau al registre.
- Si el correu ja té un compte personal, s'hi enllaça només després d'escriure'n la contrasenya
  (P-790) i, si té doble factor, el codi: Google demostra el correu, no que el compte de la
  plataforma sigui seu. Un compte ja enllaçat a un altre compte de Google no se substitueix:
  primer s'ha de desenllaçar. Enllaçar o crear el compte avisa el titular per correu.
- L'enllaç s'esborra en restablir la contrasenya pel correu i en canviar el correu d'entrada.
- Darrere de l'ajust `accounts.google_login_enabled` (apagat) i de les dues variables d'entorn.
"""

import functools
import time

from authlib.integrations.django_client import OAuth
from django.conf import settings
from django.db import IntegrityError, transaction

from apps.core import audit, business_settings, consents, mail
from apps.core.models import Consent, Person
from apps.core.normalization import normalize_email
from apps.website import clients

from . import invitations, limits, signals, signup
from .models import Account, GoogleIdentity

SWITCH = "accounts.google_login_enabled"
METADATA_URL = "https://accounts.google.com/.well-known/openid-configuration"
CLIENT_KWARGS = {"scope": "openid email profile", "code_challenge_method": "S256"}
LINKED = "accounts.google_linked"
UNLINKED = "accounts.google_unlinked"
NOTICE_TEMPLATE = "google-enllacat"
PENDING_LINK_KEY = "google_pending_link"  # enllaç que espera el codi del doble factor
ISSUERS = ["https://accounts.google.com", "accounts.google.com"]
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


def authorize(request):
    """La resposta de Google, amb el testimoni validat: `state` i PKCE (sessió), `nonce`,
    signatura, caducitat, emissor i audiència (el nostre client, explícit: authlib no la
    comprova si no se li diu)."""
    claims_options = {
        "iss": {"essential": True, "values": ISSUERS},
        "aud": {"essential": True, "values": [settings.GOOGLE_OIDC_CLIENT_ID]},
    }
    return client().authorize_access_token(request, claims_options=claims_options)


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
    """En qualsevol sortida del flux: el nom i el correu de Google no es queden a la sessió."""
    request.session.pop(SESSION_KEY, None)
    request.session.pop(PENDING_LINK_KEY, None)


def remember_pending_link(request, account, sub: str) -> None:
    """Contrasenya correcta d'un compte amb doble factor: s'enllaça quan el codi és correcte."""
    request.session[PENDING_LINK_KEY] = {"account": account.pk, "sub": sub, "at": time.time()}


def finish_pending_link(request, account) -> None:
    """Des de `views._finish`, amb el codi correcte: enllaça si l'estat pendent és d'aquest
    compte personal i no ha caducat."""
    pending = request.session.pop(PENDING_LINK_KEY, None)
    if (
        pending
        and pending["account"] == account.pk
        and account.kind == Account.Kind.PERSONAL
        and time.time() - pending["at"] <= IDENTITY_SECONDS
    ):
        link(account, pending["sub"], request=request)


def linked_account(sub: str):
    link = (
        GoogleIdentity.objects.select_related("account__totp_device")
        .filter(subject=sub, account__kind=Account.Kind.PERSONAL)
        .first()
    )
    return link.account if link else None


def personal_account(email: str):
    return Account.objects.filter(kind=Account.Kind.PERSONAL, login=email).first()


def _notify(account, *, created: bool) -> None:
    mail.queue_email(
        NOTICE_TEMPLATE, to=account.login, person=account.person, context={"created": created}
    )


def link(account, sub: str, *, request) -> bool:
    """Després de la contrasenya (i el codi) del compte. No substitueix mai un altre enllaç ni
    pren el compte de Google d'un altre compte: torna False."""
    try:
        with transaction.atomic():
            _link, created = GoogleIdentity.objects.get_or_create(
                account=account, defaults={"subject": sub}
            )
    except IntegrityError:  # aquest compte de Google ja és d'un altre compte
        return False
    if not created:
        return _link.subject == sub
    audit.record(LINKED, actor=account, target=account, request=request)
    _notify(account, created=False)
    return True


def unlink(account, *, reason: str, request=None) -> None:
    """Des de «Seguretat del compte», en restablir la contrasenya o en canviar el correu."""
    removed, _ = GoogleIdentity.objects.filter(account=account).delete()
    if removed:
        audit.record(
            UNLINKED, actor=account, target=account, details={"reason": reason}, request=request
        )


def create_account(request, identity: dict, data: dict, texts: dict):
    """Compte personal nou amb el correu verificat per Google: actiu, sense contrasenya (la pot
    triar amb «He oblidat la contrasenya») i enllaçat. Torna el compte, o None si mentrestant
    l'adreça ja té compte o persona (llavors, com a «Crea el compte», cap persona nova: la
    persona sense compte rep la invitació)."""
    email = identity["email"]
    try:
        return _create(request, identity, data, texts, email)
    except IntegrityError:  # el mateix compte de Google alhora des d'un altre navegador
        return None


@transaction.atomic
def _create(request, identity, data, texts, email):
    # Dues altes alhora amb el mateix correu s'esperen (com «Crea el compte»).
    limits.lock_recipient(limits.recipient_key(email))
    if data.get(clients.FIELD):
        clients.object_to(email, notify=True)  # T-M07-36e: com a «Crea el compte»
    if Account.objects.filter(login=email).exists():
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
    # P-1076 A (decisió 130): el «no» de la mateixa pantalla també val per al butlletí.
    newsletter = data.get("accept_newsletter") and not data.get(clients.FIELD)
    wanted = ["privacy"] + (["newsletter"] if newsletter else [])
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
    _notify(account, created=True)
    return account
