"""Butlletí: subscripció amb doble confirmació, consentiment i baixa (T-M07-13; P-M07-E;
RN-M07-06 i 08; CA-M07-06, 07, 09 i 10). Tot darrere de `website.newsletter_enabled` (apagat;
no s'encén a producció sense la P-42).

- `subscribe`: la mateixa resposta per a tothom (ho fa la vista). Un correu ja confirmat no canvia
  ni rep res; un de pendent amb l'enllaç vigent el conserva, i amb l'enllaç caducat en rep un de
  nou; un de nou (també el d'una baixa anterior, que ja no guarda el correu: `forget`) és una fila
  nova pendent.
- `confirm`: d'un sol ús en efecte (obrir-lo dues vegades deixa una sola subscripció confirmada);
  passades `website.newsletter_confirm_hours`, no subscriu.
- `unsubscribe`: immediata, sense sessió, i tornar-la a fer no canvia res. En queda només la
  traça (M07-12, T-M07-15): el correu se substitueix (`forget`). Des del botó de la pàgina o
  des del programa de correu (baixa d'un clic, `unsubscribe_headers`; T-M07-33). Només toca el
  butlletí: els correus de servei no en depenen.
- `send_confirmation`: el correu de confirmació (T-M07-13b), sempre a la cua, amb l'enllaç i
  res més; la vista hi aplica abans el límit per destinatari.
- `request_from_join`: el mateix des de l'aprovació d'una alta (P-994, T-DX-264).
"""

import hashlib
import secrets
from collections import defaultdict
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, F, Max, OuterRef, Q
from django.db.models.functions import Lower
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings, consents, listing, mail
from apps.core.models import Consent, OutgoingEmail, Person
from apps.core.permissions import has_perm
from apps.core.persons import ANONYMOUS_EMAIL_DOMAIN
from apps.members.models import MemberRequest
from apps.members.roster import to_csv

from . import clients
from .models import (
    Newsletter,
    NewsletterDelivery,
    NewsletterEvent,
    NewsletterNoticeDismissal,
    NewsletterSubscription,
)

ENABLED = "website.newsletter_enabled"
CONFIRM_HOURS = "website.newsletter_confirm_hours"
TEXT_KIND = "newsletter"
CONFIRMATION_TEMPLATE = "confirmacio-butlleti"
Status = NewsletterSubscription.Status
Kind = NewsletterEvent.Kind


def normalise(email: str) -> str:
    return email.strip().lower()


@transaction.atomic
def subscribe(email: str, *, legal_text, now=None) -> tuple[NewsletterSubscription, bool]:
    """Torna la subscripció i si cal enviar-li la confirmació (CA-M07-06)."""
    now = now or timezone.now()
    subscription = (
        NewsletterSubscription.objects.select_for_update().filter(email=normalise(email)).first()
    )
    # El correu de confirmació (T-M07-13b) va sempre a la cua (`mail.queue_email`), mai en línia:
    # el temps de resposta no ha de dir si el correu ja hi era (RN-M07-08).
    # Una alta per l'excepció de client (T-M07-36) no és un consentiment: passa a la doble
    # confirmació com qualsevol altra.
    if (
        subscription is not None
        and subscription.status == Status.CONFIRMED
        and subscription.basis == NewsletterSubscription.Basis.CONSENT
    ):
        return subscription, False
    # Una petició nova no invalida l'enllaç pendent que encara val: si no, un tercer el podria
    # anul·lar a cada petició encara que el límit per destinatari no deixi enviar-ne cap altre.
    keep = (
        subscription is not None
        and subscription.status == Status.PENDING
        and now <= subscription.requested_at + timedelta(hours=business_settings.get(CONFIRM_HOURS))
    )
    subscription = subscription or NewsletterSubscription(email=normalise(email))
    subscription.status, subscription.legal_text = Status.PENDING, legal_text
    subscription.basis = NewsletterSubscription.Basis.CONSENT
    if not keep:
        subscription.token, subscription.requested_at = secrets.token_urlsafe(32), now
    subscription.save()
    NewsletterEvent.objects.create(subscription=subscription, kind=Kind.REQUESTED)
    return subscription, True


