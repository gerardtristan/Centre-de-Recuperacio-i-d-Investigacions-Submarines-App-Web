"""Límits dels enllaços del correu: recuperació, reenviament de la verificació (decisió 065,
RN-M01-58) i, amb els mateixos valors, confirmació d'un correu d'entrada nou (RN-M01-79). Són
valors de seguretat al codi, com els de V-01 (`security.py`): les regles de seguretat no
s'editen des de l'app (059). Per ajustar-los cal una decisió nova que canviï RN-M01-58 i,
després, el valor d'aquest fitxer; les proves el llegeixen d'aquí.

- Per destinatari (adreça normalitzada) i finalitat: com a màxim 3 correus per hora i 6 cada
  24 hores, vinguin d'on vinguin les peticions.
- Per origen, conjunt per a les tres finalitats: quan arriba a 10 peticions acceptades en
  15 minuts, queda limitat 15 minuts comptats des de la desena.
- Una petició limitada per origen no es desa: no compta i no allarga res. Una de limitada
  per destinatari no envia res ni compta per al destinatari, però sí per a l'origen
  (decisió 066): així el límit d'origen avança igual tant si l'adreça té compte com si no.
- No té res a veure amb el comptador d'intents fallits de l'entrada (V-01).
"""

from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone

from .models import EmailLinkRequest, login_fingerprint
from .security import IP_MAX_FAILURES, IP_WINDOW


@dataclass(frozen=True)
class Window:
    max_count: int
    period: timedelta


RECIPIENT_WINDOWS = (Window(3, timedelta(hours=1)), Window(6, timedelta(hours=24)))
ORIGIN_WINDOW = Window(10, timedelta(minutes=15))
ORIGIN_COOLDOWN = timedelta(minutes=15)
# RN-M01-59: estat intermedi d'un compte pendent per demanar reenviaments (066: no és d'un sol ús).
RESEND_STATE = timedelta(minutes=10)
# El més llarg dels terminis: les peticions més velles ja no serveixen per a res i s'esborren.
RETENTION = max(window.period for window in (*RECIPIENT_WINDOWS, ORIGIN_WINDOW))
# T-M01-39b (072, Q-085): una petició de recuperació que la cua no ha pogut processar en 5 minuts
# caduca i no envia res; la IP només cal per al límit d'origen (15 minuts més 15 de bloqueig).
RESET_MAX_DELAY = timedelta(minutes=5)
RESET_IP_RETENTION = ORIGIN_WINDOW.period + ORIGIN_COOLDOWN


def recipient_key(email: str) -> str:
    """Empremta de l'adreça normalitzada: el registre de límits no guarda cap correu. És la
    mateixa que la del compte personal (`Account.login_hash`)."""
    return login_fingerprint(email)


def _advisory_lock(key: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [key])


def lock_origin(ip: str) -> None:
    """Dins d'una transacció: les peticions del mateix origen es comproven d'una en una, de
    manera que moltes alhora no passen més enllà del límit. Claus diferents de les de
    l'entrada: aquests límits no la frenen."""
    _advisory_lock(f"cris-email-links-ip:{ip}")


def lock_recipient(key: str) -> None:
    _advisory_lock(f"cris-email-links-to:{key}")


EMAIL_LINK_PURPOSES = (
    EmailLinkRequest.Purpose.RESET_PASSWORD,
    EmailLinkRequest.Purpose.VERIFY_EMAIL,
    EmailLinkRequest.Purpose.CHANGE_EMAIL,
    EmailLinkRequest.Purpose.EMAIL_LOGIN,  # T-M01-56: el mateix límit conjunt per origen
)


def origin_limited(
    ip: str,
    now=None,
    *,
    purposes=EMAIL_LINK_PURPOSES,
    window: Window = ORIGIN_WINDOW,
    cooldown: timedelta = ORIGIN_COOLDOWN,
) -> bool:
    now = now or timezone.now()
    latest = list(
        EmailLinkRequest.objects.filter(ip_address=ip, purpose__in=purposes)
        .order_by("-created_at")
        .values_list("created_at", flat=True)[: window.max_count]
    )
    if len(latest) < window.max_count:
        return False
    newest, oldest = latest[0], latest[-1]
    return newest - oldest <= window.period and now < newest + cooldown


