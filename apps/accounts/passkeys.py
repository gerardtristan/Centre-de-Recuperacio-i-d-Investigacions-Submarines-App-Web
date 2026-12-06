"""Claus d'accés (passkeys, WebAuthn) dels comptes personals (T-M01-55; decisió 108, D.3).

- Només comptes personals: l'entrada amb clau només troba claus de comptes personals actius i no
  bloquejats; l'administració continua amb nom d'usuari i TOTP. La clau amb verificació de
  l'usuari ja és el doble factor: amb el TOTP actiu, no es demana el codi (P-792 B, decisió 109).
- Claus detectables (sense escriure el correu) i verificació de l'usuari obligatòria (Face ID,
  empremta o PIN, al dispositiu). Del dispositiu només es desa la clau pública, l'identificador
  i el comptador: cap dada biomètrica. Un comptador que no creix (clau clonada) no entra i
  queda al registre d'activitat amb el número de la clau.
- Cada repte és d'un sol ús, lligat a la sessió i caduca en 5 minuts. L'origen i el domini:
  `WEBAUTHN_RP_ID` i `WEBAUTHN_ORIGINS` o, si no hi són, els de la petició.
- Com a màxim `accounts.passkeys_max` claus per compte (ajust, 10 per defecte).
- Darrere de l'ajust `accounts.passkeys_enabled` (apagat). Recuperació: el camí que ja existeix
  (la contrasenya i «He oblidat la contrasenya»).
- Cap clau invisible (com Google a la revisió de la T-M01-54): afegir-ne una avisa el titular per
  correu, es veuen i es treuen a «Seguretat del compte», i restablir la contrasenya pel correu les
  treu totes (qui hagués entrat sense permís en perd l'accés).
"""