def send_confirmation(subscription: NewsletterSubscription) -> None:
    """Posa a la cua el correu de confirmació: només l'enllaç (amb el testimoni) i la caducitat."""
    link = settings.PUBLIC_SITE_URL + reverse(
        "website:newsletter_confirm", args=[subscription.token]
    )
    hours = business_settings.get(CONFIRM_HOURS)
    mail.queue_email(
        CONFIRMATION_TEMPLATE, to=subscription.email, context={"link": link, "hours": hours}
    )


def request_from_join(person, *, legal_text, since) -> NewsletterSubscription | None:
    """P-994 (decisió 120, opció A, provisional): l'alta aprovada amb el butlletí acceptat demana
    la doble confirmació al correu de contacte, com la web (`subscribe` i `send_confirmation`),
    amb la versió que la persona va acceptar (`since`, quan la va acceptar). Amb
    `website.newsletter_enabled` apagat no fa res. Un enllaç pendent que encara val no se'n torna
    a enviar; una baixa anterior a l'acceptació torna a demanar confirmació (`forget`), i una de
    posterior guanya: no fa res (propietari, 17/12/2026, punt 3)."""
    if not business_settings.get(ENABLED) or clients.objected_since(person, since):
        return None
    email = person.contact_email
    pending = (
        NewsletterSubscription.objects.filter(email=normalise(email), status=Status.PENDING)
        .values_list("token", flat=True)
        .first()
    )
    subscription, needs = subscribe(email, legal_text=legal_text)
    if needs and subscription.token != pending:  # `subscribe` conserva el testimoni vigent
        send_confirmation(subscription)
    return subscription


def _by_token(token: str):
    return NewsletterSubscription.objects.select_for_update().filter(token=token).first()


@transaction.atomic
def confirm(token: str, *, now=None) -> NewsletterSubscription | None:
    """La subscripció confirmada, o `None` si l'enllaç no val (no existeix, ha caducat o és d'una
    baixa)."""
    now = now or timezone.now()
    subscription = _by_token(token)
    if subscription is None or subscription.status == Status.UNSUBSCRIBED:
        return None
    if subscription.status == Status.CONFIRMED:
        return subscription
    hours = business_settings.get(CONFIRM_HOURS)
    if now > subscription.requested_at + timedelta(hours=hours):
        return None
    subscription.status, subscription.confirmed_at = Status.CONFIRMED, now
    subscription.save(update_fields=["status", "confirmed_at"])
    NewsletterEvent.objects.create(
        subscription=subscription, kind=Kind.CONFIRMED, legal_text=subscription.legal_text
    )
    # P-492 i P-631: si l'adreça és la d'entrada d'un compte personal, el consentiment de la 00
    # queda donat en prémer el botó, no abans.
    # La versió que va acceptar en subscriure's, no la vigent en confirmar (revisió de la 13c).
    if (person := _member_person(subscription.email)) is not None:
        consents.grant_accepted(person, subscription.legal_text, channel=Consent.Channel.WEB)
    return subscription


@transaction.atomic
def unsubscribe(token: str, *, now=None) -> None:
    """Immediata; sense resposta diferent si l'enllaç no existeix (RN-M07-08)."""
    subscription = _by_token(token)
    if subscription is not None:
        person, email = _member_person(subscription.email), subscription.email
        forget(subscription, now=now)
        clients.object_to(email)  # T-M07-36: una baixa també és dir que no (després de `forget`)
        if person is not None:
            if subscription.basis == subscription.Basis.CONSENT:
                consents.withdraw(person, TEXT_KIND, channel=Consent.Channel.WEB)
            # T-M07-34: la baixa en substitueix el correu; sense això l'avís tornaria a sortir
            # (també a qui rebia el butlletí com a client, T-M07-36).
            for account in person.accounts.filter(kind="personal"):
                dismiss_member_notice(account)


# --- Baixa d'un clic i pàgina de baixa (T-M07-33; 108, C.5; P-622 B, P-428) -------------------
ALTERNATIVES = "website.newsletter_alternatives"
UNSUBSCRIBE_LINK_TEMPLATE = "enllac-baixa-butlleti"


def unsubscribe_url(subscription: NewsletterSubscription) -> str:
    path = reverse("website:newsletter_unsubscribe", args=[subscription.token])
    return settings.PUBLIC_SITE_URL + path