def recipient_limited(key: str, purpose: str, now=None, *, windows=RECIPIENT_WINDOWS) -> bool:
    now = now or timezone.now()
    # Una de pendent (T-M01-39b) encara no s'ha enviat: no compta.
    sent = EmailLinkRequest.objects.filter(recipient_hash=key, purpose=purpose).exclude(
        status=EmailLinkRequest.Status.PENDING
    )
    return any(
        sent.filter(created_at__gt=now - window.period).count() >= window.max_count
        for window in windows
    )


# --- Formulari «Fer-se soci» (T-M01-13) --------------------------------------------------------
# Mateix mecanisme, amb llindars PROVISIONALS de la configuració [A validar] i comptadors propis.
JOIN = EmailLinkRequest.Purpose.JOIN
GUEST_LICENCE = EmailLinkRequest.Purpose.GUEST_LICENCE  # P-450: amb el seu propi compte
SIGNUP = EmailLinkRequest.Purpose.SIGNUP  # T-M01-53: crear el compte personal, a part


def _join_origin_window() -> Window:
    # Mai més llarg que RETENTION: la tasca diària esborra les peticions més velles.
    minutes = timedelta(minutes=settings.JOIN_FORM_ORIGIN_MINUTES)
    return Window(settings.JOIN_FORM_ORIGIN_MAX, min(minutes, RETENTION))


def start_join(ip: str, purpose: str = JOIN) -> EmailLinkRequest | None:
    """Dins d'una transacció. Torna la petició acceptada, o None si l'origen està limitat
    (aleshores no es desa res). D'un en un per origen, com els enllaços del correu. Cada
    finalitat (`JOIN` o `GUEST_LICENCE`) compta a part, amb els mateixos llindars."""
    lock_origin(ip)
    window = _join_origin_window()
    if origin_limited(ip, purposes=(purpose,), window=window, cooldown=window.period):
        return None
    return EmailLinkRequest.objects.create(ip_address=ip, purpose=purpose)


def join_receipt_allowed(accepted: EmailLinkRequest, email: str) -> bool:
    """Dins de la mateixa transacció: es pot enviar el rebut a aquesta adreça? Si sí, la
    petició en guarda l'empremta i compta per al destinatari."""
    windows = (Window(settings.JOIN_FORM_RECIPIENT_MAX_PER_DAY, timedelta(hours=24)),)
    return _recipient_allowed(accepted, email, windows)


def _recipient_allowed(accepted: EmailLinkRequest, email: str, windows) -> bool:
    key = recipient_key(email)
    lock_recipient(key)
    if recipient_limited(key, accepted.purpose, windows=windows):
        return False
    accepted.recipient_hash = key
    accepted.save(update_fields=["recipient_hash"])
    return True


# --- Verificació pública del carnet (T-M01-20; RN-M01-28, CA-M01-16) ---------------------------
# Límit per origen de V-01 (`security.py`): 20 consultes en 15 minuts → 15 minuts. Compten totes,
# vàlides o no, perquè el límit no digui res del testimoni. Només es desa l'origen.
CARD_VERIFY = EmailLinkRequest.Purpose.CARD_VERIFY
CARD_VERIFY_WINDOW = Window(IP_MAX_FAILURES, IP_WINDOW)


def start_card_verification(ip: str) -> bool:
    """Dins d'una transacció. Fals si l'origen està limitat (aleshores no es desa res)."""
    lock_origin(ip)
    if origin_limited(
        ip, purposes=(CARD_VERIFY,), window=CARD_VERIFY_WINDOW, cooldown=CARD_VERIFY_WINDOW.period
    ):
        return False
    EmailLinkRequest.objects.create(ip_address=ip, purpose=CARD_VERIFY)
    return True


