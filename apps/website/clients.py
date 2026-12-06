"""Excepció de client de l'art. 21.2 LSSI (T-M07-36; decisió 108, C.3; P-710, resposta pendent de
la gestoria).

Qui paga una quota, una inscripció a una activitat o a un curs, o una llicència (l'esdeveniment
`charge.paid` de la 00, que ja escolten el 02 i el 06) rep per defecte el butlletí del club, amb la
baixa a cada correu. **Irreversible (D2):** tot és darrere de `website.client_exception_enabled`,
**apagat**: apagat, el subscriptor no dona d'alta ningú i `newsletter.recipients` no envia res a
cap alta d'aquesta base (tampoc a les que es van fer mentre era encès).

- Mai es dona d'alta qui ja hi té una subscripció (pendent, confirmada o de baixa) ni qui ha dit
  que no (`ClientObjection`): la casella «No vull rebre informació d'activitats» en donar les dades
  (`object_to`, que han de cridar els formularis del 01, el 02 i el 06) o qualsevol baixa.
- El correu és el de contacte de la persona del càrrec i, si no en té, el d'entrada del seu compte
  personal; un «no» o una subscripció amb qualsevol dels seus correus val per a tots. Una persona
  anonimitzada, mai.
"""

import hashlib
import hmac
import secrets

from django import forms
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy

from apps.core import audit, business_settings
from apps.core.persons import ANONYMOUS_EMAIL_DOMAIN

from .models import ClientObjection, NewsletterEvent, NewsletterSubscription

SWITCH = "website.client_exception_enabled"
KINDS = frozenset(
    {"fee", "enrolment", "licence"}
)  # `core.Charge.Kind`: quota, inscripció, llicència
ADDED = "website.client_exception_added"
ACTOR = audit.system("website.client_exception")


def enabled() -> bool:
    return bool(business_settings.get(SWITCH))


def _hash(email: str, key: str | None = None) -> str:
    key = (key or settings.SECRET_KEY).encode()
    return hmac.new(key, email.strip().lower().encode(), hashlib.sha256).hexdigest()


@transaction.atomic
def object_to(email: str) -> None:
    """La persona diu que no (casella en donar les dades o baixa): no es tornarà a donar d'alta
    per aquesta via. Es desa encara que l'interruptor sigui apagat. Una alta que ja tenia per
    aquesta via es dona de baixa: el «no» val també després d'haver pagat."""
    if email and email.strip():
        ClientObjection.objects.get_or_create(email_hash=_hash(email))
        from .newsletter import forget  # el butlletí importa aquest mòdul

        client = NewsletterSubscription.objects.filter(basis=NewsletterSubscription.Basis.CLIENT)
        for subscription in client.select_for_update().filter(email=email.strip().lower()):
            forget(subscription)


FIELD = "no_activity_info"


def objection_field() -> forms.BooleanField:
    """La casella per dir que no en donar les dades (T-M07-36), igual a tots els formularis del 02
    i del 06. Surt sempre, també amb l'interruptor apagat, perquè el «no» valgui quan s'encengui."""
    return forms.BooleanField(
        label=gettext_lazy("No vull rebre informació d'activitats del C.R.I.S."), required=False,
        help_text=gettext_lazy("Marca-la si no vols que el club t'enviï informació de les seves "
                               "activitats. Cada correu porta l'enllaç per donar-te'n de baixa."),
    )  # fmt: skip


def object_to_person(person) -> None:
    """Com `object_to`, amb tots els correus de la persona (`_emails`)."""
    for email in _emails(person):
        object_to(email)


def objected(email: str) -> bool:
    """També amb les claus anteriors (`SECRET_KEY_FALLBACKS`): canviar-la no esborra un «no»."""
    keys = [settings.SECRET_KEY, *getattr(settings, "SECRET_KEY_FALLBACKS", [])]
    return ClientObjection.objects.filter(email_hash__in=[_hash(email, k) for k in keys]).exists()


def _emails(person) -> list[str]:
    """El correu de contacte i els d'entrada dels comptes personals; el primer és el de l'alta."""
    from apps.accounts.models import Account

    logins = person.accounts.filter(kind=Account.Kind.PERSONAL).values_list("login", flat=True)
    emails = [e.strip().lower() for e in (person.contact_email, *logins) if e and e.strip()]
    return list(dict.fromkeys(emails))


@transaction.atomic
def on_charge_paid(event) -> NewsletterSubscription | None:
    """Subscriptor de `charge.paid` (es registra a `apps.py`). Apagat, no fa res."""
    if not enabled() or event.payload.get("kind") not in KINDS:
        return None
    from apps.core.models import Charge

    charge = Charge.objects.select_related("person").filter(pk=event.payload.get("charge")).first()
    if charge is None or charge.person.status != charge.person.Status.ACTIVE:
        return None
    emails = _emails(charge.person)
    if not emails or emails[0].endswith("@" + ANONYMOUS_EMAIL_DOMAIN):
        return None
    # Un «no» o una subscripció amb qualsevol correu de la persona val per a tots.
    if any(objected(e) for e in emails):
        return None
    if NewsletterSubscription.objects.select_for_update().filter(email__in=emails).exists():
        return None
    email = emails[0]
    now = timezone.now()
    subscription = NewsletterSubscription.objects.create(
        email=email, status=NewsletterSubscription.Status.CONFIRMED,
        basis=NewsletterSubscription.Basis.CLIENT, token=secrets.token_urlsafe(32),
        requested_at=now, confirmed_at=now,
    )  # fmt: skip
    NewsletterEvent.objects.create(subscription=subscription, kind=NewsletterEvent.Kind.CLIENT)
    audit.record(ADDED, actor=ACTOR, target=subscription, details={"charge": charge.pk})
    return subscription
