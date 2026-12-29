"""Reenviar l'enllaç de convidat o l'alternativa de pagament (B7; P-244; M05b-4; ENC-032).

Només es torna a enviar el que el pagador ja havia rebut, d'un càrrec encara pendent i al correu
que diu `mail.recipient_for` (el representant d'un menor de 14 anys): ningú no hi escriu cap
adreça. L'enllaç de convidat nou deixa sense efecte l'anterior; un de revocat no es torna a obrir
des d'aquí (és M5). Res d'un càrrec amb un pagament «a revisar» (MAN-80). L'alternativa és la d'un
rebut retornat o la d'una targeta guardada que no ha pogut cobrar la quota, i no surt si hi ha un
pagament que potser ja la cobra."""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, charges, guest_links
from apps.core.models import AuditEntry, Charge, GuestLink, Person
from apps.core.permissions import has_perm

from . import returns
from .attempts import MAY_BE_CHARGED
from .models import DirectDebitItem, PaymentAttempt, SavedCardNotice, SepaMandate
from .processing import TELL_MEMBER, UNUSABLE

RESEND = "payments.resend"  # B7
RESENT = "payments.link_resent"
GUEST_LINK, ALTERNATIVE = "guest_link", "alternative"
# L'enllaç el crea el sistema (M5 no és del tresorer); qui l'ha reenviat és a l'entrada `RESENT`.
ACTOR = audit.system("payments-resend")
QUICK = timedelta(minutes=1)  # dos clics seguits: un sol correu


def _sendable(**only) -> dict[int, tuple[str, dict]]:
    """Càrrec → què es torna a enviar i, de l'alternativa, amb quins arguments es va enviar."""
    pending = Charge.objects.filter(
        status=Charge.Status.PENDING, person__status=Person.Status.ACTIVE, **only
    )
    paying = PaymentAttempt.objects.filter(status__in=MAY_BE_CHARGED).values("charge")
    free = pending.exclude(pk__in=paying)
    cases = dict(  # l'últim avís de cada càrrec
        SavedCardNotice.objects.filter(charge__in=free).order_by("pk").values_list("charge", "case")
    )
    found = {
        pk: (ALTERNATIVE, {"new_mandate": False, "saved_card": True, "unusable": case in UNUSABLE})
        for pk, case in cases.items()
        if case in TELL_MEMBER
    }
    returned, retrying = returns.unresolved_returns(free.values_list("pk", flat=True))
    signed = SepaMandate.objects.filter(status=SepaMandate.Status.ACTIVE).values("member")
    without_mandate = (
        DirectDebitItem.objects.filter(mandate__status=SepaMandate.Status.BLOCKED)
        .exclude(mandate__member__in=signed)
        .values_list("attempt__charge_id", flat=True)
    )
    blocked = set(without_mandate.filter(attempt__charge_id__in=returned))
    for pk in returned - retrying:
        found[pk] = (ALTERNATIVE, {"new_mandate": pk in blocked})
    links = GuestLink.objects.filter(
        charge__in=pending, replaced_by__isnull=True, revoked_at__isnull=True
    )
    for pk in links.values_list("charge", flat=True):
        found[pk] = (GUEST_LINK, {})
    for pk in charges.unpayable(found) | guest_links.held(found):  # P-1258 i MAN-80
        del found[pk]
    return found


def resendable() -> list[Charge]:
    """Els càrrecs amb alguna cosa per reenviar, cadascun amb `resend_kind`."""
    # shortcut: sense paginar; si n'hi ha massa, filtrar per dates
    found = _sendable()
    rows = Charge.objects.filter(pk__in=found).select_related("person__member")
    rows = list(rows.order_by("-created_at", "-pk"))
    for charge in rows:
        charge.resend_kind = found[charge.pk][0]
    return rows


def alternatives(own) -> set[int]:
    """P-310 A (decisió 131): dels càrrecs `own`, els que tenen una alternativa ja enviada que
    es pot tornar a enviar ara, per a «Quotes» de la fitxa del soci."""
    found = _sendable(pk__in=own)
    return {pk for pk, (kind, _how) in found.items() if kind == ALTERNATIVE}


def can_resend(charge) -> bool:
    """ENC-131: si d'aquest càrrec hi ha res per reenviar, per a la fitxa del pagament."""
    return charge.pk in _sendable(pk=charge.pk)


@transaction.atomic
def resend(charge, *, by, request=None) -> bool:
    """Torna a posar el correu a la cua. Fals: ja s'ha reenviat fa un moment i no surt cap altre
    correu. Sense B7, «no trobat»."""
    if not has_perm(by, RESEND, write=True):
        raise Http404
    # El pany: el segon de dos clics alhora s'espera i ja troba l'entrada del primer.
    charge = Charge.objects.select_for_update(of=("self",)).get(pk=charge.pk)
    if AuditEntry.objects.filter(
        action=RESENT,
        target_type=Charge._meta.label_lower,
        target_id=str(charge.pk),
        created_at__gt=timezone.now() - QUICK,
    ).exists():
        return False
    kind, how = _sendable(pk=charge.pk).get(charge.pk, (None, None))
    if kind is None:
        if guest_links.held([charge.pk]):
            raise ValidationError(guest_links.HELD)
        raise ValidationError(_("D'aquest càrrec ja no hi ha cap enllaç per reenviar."))
    if kind == GUEST_LINK:
        guest_links.create(charge.person, charge, by=ACTOR, request=request)
    elif not returns.send_alternative(charge, **how):
        raise ValidationError(_("La persona no té cap correu de contacte on enviar l'enllaç."))
    audit.record(RESENT, actor=by, target=charge, details={"kind": kind}, request=request)
    return True
