"""Tipus de soci com a dada (T-M01-52; 091, RN-M01-107): crear, editar i desactivar tipus des
dels ajustos del 01.

- Qui: `settings.edit.members.membership_types` amb l'apartat d'ajustos de socis (com declara
  `apps/members/permissions.py`; el «Sí» de l'apartat sol no hi basta, perquè els tipus no són
  cap valor dels ajustos) [A validar: P-376]. El permís es comprova aquí; sense permís, «no
  trobat» (i, amb «Cons.», queda al registre).
- Un tipus mai existeix sense preu editable: es crea amb el seu ajust de preu
  (`members.annual_fee_cents.<codi>`, VC-01), a la mateixa transacció. El preu es canvia
  després a l'ajust, amb data, nota i correu (RN-M01-45). El codi no canvia mai.
- En ús (socis pendents, actius o impagats, o una sol·licitud pendent cap al tipus), el tipus
  no es desactiva [A validar: P-374]. El ple dret i l'edat mínima sí que canvien, amb el resum
  dels afectats (`impact`) i una nota obligatòria (P-375, decisió 115, T-M01-58). No es
  reescriu cap soci: la regla nova la llegeixen d'ara endavant els processos que ja la llegeixen
  (altes, canvis de tipus, avís de renovació, terminis). El ple dret no canvia amb un canvi de
  tipus en curs que el llegeix (P-950). Cap tipus no s'esborra (RN-M01-107).
- Sempre queda com a mínim un tipus actiu de ple dret i un que no ho és: sense, ningú no podria
  fer el canvi a ple dret o el pas a simpatitzant.
- Cada canvi va al registre d'activitat amb el valor anterior.
"""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import Http404
from django.utils.translation import gettext as _

from apps.core import audit, business_settings
from apps.core.models import Charge, Setting
from apps.core.permissions import has_perm
from apps.core.persons import age_on

from . import settings as values
from .fee_rules import local_today
from .models import Member, MemberRequest, MembershipType

SECTION = "members"
EDIT_PERMISSION = "settings.edit.members.membership_types"
CREATED = "members.type.created"
CHANGED = "members.type.changed"
DENIED = "members.type.change_denied"
RULE_FIELDS = ("full_rights", "min_age")


def can_view(user) -> bool:
    return business_settings.can_view(user, SECTION)


def can_edit(user) -> bool:
    return can_view(user) and has_perm(user, EDIT_PERMISSION, write=True)


def check_can_edit(user, request=None):
    """Sense permís, «no trobat»; qui veu l'apartat i ho intenta queda al registre."""
    if not can_edit(user):
        if can_view(user):
            audit.record(DENIED, actor=user, request=request)
        raise Http404


def has_members(membership_type) -> bool:
    """En ús: socis que no són de baixa o una sol·licitud pendent cap al tipus."""
    return (
        membership_type.members.exclude(status=Member.Status.LEFT).exists()
        or MemberRequest.objects.filter(
            requested_type=membership_type, status=MemberRequest.Status.PENDING
        ).exists()
    )


def create(*, code, name, annual_fee_cents, full_rights, min_age, by, request=None):
    check_can_edit(by, request)
    with transaction.atomic():
        created = MembershipType(
            code=code,
            name=name,
            annual_fee_cents=annual_fee_cents,
            full_rights=full_rights,
            min_age=min_age,
        )
        created.full_clean()  # codi únic, preu positiu i 14 anys per al ple dret (RN-M01-64)
        try:
            with transaction.atomic():  # dues altes alhora amb el mateix codi
                created.save()
        except IntegrityError:
            raise ValidationError({"code": _("Ja hi ha un tipus amb aquest codi.")}) from None
        Setting.objects.create(
            key=values.price_key(created),
            module=SECTION,
            value_type=Setting.ValueType.CENTS,
            initial_value=annual_fee_cents,
            min_value=1,
            affects_money=True,
            effective_dated=True,
        )
        audit.record(
            CREATED,
            actor=by,
            target=created,
            details={"code": code, "name": name, "annual_fee_cents": annual_fee_cents,
                     "full_rights": full_rights, "min_age": min_age},
            request=request,
        )  # fmt: skip
    return created


