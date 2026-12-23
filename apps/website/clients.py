"""Excepció de client de l'art. 21.2 LSSI (T-M07-36; decisió 108, C.3; P-710, definitiva a la 115).

Qui paga una quota, una inscripció a una activitat o a un curs, o una llicència (l'esdeveniment
`charge.paid` de la 00, que ja escolten el 02 i el 06) rep per defecte el butlletí del club, amb la
baixa a cada correu. **Irreversible (D2):** tot és darrere de `website.client_exception_enabled`,
**apagat**: apagat, el subscriptor no dona d'alta ningú i `newsletter.recipients` no envia res a
cap alta d'aquesta base (tampoc a les que es van fer mentre era encès). A producció, només
s'encén amb el sí del propietari.

- Mai es dona d'alta qui ja hi té una subscripció (pendent, confirmada o de baixa) ni qui ha dit
  que no (`ClientObjection`): la casella «No vull rebre informació d'activitats» en donar les dades
  (`object_to`, que han de cridar els formularis del 01, el 02 i el 06; també atura el butlletí:
  P-1076 A, decisió 130) o qualsevol baixa.
- El correu és el de contacte de la persona del càrrec i, si no en té, el d'entrada del seu compte
  personal; un «no» o una subscripció amb qualsevol dels seus correus val per a tots. Una persona
  anonimitzada, mai.
- En enviar (`current_emails`; T-M07-42, decisions 110 i 115, P-710): només reben el butlletí
  per aquesta base els socis actius i qui ha pagat una activitat, un curs o una llicència dins
  `website.client_exception_months` (12 d'inici). Una alta d'abans que ja no hi entra no rep res.
"""

import hashlib
import hmac
import secrets

from django import forms
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy

from apps.core import audit, business_settings, charges
from apps.core.persons import ANONYMOUS_EMAIL_DOMAIN
from apps.payments.expiry import months_after

from .models import ClientObjection, NewsletterEvent, NewsletterSubscription

SWITCH = "website.client_exception_enabled"
KINDS = frozenset(
    {"fee", "enrolment", "licence"}
)  # `core.Charge.Kind`: quota, inscripció, llicència
# T-M07-42 (110, P-710): qui no és soci actiu, només amb un pagament d'aquests tipus en el termini.
MONTHS = "website.client_exception_months"
RECENT_KINDS = frozenset({"enrolment", "licence"})  # activitat o curs, i llicència
ADDED = "website.client_exception_added"
ACTOR = audit.system("website.client_exception")


def enabled() -> bool:
    return bool(business_settings.get(SWITCH))


def _hash(email: str, key: str | None = None) -> str:
    key = (key or settings.SECRET_KEY).encode()
    return hmac.new(key, email.strip().lower().encode(), hashlib.sha256).hexdigest()


@transaction.atomic
def object_to(email: str, *, notify: bool = False) -> None:
    """La persona diu que no (casella en donar les dades o baixa): no es tornarà a donar d'alta
    per aquesta via, i la subscripció d'aquesta adreça s'acaba, també la que tenia el consentiment
    (P-1076 A, decisió 130). Val encara que els interruptors siguin apagats. El consentiment de la
    00 no es toca: l'adreça la pot haver escrit una altra persona (`object_to_person`). Per això un
    formulari públic hi posa `notify`: qui s'hi havia subscrit rep un correu (P-1230 B, 131)."""
    if email and email.strip():
        objection, created = ClientObjection.objects.get_or_create(email_hash=_hash(email))
        if not created:  # la data és la de l'últim «no» (`objected_since`)
            ClientObjection.objects.filter(pk=objection.pk).update(at=timezone.now())
        from .newsletter import forget, notify_stopped  # el butlletí importa aquest mòdul

        rows = NewsletterSubscription.objects.select_for_update()
        for subscription in rows.filter(email=email.strip().lower()):
            if notify:
                notify_stopped(subscription)  # abans de `forget`, que en substitueix el correu
            forget(subscription)


FIELD = "no_activity_info"


def objection_field() -> forms.BooleanField:
    """La casella per dir que no en donar les dades (T-M07-36), igual a tots els formularis del 02
    i del 06. Surt sempre, també amb l'interruptor apagat, perquè el «no» valgui quan s'encengui."""
    return forms.BooleanField(
        label=gettext_lazy("No vull rebre informació d'activitats del C.R.I.S."), required=False,
        help_text=gettext_lazy("Marca-la si no vols que el club t'enviï informació de les seves "
                               "activitats. Si reps el butlletí, també el deixaràs de rebre."),
    )  # fmt: skip


