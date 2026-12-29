"""Invitació per crear el compte personal en aprovar una alta (T-M01-14; decisió 079, A-11;
RN-M01-87, CA-M01-90 i 91; especificació a docs/planning.md#M01-079-invitacio) i, sola, quan
s'apunta algú que no és soci (ENC-140; decisió 134).

- Testimoni aleatori de 256 bits. Només se'n desa l'empremta SHA-256, la caducitat i si s'ha
  fet servir: el testimoni en clar només existeix dins del correu i no surt mai al registre.
- Un sol ús i una de viva per persona: crear-ne una de nova invalida les anteriors.
- Qui la rep (`eligible`): la persona, al seu correu de contacte, si té 14 anys o més i no té
  compte personal. Mai el representant (Q-012). Si ja té compte personal, rep un avís sense
  enllaç (`send_for_approved_join`).
- Qui no és soci (o és de baixa) la rep sola en inscriure'l o en demanar una llicència, amb
  `accounts.invite_new_users` encès (hi neix) i un text propi, editable (`email_texts`). Si
  l'anterior ja ha caducat, una inscripció nova n'envia una altra (P-1288 B, decisió 137); a mà,
  sempre es pot des de la fitxa (`resend`). Ho decideix la cua (`invite_new` només hi posa la
  tasca): així la resposta d'un formulari públic triga igual tant si el correu ja és d'algú com si
  no.
- Un correu que també és d'una altra persona activa no en rep cap: el compte quedaria lligat a la
  persona equivocada (`_email_taken`).
- La campanya de mandats la fa servir al seu correu (`link_for`; P-198 B, decisió 131).
- En fer-la servir es crea el compte personal **actiu** amb el correu de la persona: rebre
  l'enllaç verifica l'adreça (P-M01-A, pas 6). No s'obre cap sessió.
- La pàgina respon igual per a un enllaç desconegut, caducat, ja fet servir, d'una persona que
  ja té compte o amb un correu que ja és d'un altre compte (`invitation_for_token` torna None).
"""

import hashlib
import secrets
from copy import copy
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import quote

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings, mail
from apps.core.models import Person
from apps.core.normalization import normalize_email
from apps.core.permissions import has_perm
from apps.core.persons import AgeBand, age_band, age_on

from . import limits
from .forms import NewPasswordForm
from .models import Account, AccountInvitation

# 079: la mateixa caducitat que l'enllaç de verificació del correu (V-01), perquè la invitació
# fa de verificació [A confirmar: responsable].
VALIDITY = timedelta(hours=48)
MIN_AGE = 14  # per sota, cap compte personal (Q-012)
TOKEN_BYTES = 32
SESSION_KEY = "link_invitation"
NEXT_SESSION_KEY = "link_invitation_next"  # on va en entrar, si l'enllaç ho diu (P-198 B)
INVITATION_TEMPLATE = "invitacio-compte"
NON_MEMBER_TEMPLATE = "invitacio-no-soci"  # text editable: `email_texts`
NOTICE_TEMPLATE = "alta-aprovada"
SWITCH = "accounts.invite_new_users"
MANAGE = "core.people.manage"  # M2, com el reenviament de la fitxa del soci
NON_MEMBERS = "members.non_members.view"  # P24: la fitxa de no soci
BIRTH_DATE = "members.field.birth_date"  # C1: sense, no es diu que té menys de 14 anys
QUICK = timedelta(minutes=1)  # dos clics seguits: un sol correu
NEW_ACTOR = audit.system(SWITCH)
LEFT = "left"  # `members.Member.Status.LEFT`: un exsoci compta com a no soci
CREATED = "accounts.invitation.created"
ACCEPTED = "accounts.invitation.accepted"