# --- Enllaços de convidat (T-M00-02; spec 00, RN-24, V-02, CA-02.6 i CA-02.7) ------------------
# Testimonis que no funcionen: 10 des d'un mateix origen en 15 minuts → 15 minuts (V-02). Només
# es desa l'origen, mai el testimoni. Mentre dura el bloqueig no es desa res: no s'allarga.
GUEST_FAILED = EmailLinkRequest.Purpose.GUEST_LINK_FAILED
GUEST_FAILED_WINDOW = Window(10, timedelta(minutes=15))
GUEST_FAILED_COOLDOWN = timedelta(minutes=15)
# Demanar un enllaç nou amb el correu (CA-02.6). V-02 no en fixa cap límit: s'hi apliquen els
# valors de RN-M01-58 (per origen i per destinatari), amb comptadors propis
# [A confirmar: responsable].
GUEST_NEW = EmailLinkRequest.Purpose.GUEST_LINK_REQUEST


def guest_link_blocked(ip: str) -> bool:
    """Dins d'una transacció, d'un en un per origen: ha arribat als intents fallits de V-02?"""
    lock_origin(ip)
    return origin_limited(
        ip, purposes=(GUEST_FAILED,), window=GUEST_FAILED_WINDOW, cooldown=GUEST_FAILED_COOLDOWN
    )


def record_guest_link_failure(ip: str) -> None:
    EmailLinkRequest.objects.create(ip_address=ip, purpose=GUEST_FAILED)


def start_guest_link_request(ip: str) -> EmailLinkRequest | None:
    """Dins d'una transacció. Torna la petició acceptada, o None si l'origen està limitat
    (aleshores no es desa res)."""
    lock_origin(ip)
    if origin_limited(ip, purposes=(GUEST_NEW,)):
        return None
    return EmailLinkRequest.objects.create(ip_address=ip, purpose=GUEST_NEW)


def guest_link_request_allowed(accepted: EmailLinkRequest, email: str) -> bool:
    """Dins de la mateixa transacció: es pot enviar a aquesta adreça? Si sí, la petició en
    guarda l'empremta i compta per al destinatari."""
    return _recipient_allowed(accepted, email, RECIPIENT_WINDOWS)


# --- La cerca global de l'administració (ENC-153; RN-M01-110) -----------------------------------
# Per compte i no per origen: l'empremta del compte va on aniria la del destinatari. Mai el text.
# No és una `Purpose` del model: no és cap petició pública i no té cap correu.
SEARCH = "search"


def start_search(account, max_per_minute: int) -> bool:
    """Fals si el compte ja ha fet `max_per_minute` cerques en un minut (aleshores no es desa res).
    `purge_old` n'esborra les files passades 24 hores."""
    key = recipient_key(f"cerca:{account.pk}")
    window = Window(max_per_minute, timedelta(minutes=1))
    with transaction.atomic():
        lock_recipient(key)
        if recipient_limited(key, SEARCH, windows=(window,)):
            return False
        EmailLinkRequest.objects.create(purpose=SEARCH, recipient_hash=key)
    return True


def purge_old(now=None) -> int:
    """Cada 5 minuts (T-M01-39b): esborra les peticions de més de 24 hores, caduca les de
    recuperació que encara són pendents passat el retard màxim (sense l'empremta) i buida la IP
    de les de recuperació de més de 30 minuts."""
    now = now or timezone.now()
    queued = (EmailLinkRequest.Purpose.RESET_PASSWORD, EmailLinkRequest.Purpose.EMAIL_LOGIN)
    reset = EmailLinkRequest.objects.filter(purpose__in=queued)  # les que passen per la cua
    reset.filter(
        status=EmailLinkRequest.Status.PENDING, created_at__lt=now - RESET_MAX_DELAY
    ).update(status=EmailLinkRequest.Status.EXPIRED, recipient_hash="")
    reset.filter(created_at__lte=now - RESET_IP_RETENTION, ip_address__isnull=False).update(
        ip_address=None
    )
    deleted, _ = EmailLinkRequest.objects.filter(created_at__lte=now - RETENTION).delete()
    return deleted
