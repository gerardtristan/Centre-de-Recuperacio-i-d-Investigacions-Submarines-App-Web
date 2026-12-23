"""Esdeveniments entre mòduls (decisió 049; T-M05b-21).

- `emit(name, payload)` escriu l'esdeveniment i la feina de la cua que el lliura **dins la
  transacció de qui crida**: si el canvi es desfà, l'esdeveniment tampoc no existeix.
- Els mòduls s'hi subscriuen (`subscribe("charge.paid", handler)`, des del seu `ready()`); qui
  l'emet no els coneix.
- La cua (`core.deliver_event`) el lliura com a mínim una vegada i amb reintents. Cada lliurament
  fet deixa una fila única per (esdeveniment, subscriptor), a la mateixa transacció que la feina
  del subscriptor: si arriba dues vegades, el segon no fa res.
- Cada emissió i cada lliurament (fet, fallit o repetit) queden al registre d'activitat.
- Amb els reintents exhaurits, un correu a l'administrador (`alert_failed`; P-245 B, decisió 131).

Només els esdeveniments aprovats: `charge.paid` (049), els de la llicència del 06 (052, 054;
RN-M06-17) i les cancel·lacions del 02 (060, RN-M02-36). Un altre s'ha d'aprovar abans (049,
conseqüències).
"""

from collections.abc import Callable
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from . import audit, business_settings, mail
from .models import AuditEntry, Event, EventDelivery, Setting

CHARGE_PAID = "charge.paid"
# RN-M06-17: els emet el 06 (T-M06-15) i els llegeix la còpia del 01 (T-M01-31).
LICENCE_ISSUED = "licence.issued"
LICENCE_RENEWED = "licence.renewed"
LICENCE_EXPIRED = "licence.expired"
LICENCE_CANCELLED = "licence.cancelled"
# RN-M02-36 (addenda de la 060): els emet el 02 (T-M02-35) en lloc dels senyals de M02-8.
ENROLMENT_CANCELLED = "enrolment.cancelled"
ACTIVITY_CANCELLED = "activity.cancelled"
APPROVED = frozenset(
    {
        CHARGE_PAID,
        LICENCE_ISSUED,
        LICENCE_RENEWED,
        LICENCE_EXPIRED,
        LICENCE_CANCELLED,
        ENROLMENT_CANCELLED,
        ACTIVITY_CANCELLED,
    }
)

EMITTED = "events.emitted"
DELIVERED = "events.delivered"
REPEATED = "events.delivery_repeated"
FAILED = "events.delivery_failed"
ALERTED = "events.failure_alerted"

ACTOR = audit.system("events")
# Reintents espaiats durant unes 24 hores; després, la feina queda fallida i s'avisa (P-245 B).
MAX_ATTEMPTS = 8
ALERT_DAYS = "core.event_alert_days"
ALERT_TEMPLATE = "avis-tasca-interna-fallida"

_subscribers: dict[str, dict[str, Callable[[Event], None]]] = {}


class DeliveryFailed(Exception):
    """Algun subscriptor ha fallat (`args` en porta els noms): la cua torna a provar
    l'esdeveniment sencer, i els que ja s'havien lliurat no es tornen a executar."""


def _check(name: str) -> None:
    if name not in APPROVED:
        raise ValueError(f"Esdeveniment no aprovat: {name}")


def subscribe(name: str, handler: Callable[[Event], None]) -> None:
    """El subscriptor s'identifica pel nom complet de la funció, que és el que queda a la fila
    del lliurament: si es canvia de nom, rep de nou els esdeveniments que encara es lliurin."""
    _check(name)
    _subscribers.setdefault(name, {})[f"{handler.__module__}.{handler.__qualname__}"] = handler


def emit(name: str, payload: dict) -> Event:
    _check(name)
    from .tasks import deliver_event  # `tasks` importa aquest mòdul

    event = Event.objects.create(name=name, payload=payload)
    audit.record(EMITTED, actor=ACTOR, target=event, details={"event": name})
    deliver_event.defer(event_id=event.pk)
    return event


def deliver(event_id: int) -> None:
    """El cos de la feina de la cua. Lliura l'esdeveniment a cada subscriptor; si algun falla,
    acaba amb `DeliveryFailed` perquè la cua ho torni a provar."""
    name = Event.objects.values_list("name", flat=True).get(pk=event_id)
    failed = [
        key
        for key, handler in list(_subscribers.get(name, {}).items())
        if not _deliver_one(event_id, key, handler)
    ]
    if failed:
        raise DeliveryFailed(*failed)


def alert_failed(event_id: int, subscribers) -> None:
    """P-245 B (decisió 131): la cua ja no ho tornarà a provar. Un sol correu a `EMAIL_ALERT_TO`
    amb els subscriptors que han fallat, com a màxim un cada `ALERT_DAYS` dies per a cadascun: el
    que ja s'ha avisat ho diu el registre d'activitat. Cap dada de l'esdeveniment ni de l'error.
    El correu va per la seva cua: si no surt, no torna a passar per aquí."""
    with transaction.atomic():
        # El pany: si dos esdeveniments fallen alhora, un sol correu.
        Setting.objects.select_for_update().get(key=ALERT_DAYS)
        days = business_settings.get(ALERT_DAYS)
        alerted = AuditEntry.objects.filter(
            action=ALERTED, created_at__gt=timezone.now() - timedelta(days=days)
        ).values_list("details__subscriber", flat=True)
        pending = sorted(set(subscribers) - set(alerted))
        if not pending:
            return
        event = Event.objects.get(pk=event_id)
        recipients = settings.EMAIL_ALERT_TO
        for key in pending:
            details = {"subscriber": key, "recipients": len(recipients)}
            audit.record(ALERTED, actor=ACTOR, target=event, details=details)
        log = f"{reverse('administration:audit_log')}?action={FAILED}"
        context = {"subscribers": pending, "days": days, "link": settings.PUBLIC_SITE_URL + log}
        for address in recipients:
            mail.queue_email(ALERT_TEMPLATE, to=address, context=context)


def _deliver_one(event_id: int, key: str, handler) -> bool:
    try:
        with transaction.atomic():
            # El pany: dos lliuraments alhora del mateix esdeveniment van un darrere l'altre.
            event = Event.objects.select_for_update().get(pk=event_id)
            if EventDelivery.objects.filter(event=event, subscriber=key).exists():
                audit.record(REPEATED, actor=ACTOR, target=event, details={"subscriber": key})
                return True
            handler(event)
            EventDelivery.objects.create(event=event, subscriber=key)
            audit.record(DELIVERED, actor=ACTOR, target=event, details={"subscriber": key})
            return True
    except Exception as error:
        # Només el tipus d'error: el missatge podria portar dades d'una persona. També al motiu,
        # que és el que ensenya la pantalla del registre, on porta el correu d'`alert_failed`.
        kind = type(error).__name__
        audit.record(
            FAILED,
            actor=ACTOR,
            target=Event.objects.get(pk=event_id),
            details={"subscriber": key, "error": kind},
            reason=f"{key}: {kind}",
        )
        return False