def impact(membership_type, *, full_rights, min_age) -> dict:
    """Què canvia per als socis del tipus (P-375): només recomptes, cap dada personal."""
    current = membership_type.members.exclude(status=Member.Status.LEFT)
    counts = dict(current.order_by().values_list("status").annotate(n=Count("pk")))
    raised = min_age > membership_type.min_age
    births = list(current.values_list("person__birth_date", flat=True)) if raised else []
    today = local_today()
    return {
        "by_status": [(label, counts[s]) for s, label in Member.Status.choices if counts.get(s)],
        "total": sum(counts.values()),
        "pending_requests": MemberRequest.objects.filter(
            requested_type=membership_type, status=MemberRequest.Status.PENDING
        ).count(),
        "min_age_raised": raised,
        "min_age_lowered": min_age < membership_type.min_age,
        "under_min_age": sum(1 for b in births if b and age_on(b, today) < min_age),
        "no_birth_date": births.count(None),
        "gains_full_rights": full_rights and not membership_type.full_rights,
        "loses_full_rights": membership_type.full_rights and not full_rights,
    }


def _type_changes_in_flight(membership_type) -> bool:
    """Canvis de tipus per aplicar que depenen del ple dret del tipus (P-950): pendents, passos
    a simpatitzant acceptats i no aplicats, i canvis a ple dret amb el suplement per pagar."""
    return (
        MemberRequest.objects.filter(
            Q(requested_type=membership_type) | Q(member__type=membership_type),
            kind=MemberRequest.Kind.CHANGE_TYPE,
        )
        .filter(
            Q(status=MemberRequest.Status.PENDING)
            | Q(
                status=MemberRequest.Status.APPROVED,
                effective_on__isnull=True,
                requested_type__full_rights=False,
            )
            | Q(
                status=MemberRequest.Status.APPROVED,
                supplement_fee__charge__status=Charge.Status.PENDING,
            )
        )
        .exists()
    )


def update(membership_type, *, name, full_rights, min_age, active, by, reason="", request=None):
    check_can_edit(by, request)
    reason = (reason or "").strip()
    with transaction.atomic():
        locked = MembershipType.objects.select_for_update().get(pk=membership_type.pk)
        new = {"name": name, "full_rights": full_rights, "min_age": min_age, "active": active}
        changes = {f: (getattr(locked, f), v) for f, v in new.items() if getattr(locked, f) != v}
        if changes and has_members(locked):
            if changes.keys() & set(RULE_FIELDS) and not reason:
                raise ValidationError(
                    _(
                        "Aquest tipus té socis: per canviar el ple dret o l'edat mínima, "
                        "cal una nota."
                    )
                )
            if "active" in changes and not active:
                raise ValidationError(_("Aquest tipus té socis: no es pot desactivar."))
        if "full_rights" in changes and _type_changes_in_flight(locked):
            raise ValidationError(
                _(
                    "Hi ha canvis de tipus en curs amb aquest tipus: el ple dret no es pot canviar "
                    "fins que s'hagin resolt i aplicat."
                )
            )
        leaves_kind = ("active" in changes and not active) or "full_rights" in changes
        if locked.active and leaves_kind and not _another_active(locked):
            raise ValidationError(
                _("Ha de quedar com a mínim un tipus actiu de ple dret i un que no ho sigui.")
            )
        for field, (_old, value) in changes.items():
            setattr(locked, field, value)
        locked.full_clean()
        locked.save()
        audit.record_changes(
            CHANGED, actor=by, target=locked, changes=changes, reason=reason, request=request
        )
    return locked


def _another_active(membership_type) -> bool:
    return (
        MembershipType.objects.filter(active=True, full_rights=membership_type.full_rights)
        .exclude(pk=membership_type.pk)
        .exists()
    )