@transaction.atomic
def object_to_person(person, *, request=None) -> None:
    """La casella amb la sessió oberta: com `object_to`, amb tots els correus de la persona
    (`_emails`), i, com la baixa des del seu compte, retira el consentiment del butlletí."""
    from .newsletter import unsubscribe_member

    for email in _emails(person):
        object_to(email)
    for account in person.accounts.filter(kind="personal"):
        unsubscribe_member(account, request=request)


def objected_since(person, since, *, emails=None) -> bool:
    """Un «no» d'algun correu de la persona (o només d'`emails`) després de `since`: aprovar una
    alta no reactiva el butlletí de qui se n'ha donat de baixa després de sol·licitar-la
    (propietari, 17/12/2026)."""
    hashes = set().union(*map(_hashes, emails or _emails(person)))
    return ClientObjection.objects.filter(email_hash__in=hashes, at__gt=since).exists()


def _hashes(email: str) -> set[str]:
    """També amb les claus anteriors (`SECRET_KEY_FALLBACKS`): canviar-la no esborra un «no»."""
    keys = [settings.SECRET_KEY, *getattr(settings, "SECRET_KEY_FALLBACKS", [])]
    return {_hash(email, key) for key in keys}


def _said_no(emails) -> set[str]:
    """Les empremtes amb un «no» d'entre totes les d'aquests correus, en una sola consulta."""
    hashes = set().union(*map(_hashes, emails))
    return set(
        ClientObjection.objects.filter(email_hash__in=hashes).values_list("email_hash", flat=True)
    )


def objected(email: str) -> bool:
    return bool(_said_no([email]))


def _emails(person, *, sendable: bool = False) -> list[str]:
    """El correu de contacte i els d'entrada dels comptes personals; el primer és el de l'alta.
    `sendable`: només els comptes actius (correu verificat), com `newsletter._member_person`; per
    buscar un «no», tots. Llegeix `person.accounts.all()`: amb `prefetch_related`, cap consulta."""
    from apps.accounts.models import Account

    logins = [
        a.login
        for a in person.accounts.all()
        if a.kind == Account.Kind.PERSONAL and (not sendable or a.status == Account.Status.ACTIVE)
    ]
    emails = [e.strip().lower() for e in (person.contact_email, *logins) if e and e.strip()]
    return list(dict.fromkeys(emails))


def current_emails(now=None) -> set[str]:
    """Els correus que ara poden rebre el butlletí per l'excepció de client (T-M07-42): els dels
    socis actius i els de qui té un pagament de `RECENT_KINDS` dins el termini. Una persona amb un
    «no» en qualsevol dels seus correus, cap (també si el «no» és d'un correu sense alta)."""
    from apps.core.models import Person
    from apps.members import services as members

    since = months_after(now or timezone.now(), -business_settings.get(MONTHS))
    ids = members.active_member_person_ids() | charges.payers_since(RECENT_KINDS, since)
    persons = Person.objects.filter(pk__in=ids, status=Person.Status.ACTIVE)
    persons = list(persons.prefetch_related("accounts"))  # un nombre fix de consultes
    said_no = _said_no(e for person in persons for e in _emails(person))
    found = set()
    for person in persons:
        if not any(_hashes(e) & said_no for e in _emails(person)):
            found.update(_emails(person, sendable=True))
    return found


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
    # L'alta, només amb el correu de contacte o el d'un compte actiu (verificat; T-M07-42).
    sendable = _emails(charge.person, sendable=True)
    if not sendable or sendable[0].endswith("@" + ANONYMOUS_EMAIL_DOMAIN):
        return None
    # Un «no» o una subscripció amb qualsevol correu de la persona val per a tots.
    if _said_no(emails):
        return None
    if NewsletterSubscription.objects.select_for_update().filter(email__in=emails).exists():
        return None
    email = sendable[0]
    now = timezone.now()
    subscription = NewsletterSubscription.objects.create(
        email=email, status=NewsletterSubscription.Status.CONFIRMED,
        basis=NewsletterSubscription.Basis.CLIENT, token=secrets.token_urlsafe(32),
        requested_at=now, confirmed_at=now,
    )  # fmt: skip
    NewsletterEvent.objects.create(subscription=subscription, kind=NewsletterEvent.Kind.CLIENT)
    audit.record(ADDED, actor=ACTOR, target=subscription, details={"charge": charge.pk})
    return subscription