import json
import logging
import time

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from webauthn import (
    base64url_to_bytes,
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import bytes_to_base64url
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from apps.core import audit, business_settings, mail

from .models import Account, Passkey
from .sessions import end_other_sessions

SWITCH = "accounts.passkeys_enabled"
ADDED, RENAMED, REMOVED = (
    "accounts.passkey_added",
    "accounts.passkey_renamed",
    "accounts.passkey_removed",
)
USED = "auth.passkey_login_used"
REFUSED = "auth.passkey_refused"
MAX_SETTING = "accounts.passkeys_max"
logger = logging.getLogger("cris.security")
NOTICE_TEMPLATE = "clau-acces-afegida"
REGISTER_KEY, LOGIN_KEY = "passkey_register", "passkey_login"
CHALLENGE_SECONDS = 5 * 60


def enabled() -> bool:
    return bool(business_settings.get(SWITCH))


def _rp(request):
    """El domini (RP ID) i els orígens acceptats: els de l'entorn (`WEBAUTHN_RP_ID`,
    `WEBAUTHN_ORIGINS`) o, si no hi són, els de la petició (que `ALLOWED_HOSTS` ja limita)."""
    host = request.get_host()
    rp_id = settings.WEBAUTHN_RP_ID or host.rsplit(":", 1)[0]
    return rp_id, settings.WEBAUTHN_ORIGINS or [f"{request.scheme}://{host}"]


def _remember(request, key, challenge, **extra):
    request.session[key] = {"challenge": bytes_to_base64url(challenge), "at": time.time(), **extra}


def _take(request, key):
    """El repte desat, que només es pot fer servir una vegada; None si no n'hi ha o ha caducat."""
    state = request.session.pop(key, None)
    if not state or time.time() - state["at"] > CHALLENGE_SECONDS:
        return None
    return state


def registration_options(request, account) -> str:
    rp_id, _origins = _rp(request)
    options = generate_registration_options(
        rp_id=rp_id,
        rp_name=settings.TOTP_ISSUER_NAME,
        user_id=str(account.pk).encode(),  # cap dada personal: el número intern del compte
        user_name=account.login,
        exclude_credentials=[
            PublicKeyCredentialDescriptor(id=bytes(p.credential_id)) for p in account.passkeys.all()
        ],
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
    )
    _remember(request, REGISTER_KEY, options.challenge, account=account.pk)
    return options_to_json(options)


def register(request, account, credential: str, name: str):
    """Torna la clau desada, o None si la resposta no és vàlida (repte, origen, domini,
    verificació de l'usuari) o ja és d'un compte."""
    state = _take(request, REGISTER_KEY)
    if state is None or state["account"] != account.pk:
        return None
    rp_id, origins = _rp(request)
    try:
        verified = verify_registration_response(
            credential=credential,
            expected_challenge=base64url_to_bytes(state["challenge"]),
            expected_rp_id=rp_id,
            expected_origin=origins,
            require_user_verification=True,
        )
    except (WebAuthnException, ValueError, KeyError, TypeError):
        return None
    if Passkey.objects.filter(credential_id=verified.credential_id).exists():
        return None
    if account.passkeys.count() >= business_settings.get(MAX_SETTING):
        return None
    try:
        with transaction.atomic():
            passkey = Passkey.objects.create(
                account=account,
                name=name,
                credential_id=verified.credential_id,
                public_key=verified.credential_public_key,
                sign_count=verified.sign_count,
            )
    except IntegrityError:  # la mateixa clau desada alhora per una altra petició
        return None
    audit.record(
        ADDED, actor=account, target=account, details={"passkey": passkey.pk}, request=request
    )
    mail.queue_email(
        NOTICE_TEMPLATE,
        to=account.login,
        person=account.person,
        context={"name": name, "added_at": timezone.localtime(passkey.created_at)},
    )
    return passkey


def login_options(request) -> str:
    rp_id, _origins = _rp(request)
    options = generate_authentication_options(
        rp_id=rp_id, user_verification=UserVerificationRequirement.REQUIRED
    )
    _remember(request, LOGIN_KEY, options.challenge)
    return options_to_json(options)


def authenticate(request, credential: str):
    """La clau (amb el seu compte personal) si la resposta és vàlida i ha verificat la persona;
    None si no (també si el compte no és personal). L'estat del compte (actiu, bloquejat) el
    comprova qui crida."""
    state = _take(request, LOGIN_KEY)
    if state is None:
        return None
    rp_id, origins = _rp(request)
    try:
        raw_id = base64url_to_bytes(json.loads(credential)["rawId"])
    except (ValueError, KeyError, TypeError):
        return None
    with transaction.atomic():
        passkey = (
            Passkey.objects.select_for_update(of=("self",))
            .select_related("account__totp_device")
            .filter(credential_id=raw_id, account__kind=Account.Kind.PERSONAL)
            .first()
        )
        if passkey is None:
            return None
        try:
            verified = verify_authentication_response(
                credential=credential,
                expected_challenge=base64url_to_bytes(state["challenge"]),
                expected_rp_id=rp_id,
                expected_origin=origins,
                credential_public_key=bytes(passkey.public_key),
                credential_current_sign_count=passkey.sign_count,
                require_user_verification=True,
            )
        except (WebAuthnException, ValueError, KeyError, TypeError) as error:
            if "sign count" in str(error):
                # Clau clonada (o resposta falsificada: el comptador es mira abans que la firma).
                logger.warning("passkey_sign_count passkey=%s", passkey.pk)
                audit.record(REFUSED, actor=audit.ANONYMOUS, target=passkey.account,
                             details={"passkey": passkey.pk, "reason": "sign_count"},
                             request=request)  # fmt: skip
            return None
        if not verified.user_verified:  # defensa en profunditat: la UV és el doble factor
            return None
        passkey.sign_count, passkey.last_used_at = verified.new_sign_count, timezone.now()
        passkey.save(update_fields=["sign_count", "last_used_at"])
    return passkey


def rename(passkey, name: str, *, request) -> None:
    old, passkey.name = passkey.name, name
    passkey.save(update_fields=["name"])
    audit.record(RENAMED, actor=passkey.account, target=passkey.account, field="name",
                 old=old, new=name, request=request)  # fmt: skip


def remove(passkey, *, request) -> None:
    """Treu la clau i tanca les altres sessions del compte (les que hi hagin entrat); la de qui
    la treu continua oberta."""
    account, pk = passkey.account, passkey.pk
    passkey.delete()
    audit.record(REMOVED, actor=account, target=account, details={"passkey": pk}, request=request)
    end_other_sessions(request, account)


def remove_all(account, *, reason: str, request=None) -> None:
    """En restablir la contrasenya pel correu: cap clau d'abans no continua valent."""
    removed, _ = Passkey.objects.filter(account=account).delete()
    if removed:
        audit.record(REMOVED, actor=account, target=account,
                     details={"reason": reason, "count": removed}, request=request)  # fmt: skip