def unsubscribe_headers(subscription: NewsletterSubscription) -> dict:
    """RFC 2369 i 8058: el programa de correu fa un POST a l'enllaç i la baixa és immediata. Sense
    `mailto:`: cap bústia no processa baixes per correu, i l'HTTPS és el que demana l'RFC 8058."""
    return {
        "List-Unsubscribe": f"<{unsubscribe_url(subscription)}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }


def alternatives() -> list[str]:
    """Les alternatives de la pàgina de baixa (P-428): una per línia de l'ajust."""
    return [
        line.strip() for line in business_settings.get(ALTERNATIVES).splitlines() if line.strip()
    ]


def known_token(token: str) -> bool:
    return NewsletterSubscription.objects.filter(token=token).exists()


@transaction.atomic
def set_preference(token: str, choice: str) -> None:
    """Desa l'alternativa triada. Una baixa o un enllaç desconegut no canvien res (la pàgina diu
    el mateix: RN-M07-08)."""
    subscription = _by_token(token)
    if subscription is None or subscription.status == Status.UNSUBSCRIBED:
        return
    if choice not in alternatives() or subscription.preference == choice:
        return
    subscription.preference = choice
    subscription.save(update_fields=["preference"])
    NewsletterEvent.objects.create(subscription=subscription, kind=Kind.PREFERENCE)


def active_subscription(email: str) -> NewsletterSubscription | None:
    return (
        NewsletterSubscription.objects.filter(email=normalise(email))
        .exclude(status=Status.UNSUBSCRIBED)
        .first()
    )


def send_unsubscribe_link(subscription: NewsletterSubscription) -> None:
    """Enllaç no vàlid: l'enllaç de baixa a l'adreça escrita, si rep el butlletí. La vista hi
    aplica abans els límits i respon igual tant si s'envia com si no."""
    mail.queue_email(
        UNSUBSCRIBE_LINK_TEMPLATE,
        to=subscription.email,
        context={"link": unsubscribe_url(subscription)},
    )


STOPPED_TEMPLATE = "butlleti-aturat"


def notify_stopped(subscription: NewsletterSubscription) -> None:
    """P-1230 B (decisió 131): algú ha marcat «No vull rebre informació d'activitats» amb aquesta
    adreça en un formulari públic, i podria no ser qui la fa servir. Només a qui s'hi havia
    subscrit, i una sola vegada: després ja no hi ha subscripció. L'enllaç és el del formulari del
    butlletí: no guarda cap adreça de qui ha dit que no, i obrir-lo no subscriu ningú."""
    if (
        subscription.status == Status.CONFIRMED
        and subscription.basis == NewsletterSubscription.Basis.CONSENT
        and business_settings.get(ENABLED)
    ):
        link = settings.PUBLIC_SITE_URL + reverse("website:newsletter")
        mail.queue_email(STOPPED_TEMPLATE, to=subscription.email, context={"link": link})


def forget(subscription: NewsletterSubscription, *, now=None) -> None:
    """La baixa, de la persona o de l'esborrat RGPD (T-M07-15): en queda només la traça (M07-12):
    l'estat, la versió del text, les dates i els esdeveniments; el correu se substitueix."""
    if subscription.status != Status.UNSUBSCRIBED:
        subscription.status = Status.UNSUBSCRIBED
        subscription.unsubscribed_at = now or timezone.now()
        NewsletterEvent.objects.create(subscription=subscription, kind=Kind.UNSUBSCRIBED)
    subscription.email = f"baixa-{subscription.pk}@{ANONYMOUS_EMAIL_DOMAIN}"
    subscription.save(update_fields=["status", "unsubscribed_at", "email"])


# --- Des de l'àrea del soci (T-M07-13; P-492, opció A; P-631) --------------------------------
# La fila és la del 07, amb el correu d'entrada del compte personal (verificat, únic; P-630).
# Subscriure's és immediat (`subscribe_verified`; 108, C.2, substitueix la P-631). La baixa retira
# el consentiment.


def _member_person(email: str):
    """La persona del compte personal actiu (correu verificat) que entra amb aquest correu. Un
    compte pendent o desactivat no compta: si no, qui creés un compte amb el correu d'una altra
    persona s'emportaria el seu consentiment."""
    from apps.accounts.models import Account

    account = (
        Account.objects.filter(
            kind=Account.Kind.PERSONAL, status=Account.Status.ACTIVE, login__iexact=email
        )
        .select_related("person")
        .first()
    )
    if account is None or account.person.status != account.person.Status.ACTIVE:
        return None
    return account.person


def member_subscription(account) -> NewsletterSubscription | None:
    return NewsletterSubscription.objects.filter(email=normalise(account.login)).first()


@transaction.atomic
def unsubscribe_member(account, *, request=None) -> None:
    clients.object_to(account.login)  # atura la subscripció i desa el «no» (T-M07-36, P-1076)
    consents.withdraw(account.person, TEXT_KIND, channel=Consent.Channel.WEB, by=account,
                      request=request)  # fmt: skip
    dismiss_member_notice(account)  # T-M07-34: qui es dona de baixa no torna a veure l'avís


ACTION_MOVED = "website.newsletter_moved"


@transaction.atomic
def follow_login(account, old_email: str, *, request=None) -> None:
    """ENC-040 (b): la persona ha canviat i verificat el correu d'entrada, i la seva subscripció
    hi va (P-630 A): si es quedés a l'adreça antiga, ni el perfil ni l'àrea del soci no l'aturarien
    (CA-17.3). És la mateixa fila: els enllaços de baixa ja enviats continuen valent.

    Només amb el consentiment donat per la persona: una altra podria haver subscrit la bústia
    antiga. Una alta de client no és cap consentiment i no es mou. Si l'adreça nova ha dit que no
    després d'aquell consentiment, val el «no» (122, punt 2); si ja hi té una subscripció
    confirmada, en queda una de sola."""
    consent = (
        account.person.consents.filter(legal_text__kind=TEXT_KIND)
        .order_by("-created_at", "-id")
        .first()
    )
    if consent is None or consent.action != Consent.Action.GRANTED:
        return
    rows = NewsletterSubscription.objects.select_for_update()
    confirmed = {"status": Status.CONFIRMED, "basis": NewsletterSubscription.Basis.CONSENT}
    moving = rows.filter(email=normalise(old_email), **confirmed).first()
    if moving is None:
        return
    new_email = normalise(account.login)
    there = rows.filter(email=new_email)
    if there.filter(**confirmed).exists() or clients.objected_since(
        account.person, consent.created_at, emails=[new_email]
    ):
        forget(moving)
        return
    if (other := there.first()) is not None:  # pendent o de client: mana el consentiment
        forget(other)
    moving.email = new_email
    moving.save(update_fields=["email"])
    audit.record(ACTION_MOVED, actor=account, target=moving, request=request)


def show_member_notice(account) -> bool:
    """T-M07-34 (decisió 108, C.6): l'avís discret per subscriure's surt a un compte personal que
    no té cap subscripció amb el seu correu d'entrada (P-630 A) i no l'ha tancat, només amb el
    butlletí encès i el text publicat. Qui ja l'ha demanat, hi està o se n'ha donat de baixa no el
    veu: no s'insisteix a qui ha dit que no."""
    from apps.accounts.models import Account

    if getattr(account, "kind", None) != Account.Kind.PERSONAL or not business_settings.get(
        ENABLED
    ):
        return False
    if consents.current_text(TEXT_KIND) is None:
        return False
    if NewsletterNoticeDismissal.objects.filter(account=account).exists():
        return False
    return member_subscription(account) is None


def dismiss_member_notice(account) -> None:
    """Es recorda per compte (una fila), no amb una galeta."""
    NewsletterNoticeDismissal.objects.get_or_create(account=account)


# --- Casella en crear el compte i a «Fer-se soci» (T-M07-32; 108, C.2; RN-M07-06) -------------
SUBSCRIBED_VERIFIED = "website.newsletter_subscribed"


@transaction.atomic
def subscribe_verified(account, *, source: str, request=None, now=None):
    """Subscriu al moment, sense doble confirmació, amb el correu d'entrada del compte personal
    (verificat; P-630 A) i la versió del text que la persona va acceptar (el seu consentiment de
    la 00). Només amb `website.newsletter_enabled` encès, un compte personal actiu i el
    consentiment donat; si no, no fa res i torna `None`. Un correu ja confirmat no canvia."""
    from apps.accounts.models import Account

    if not business_settings.get(ENABLED):
        return None
    if account.kind != Account.Kind.PERSONAL or account.status != Account.Status.ACTIVE:
        return None
    text = consents.granted_text(account.person, TEXT_KIND)
    if text is None:
        return None
    now = now or timezone.now()
    email = normalise(account.login)
    subscription = NewsletterSubscription.objects.select_for_update().filter(email=email).first()
    consent = NewsletterSubscription.Basis.CONSENT
    was_client = subscription is not None and subscription.status == Status.CONFIRMED
    if was_client and subscription.basis == consent:
        return subscription
    subscription = subscription or NewsletterSubscription(email=email)
    # Una alta de client (T-M07-36) passa a consentiment: ja no depèn de l'excepció, i conserva
    # el testimoni perquè els enllaços de baixa dels butlletins ja enviats continuïn valent.
    subscription.status, subscription.legal_text = Status.CONFIRMED, text
    subscription.basis = consent
    if not was_client:
        subscription.token = secrets.token_urlsafe(32)  # l'enllaç de baixa de cada butlletí
    subscription.requested_at = subscription.confirmed_at = now
    subscription.save()
    NewsletterEvent.objects.create(subscription=subscription, kind=Kind.CONFIRMED, legal_text=text)
    audit.record(
        SUBSCRIBED_VERIFIED,
        actor=account,
        target=account.person,
        details={"source": source, "version": text.version},
        request=request,
    )
    return subscription


def on_email_verified(sender, *, account, request=None, **kwargs):
    """Compte nou que confirma el correu: si en crear-lo va marcar la casella (consentiment de la
    00), queda subscrit ara (108, C.2)."""
    subscribe_verified(account, source="signup", request=request)


def recipients():
    """Els únics que reben un butlletí (RN-M07-06): els confirmats. Els de l'excepció de client
    (T-M07-36), només amb `website.client_exception_enabled` encès i, en el moment d'enviar, si
    encara hi entren (socis actius o un pagament dins el termini: `clients.current_emails`,
    T-M07-42)."""
    found = NewsletterSubscription.objects.filter(status=Status.CONFIRMED)
    client = Q(basis=NewsletterSubscription.Basis.CLIENT)
    if not clients.enabled():
        return found.exclude(client)
    return found.exclude(client & ~Q(email__in=clients.current_emails()))


# --- Redactar i enviar (T-M07-14; P-M07-F, RN-M07-06 i 14; CA-M07-08) --------------------------
# WP6 al servei; WP6 veu el nombre de destinataris i els recomptes, mai cap correu (WP7). Tot
# darrere de `website.newsletter_enabled`: apagat, «no trobat».

PERMISSION = "website.newsletter"  # WP6
TEMPLATE = "butlleti"  # `core.mail.TEMPLATE_PRIORITIES`, prioritat de butlletí (T-M07-14b)
ACTION_SENT = "website.newsletter_sent"
# Tècnic, no de negoci: quants correus posa a la cua cada tasca. La cua i el límit diari (T-M00-06)
# decideixen quan surten.
BATCH_SIZE = 50


SUBSCRIBERS = "website.subscribers"  # WP7
ACTION_EXPORTED = "website.subscribers_exported"


def subscribers(actor, data=None):
    """WP7 (ENC-030 i 139): qui rep el butlletí ara o, amb el filtre «Pendent de confirmar», qui
    l'ha demanat i encara no el rep; mai barrejats. Una baixa no hi surt: ja no té correu
    (`forget`). `data`: els filtres vàlids de la barra. `date`: la de confirmació o, si és pendent,
    la de la petició."""
    if not business_settings.get(ENABLED) or not has_perm(actor, SUBSCRIBERS):
        raise Http404
    data = data or {}
    if data.get("estat") == Status.PENDING:
        rows = NewsletterSubscription.objects.filter(status=Status.PENDING)
        rows = rows.annotate(date=F("requested_at"))
    else:
        rows = recipients().annotate(date=F("confirmed_at"))
    rows = rows.filter(listing.between(data, "date__date"))
    if text := data.get("q"):
        rows = rows.filter(listing.matches(text, "email"))
    return rows.order_by("email")


def export_subscribers(*, actor, data=None, request=None) -> bytes:
    """El CSV de les files filtrades, protegit contra fórmules: només el correu i la preferència,
    que és el que cal per enviar el butlletí. Mai l'enllaç de baixa. Només confirmats, encara que
    `data` demani els pendents: un correu sense confirmar no ha consentit res (P-1287). Queda al
    registre amb els filtres, sense cap correu ni el text buscat (RN-M07-14)."""
    data = {**(data or {}), "estat": ""}
    rows = list(subscribers(actor, data).values_list("email", "preference"))
    content = to_csv([_("Correu"), _("Preferència")], rows)
    filters = {
        "search": bool(data.get("q")),
        "from": str(data.get("des_de") or ""),
        "to": str(data.get("fins_a") or ""),
    }
    audit.record(
        ACTION_EXPORTED, actor=actor, request=request,
        details={
            "rows": len(rows), "sha256": hashlib.sha256(content).hexdigest(), "filters": filters,
        },
    )  # fmt: skip
    return content


def receives_newsletter(email: str) -> bool:
    """Si aquest correu rep ara el butlletí, per a la fitxa d'una persona (ENC-138 i 139). Només ho
    mira: no crea ni ajunta cap persona (P-492). Amb el butlletí apagat no el rep ningú."""
    return bool(business_settings.get(ENABLED)) and (
        recipients().filter(email=normalise(email)).exists()
    )


def persons_by_email(emails) -> dict[str, Person]:
    """La persona activa que fa servir cada correu, per enllaçar-ne la fitxa (ENC-139), amb una sola
    consulta. Només es mira: no es desa enlloc (P-492). És seu el correu de contacte i el d'entrada
    d'un compte personal actiu, que és verificat. Si també el té algú altre (una família, els avisos
    d'un compte d'administrador o el representant d'un menor), no se sap de qui és i no hi surt."""
    emails = {normalise(email) for email in emails}
    guardian = MemberRequest.objects.filter(
        person=OuterRef("pk"), guardian_email__iexact=OuterRef("contact_email")
    ).exclude(guardian_email="")
    rows = (
        Person.objects.filter(status=Person.Status.ACTIVE)
        .annotate(
            contact=Lower("contact_email"),
            login=F("accounts__login"),
            notices=Lower("accounts__notification_email"),
            verified=Q(accounts__kind="personal", accounts__status="active"),
            of_guardian=Exists(guardian),
        )
        .filter(Q(contact__in=emails) | Q(login__in=emails) | Q(notices__in=emails))
        .select_related("member")
    )
    holders, own = defaultdict(dict), set()
    for person in rows:
        for email, is_own in (
            (person.contact, not person.of_guardian),
            (person.login, person.verified),
            (person.notices, False),
        ):
            holders[email][person.pk] = person
            if is_own:
                own.add((email, person.pk))
    return {
        email: person
        for email in emails
        for pk, person in holders[email].items()
        if len(holders[email]) == 1 and (email, pk) in own
    }


def _require(actor, *, write=True):
    if not business_settings.get(ENABLED) or not has_perm(actor, PERMISSION, write=write):
        raise Http404


def _next_number() -> int:
    return (Newsletter.objects.aggregate(last=Max("number"))["last"] or 0) + 1


def save_draft(*, actor, subject: str, body: str, newsletter: Newsletter | None = None):
    """Crea o canvia un esborrany. Un butlletí enviat no es canvia: es mira amb la fila bloquejada
    i només es desen l'assumpte i el text, perquè un desar simultani amb l'enviament no el torni a
    esborrany."""
    _require(actor)
    subject, body = subject.strip(), body.strip()
    if newsletter is not None:
        with transaction.atomic():
            newsletter = Newsletter.objects.select_for_update().get(pk=newsletter.pk)
            if newsletter.status != Newsletter.Status.DRAFT:
                raise ValidationError(_("Un butlletí enviat no es pot canviar."))
            newsletter.subject, newsletter.body = subject, body
            newsletter.full_clean(exclude=["created_by"])
            newsletter.save(update_fields=["subject", "body"])
        return newsletter
    newsletter = Newsletter(number=_next_number(), created_by=actor, subject=subject, body=body)
    newsletter.full_clean(exclude=["created_by", "number"])
    try:
        with transaction.atomic():
            newsletter.save()
    except IntegrityError:  # dues creacions alhora amb el mateix número: un sol reintent
        newsletter.pk, newsletter.number = None, _next_number()
        with transaction.atomic():
            newsletter.save()
    return newsletter


def drafts():
    """Els butlletins per enviar, per a la llista filtrada i la cua de l'Inici (MAN-91)."""
    return Newsletter.objects.filter(status=Newsletter.Status.DRAFT)


def recipients_count(actor) -> int:
    """El que veu WP6 abans d'enviar: quants, mai qui."""
    _require(actor)
    return recipients().count()


def preference_counts(actor) -> dict[str, int]:
    """P-1073 A i P-1233 B: cada alternativa d'ara i, després, les antigues que algú encara té, amb
    quantes subscripcions les han triades (WP6: mai qui)."""
    _require(actor)
    rows = dict(recipients().values_list("preference").annotate(Count("pk")))
    current = {choice: rows.get(choice, 0) for choice in alternatives()}
    old = sorted(rows.keys() - current.keys() - {""})  # "": sense preferència, el rep sempre
    return current | {choice: rows[choice] for choice in old}


@transaction.atomic
def send(newsletter: Newsletter, *, actor, preferences=None, request=None) -> int:
    """Passa a enviat (una sola vegada), deixa un enviament per a cada subscripció confirmada i
    posa els lots a la cua. Torna quants destinataris té. `preferences` (P-1073 A i P-1233 B): les
    preferències a qui arriba, també les antigues; sense dir-ne res, totes. Qui no n'ha triat cap
    el rep sempre."""
    _require(actor)
    newsletter = Newsletter.objects.select_for_update().get(pk=newsletter.pk)
    if newsletter.status != Newsletter.Status.DRAFT:
        raise ValidationError(_("Aquest butlletí ja s'ha enviat."))
    newsletter.status, newsletter.sent_by = Newsletter.Status.SENT, actor
    newsletter.sent_at = timezone.now()
    offered = list(preference_counts(actor))
    chosen = offered if preferences is None else preferences
    excluded = newsletter.excluded_preferences = [a for a in offered if a not in chosen]
    newsletter.save(update_fields=["status", "sent_by", "sent_at", "excluded_preferences"])
    deliveries = NewsletterDelivery.objects.bulk_create(
        NewsletterDelivery(newsletter=newsletter, subscription=s)
        for s in recipients().exclude(preference__in=excluded)
    )
    if excluded and not deliveries:
        raise ValidationError(_("Amb aquesta tria no l'ha de rebre ningú: no s'ha enviat."))
    details = {"recipients": len(deliveries)}
    if excluded:
        details["excluded_preferences"] = excluded
    audit.record(
        ACTION_SENT, actor=actor, target=newsletter, field="status",
        old=Newsletter.Status.DRAFT, new=newsletter.status, details=details, request=request,
    )  # fmt: skip
    from .tasks import send_newsletter_batch

    ids = [d.pk for d in deliveries]
    for start in range(0, len(ids), BATCH_SIZE):
        send_newsletter_batch.defer(delivery_ids=ids[start : start + BATCH_SIZE])
    return len(deliveries)


def send_batch(delivery_ids: list[int]) -> None:
    """Un lot: un correu per enviament, amb l'enllaç de baixa. Idempotent: un enviament que ja té
    correu o que s'ha saltat no es torna a fer."""
    pending = NewsletterDelivery.objects.filter(
        pk__in=delivery_ids, email__isnull=True, skipped=False
    ).select_related("newsletter", "subscription")
    for delivery in pending:
        with transaction.atomic():
            subscription = delivery.subscription
            if subscription.status != Status.CONFIRMED:
                delivery.skipped = True
                delivery.save(update_fields=["skipped"])
                continue
            delivery.email = mail.queue_email(
                TEMPLATE,
                to=subscription.email,
                context={
                    "subject": delivery.newsletter.subject,
                    "body": delivery.newsletter.body,
                    "unsubscribe_url": unsubscribe_url(subscription),
                },
                headers=unsubscribe_headers(subscription),
            )
            delivery.save(update_fields=["email"])


def counts(newsletter: Newsletter, *, actor) -> dict:
    """CA-M07-08: enviats, fallits i baixes posteriors; només recomptes (WP6)."""
    _require(actor, write=False)  # veure els recomptes no demana poder enviar
    deliveries = newsletter.deliveries
    # De la base de dades: la instància de qui crida pot ser d'abans d'enviar-lo.
    sent_at = Newsletter.objects.values_list("sent_at", flat=True).get(pk=newsletter.pk)
    unsubscribed = (
        NewsletterEvent.objects.filter(
            subscription__deliveries__newsletter=newsletter, kind=Kind.UNSUBSCRIBED, at__gte=sent_at
        )
        if sent_at
        else NewsletterEvent.objects.none()
    )
    return {
        "recipients": deliveries.count(),
        "sent": deliveries.filter(email__status=OutgoingEmail.Status.SENT).count(),
        "failed": deliveries.filter(email__status=OutgoingEmail.Status.FAILED).count(),
        "unsubscribed_after": unsubscribed.count(),
    }