SENT_INVITATION = "invitation"
SENT_NOTICE = "notice"


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def hours() -> int:
    return int(VALIDITY.total_seconds() // 3600)


def has_personal_account(person) -> bool:
    return Account.objects.filter(person=person, kind=Account.Kind.PERSONAL).exists()


def has_active_personal_account(person) -> bool:
    """Pot entrar a l'àrea personal (p. ex. per pagar un càrrec amb sessió); si no, cal l'enllaç
    de convidat."""
    return Account.objects.filter(
        person=person, kind=Account.Kind.PERSONAL, status=Account.Status.ACTIVE
    ).exists()


def eligible(person, *, today=None) -> bool:
    """Pot rebre una invitació: persona activa, amb correu propi, de 14 anys o més (amb l'edat
    desconeguda no es bloqueja, RN-M01-55) i sense compte personal."""
    return not _why_not(person, today) and not has_personal_account(person)


def may_have_account(person) -> bool:
    """Si es pot convidar a crear el compte sense dir si ja en té (la pàgina del convidat)."""
    return not _why_not(person)


def _why_not(person, today=None) -> str:
    """Per què la persona no pot tenir cap invitació; buit si en pot tenir."""
    if person.status != Person.Status.ACTIVE:
        return _("Les dades d'aquesta persona estan anonimitzades.")
    if _under_min_age(person, today):
        return _("Té menys de 14 anys: no pot tenir compte propi.")
    if not person.contact_email:
        return _("No té cap correu a la fitxa.")
    return ""


def _locked(person) -> Person:
    """La persona tal com és ara, bloquejada: l'objecte de qui crida pot tenir el correu d'abans."""
    return Person.objects.select_for_update().get(pk=person.pk)


def non_members():
    """Qui pot rebre la invitació de qui no és soci: ni un soci que no sigui de baixa (té la de
    l'alta o la campanya), ni una persona tècnica, ni qui té un compte d'administrador (P-1118)."""
    return (
        Person.objects.filter(Q(member__isnull=True) | Q(member__status=LEFT))
        .exclude(origin=Person.Origin.TECHNICAL)
        .exclude(accounts__kind=Account.Kind.ADMIN)
    )


def _is_member(person) -> bool:
    members = Person.objects.filter(pk=person.pk, member__isnull=False)
    return members.exclude(member__status=LEFT).exists()


def _email_taken(person) -> bool:
    """El correu no és només seu: ja obre un compte, és d'una altra persona activa (menys un menor
    de 14 anys, que no pot tenir compte) o és el del representant d'un menor (RN-M01-87)."""
    email = normalize_email(person.contact_email)
    others = Person.objects.filter(status=Person.Status.ACTIVE, contact_email__iexact=email)
    if Account.objects.filter(login=email).exists() or any(
        not _under_min_age(other) for other in others.exclude(pk=person.pk)
    ):
        return True
    if age_band(person) != AgeBand.MINOR:
        return False
    without_email = copy(person)
    without_email.contact_email = ""  # sense correu propi, se li escriu al representant
    return normalize_email(mail.recipient_for(without_email)) == email


def _under_min_age(person, today=None) -> bool:
    """Menor de 14 anys segons la data que es coneix ara (Q-012; amb l'edat desconeguda, no)."""
    today = today or timezone.localdate()
    birth = person.birth_date
    return birth is not None and birth <= today and age_on(birth, today) < MIN_AGE


def invalidate(person) -> int:
    """Invalida les invitacions vives de la persona (també en anonimitzar-la, T-M01-22)."""
    return AccountInvitation.objects.filter(
        person=person, used_at__isnull=True, invalidated_at__isnull=True
    ).update(invalidated_at=timezone.now())


@transaction.atomic
def create(person, *, by=None, request=None) -> str:
    """Crea la invitació i torna el testimoni en clar (l'únic moment en què existeix)."""
    _locked(person)
    invalidate(person)
    token = secrets.token_urlsafe(TOKEN_BYTES)
    invitation = AccountInvitation.objects.create(
        person=person,
        token_hash=_hash(token),
        expires_at=timezone.now() + VALIDITY,
        created_by=by if isinstance(by, Account) else None,
    )
    audit.record(CREATED, actor=by, target=invitation, request=request)
    return token


def _link(token: str) -> str:
    return settings.PUBLIC_SITE_URL + reverse("accounts:invitation_link", args=[token])


@transaction.atomic
def link_for(person, *, to: str, after: str, by=None) -> str:
    """L'enllaç d'activació per posar-lo en un altre correu del club (P-198 B): un sol ús i la
    mateixa caducitat; en entrar, la persona arriba a `after`. Buit si no el pot fer servir (ja té
    compte, o el seu correu és el d'un altre compte) o si `to` no és el seu correu: rebre'l
    verifica l'adreça, i el representant no l'ha de tenir (Q-012). Qui crida no ho ensenya."""
    person = _locked(person)
    email = normalize_email(person.contact_email)
    if normalize_email(to) != email or not eligible(person):
        return ""
    if Account.objects.filter(login=email).exists():
        return ""
    return f"{_link(create(person, by=by))}?next={quote(after)}"


def send(person, *, by=None, request=None, third_party=False) -> bool:
    """Crea una invitació i n'envia l'enllaç al correu que la persona té ara, amb un text que no
    parla de cap alta si no és sòcia. Torna si s'ha enviat."""
    with transaction.atomic():
        person = _locked(person)
        if not eligible(person):
            return False
        token = create(person, by=by, request=request)
        mail.queue_email(
            INVITATION_TEMPLATE if _is_member(person) else NON_MEMBER_TEMPLATE,
            to=person.contact_email,
            person=person,
            context={"link": _link(token), "hours": hours()},
            third_party=third_party,
        )
    return True


def invite_new(person) -> None:
    """ENC-140: la invitació automàtica de qui no és soci. Dins de la transacció que l'inscriu,
    posa la feina a la cua sense mirar res: qui crida no sap si s'enviarà."""
    from .tasks import invite_new as task

    task.defer(person_id=person.pk)


@transaction.atomic
def send_new(person_id: int) -> bool:
    """La feina de la cua. Cap si l'ajust és apagat, si no toca (`non_members`), si el correu no és
    només seu o si l'última que ha rebut encara no ha arribat a la seva caducitat (P-1288 B), també
    si s'ha invalidat o fet servir abans. La persona es bloqueja abans de mirar-ho: dues
    inscripcions alhora n'envien una."""
    person = non_members().select_for_update(of=("self",)).filter(pk=person_id).first()
    if person is None or not business_settings.get(SWITCH) or not eligible(person):
        return False
    recent = AccountInvitation.objects.filter(person=person, expires_at__gt=timezone.now())
    if recent.exists() or _email_taken(person):
        return False
    return send(person, by=NEW_ACTOR, third_party=True)


@dataclass(frozen=True)
class AccountStatus:
    """El compte personal d'una persona, per a la seva fitxa."""

    has_account: bool
    sent_at: datetime | None = None  # l'última invitació enviada a la persona
    expired: bool = False  # aquesta última ja no serveix
    reason: str = ""  # per què no en pot rebre cap; buit si en pot rebre


def account_status(person, *, birth_date=True) -> AccountStatus:
    """`birth_date`: si qui ho mira té C1; sense, el motiu no diu l'edat (RN-M01-48)."""
    if has_personal_account(person):
        return AccountStatus(has_account=True)
    reason = _why_not(person)
    if not birth_date and _under_min_age(person):
        reason = _("No pot rebre la invitació del compte.")
    if not reason and _email_taken(person):  # què cal fer, sense dir quin cas és ni de qui
        reason = _(
            "Aquest correu no serveix per crear el compte. Si també és en una altra fitxa, "
            "canvia'l en una de les dues; si no, cal un altre correu."
        )
    last = AccountInvitation.objects.filter(person=person).order_by("-created_at", "-pk").first()
    if last is None:
        return AccountStatus(has_account=False, reason=reason)
    expired = last.invalidated_at is not None or last.expires_at <= timezone.now()
    return AccountStatus(False, last.created_at, expired, reason)


def can_resend(by, permissions=None) -> bool:
    """M2 amb edició i P24, com el soci amb M2 i P4 (`admissions.can_invite`)."""
    return has_perm(by, MANAGE, write=True, permissions=permissions) and has_perm(
        by, NON_MEMBERS, permissions=permissions
    )


def resend(person, *, by, request=None) -> str:
    """Torna a enviar la invitació a qui no és soci, també amb l'ajust apagat. Torna per què no
    s'ha enviat, o buit si s'ha enviat. Sense permís, «no trobat». Els límits de RN-M01-58, per
    persona: el seu correu no és de ningú més."""
    if not can_resend(by):
        raise Http404
    with transaction.atomic():
        person = _locked(person)
        status = account_status(person, birth_date=has_perm(by, BIRTH_DATE))
        if status.has_account:
            return _("Ja té compte.")
        if status.reason:
            return status.reason
        now, sent = timezone.now(), AccountInvitation.objects.filter(person=person)
        recent = sent.filter(created_at__gt=now - QUICK, created_by=by)
        if recent.filter(invalidated_at__isnull=True).exists():
            return ""  # el segon clic: l'enllaç del primer continua servint
        if any(
            sent.filter(created_at__gt=now - window.period).count() >= window.max_count
            for window in limits.RECIPIENT_WINDOWS
        ):
            return _("Se n'hi han enviat massa de seguides. Torna-ho a provar més tard.")
        send(person, by=by, request=request, third_party=True)
    return ""


def send_for_approved_join(person, *, by=None, request=None) -> str | None:
    """En aprovar una alta: invitació si la persona no té compte, o un avís sense enllaç si ja en
    té. Torna què s'ha enviat (`SENT_INVITATION`, `SENT_NOTICE`) o None (menor de 14 anys o
    sense correu propi). Qui crida no ho ensenya a la pantalla (especificació, punt 8)."""
    if send(person, by=by, request=request):
        return SENT_INVITATION
    if person.contact_email and has_personal_account(person):
        login = reverse("accounts:login")
        mail.queue_email(
            NOTICE_TEMPLATE,
            to=person.contact_email,
            person=person,
            context={"link": settings.PUBLIC_SITE_URL + login},
        )
        return SENT_NOTICE
    return None


def invitation_for_token(token: str, *, lock: bool = False) -> AccountInvitation | None:
    """La invitació del testimoni, només si encara es pot fer servir."""
    invitations = AccountInvitation.objects.filter(
        token_hash=_hash(str(token or "")),
        used_at__isnull=True,
        invalidated_at__isnull=True,
        expires_at__gt=timezone.now(),
    ).select_related("person")
    if lock:
        invitations = invitations.select_for_update(of=("self",))
    invitation = invitations.first()
    if invitation is None:
        return None
    person = invitation.person
    email = normalize_email(person.contact_email)
    if (
        person.status != Person.Status.ACTIVE
        or not email
        or _under_min_age(person)  # ENC-019: la data pot haver arribat després de la invitació
        or has_personal_account(person)
        or Account.objects.filter(login=email).exists()
    ):
        return None
    return invitation


@dataclass
class AcceptResult:
    form: NewPasswordForm | None = None
    done: bool = False


def accept(token: str, data=None, *, request=None) -> AcceptResult:
    """Sense `data`, comprova l'enllaç i torna el formulari. Amb `data`, crea el compte amb la
    invitació bloquejada: dues peticions alhora en creen un de sol."""
    with transaction.atomic():
        invitation = invitation_for_token(token, lock=data is not None)
        if invitation is None:
            return AcceptResult()
        person = invitation.person
        account = Account(
            person=person,
            kind=Account.Kind.PERSONAL,
            login=normalize_email(person.contact_email),
            status=Account.Status.ACTIVE,
        )
        form = NewPasswordForm(account, data)
        if data is None or not form.is_valid():
            return AcceptResult(form=form)
        account.set_password(form.cleaned_data["new_password1"])
        try:
            account.full_clean(exclude=["password"])
            with transaction.atomic():
                account.save()
        except (ValidationError, IntegrityError):  # el correu ha passat a ser d'un altre compte
            return AcceptResult()
        invitation.used_at = timezone.now()
        invitation.save(update_fields=["used_at"])
        audit.record(ACCEPTED, actor=account, target=account, request=request)
        return AcceptResult(done=True)
