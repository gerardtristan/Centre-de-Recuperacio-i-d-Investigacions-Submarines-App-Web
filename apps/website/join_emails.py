"""Benvinguda i seguiment per fer-se soci (T-M07-35; decisió 108, C.4; T-M07-43, decisió 110).

- `on_email_verified`: qui confirma el correu d'un compte personal nou i no és soci rep un sol
  correu de benvinguda, informatiu del compte: què pot fer a la plataforma i l'enllaç a «Fer-se
  soci», sense ofertes ni preus (110, P-770 provisional, que substitueix «amb què guanya si es fa
  soci» de la 108). Text editable (`texts-members.benvinguda-compte`, T-M00-08).
- `send_followups` (cada dia): un sol correu de seguiment, passats `website.join_followup_days`
  dies de la subscripció, i només als subscrits al butlletí (consentiment, no l'excepció de
  client) amb compte personal actiu que no són socis. Porta la baixa d'un clic (108, C.5). Un
  esdeveniment `followup` de la subscripció fa que no es repeteixi.

Tot darrere de `website.join_emails_enabled`, apagat: és el que veurà una persona real i la
benvinguda a qui no s'ha subscrit pot ser una comunicació comercial (LSSI, art. 21; P-770). Fins
que la gestoria no confirmi la resposta provisional de la 110, no s'encén.
"""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.core import business_settings, mail
from apps.members import services as members

from . import newsletter
from .models import NewsletterEvent, NewsletterSubscription

ENABLED = "website.join_emails_enabled"
FOLLOWUP_DAYS = "website.join_followup_days"
WELCOME = "benvinguda-compte"
FOLLOWUP = "seguiment-fer-se-soci"


def _join_url() -> str:
    return settings.PUBLIC_SITE_URL + reverse("members:join")


def on_email_verified(sender, *, account, request=None, **kwargs):
    from apps.accounts.models import Account

    if not business_settings.get(ENABLED) or account.kind != Account.Kind.PERSONAL:
        return
    if members.has_membership(account.person):
        return
    mail.queue_email(
        WELCOME, to=account.login, person=account.person, context={"join_url": _join_url()}
    )


def send_followups(*, now=None) -> int:
    """Torna quants seguiments ha posat a la cua."""
    days = business_settings.get(FOLLOWUP_DAYS)
    if not business_settings.get(ENABLED) or not days:
        return 0
    now = now or timezone.now()
    due = (
        NewsletterSubscription.objects.filter(
            status=NewsletterSubscription.Status.CONFIRMED,
            basis=NewsletterSubscription.Basis.CONSENT,
            confirmed_at__lte=now - timedelta(days=days),
        )
        .exclude(events__kind=NewsletterEvent.Kind.FOLLOWUP)
        .order_by("pk")
    )
    sent = 0
    for subscription in due:
        person = newsletter._member_person(subscription.email)
        if person is None or members.has_membership(person):
            continue
        with transaction.atomic():
            mail.queue_email(
                FOLLOWUP,
                to=subscription.email,
                person=person,
                context={
                    "join_url": _join_url(),
                    "unsubscribe_url": newsletter.unsubscribe_url(subscription),
                },
                headers=newsletter.unsubscribe_headers(subscription),
            )
            NewsletterEvent.objects.create(
                subscription=subscription, kind=NewsletterEvent.Kind.FOLLOWUP
            )
        sent += 1
    return sent
