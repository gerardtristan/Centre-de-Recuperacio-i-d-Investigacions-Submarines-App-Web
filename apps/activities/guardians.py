"""Representant d'un convidat menor de 14 anys (ENC-025; P-1052 B, decisió 128; RN-M02-35) i
autorització de la resta de menors (ENC-054; P-1053 B, decisió 130; RN-M02-69).

Un convidat (qui no és soci) de menys de 14 anys no s'inscriu al web: ho fa el taulell (AC5), amb
el nom, el correu i el telèfon del pare, la mare o el tutor legal i la seva autorització per a
aquella activitat. És el mínim: cap document, cap dada de salut, i del menor no se'n desa ni correu
ni telèfon. L'autorització és de cada inscripció (`EnrolmentGuardian`), amb qui l'ha registrada i
quan.

- `needed(persona)`: convidat i menor de 14 anys avui. Sense data de naixement no se sap: no.
- `missing(inscripció)`: en necessita un i no en té (una inscripció d'abans de l'ENC-025). No se li
  ofereix ni accepta cap plaça fins que el taulell el registra (`guests.record_guardian`).
- `latest(persona)`: el representant més recent, per a la regla del destinatari dels correus
  (`members.recipients`), que és una sola per a tota la plataforma.

shortcut: els correus van al representant més recent del menor, no al de cada inscripció. Si dues
inscripcions vives tenen representants diferents, tots van a l'últim; caldria passar la inscripció
a la regla del destinatari i als enllaços de convidat.

**La resta de menors** (de 14 a 17 anys, i els socis de menys de 14) s'inscriuen com sempre. Fins
que el taulell (AC5) o el responsable de l'activitat registra que el club té l'autorització del
representant (`authorise`), a «Participants» i a «Passar llista» hi surt «Falta l'autorització» i
no es poden marcar com a assistents (`attendance.mark`). Només es desa qui ho registra i quan, amb
la mateixa fila (`EnrolmentGuardian`) sense cap dada del representant: cap document, cap nom. L'edat
és la del dia que comença l'activitat; sense data de naixement no se sap, i no surt res.

- `unauthorised(inscripció)`: menor d'edat i sense cap autorització registrada, sigui quin sigui.
- `can_authorise(compte, activitat)`: AC5, o ser-ne el responsable i poder-ne veure els
  participants (AC8).

**Desfer** (`undo`; P-1221 B, decisió 131): una autorització registrada per error es desfà amb
motiu mentre la persona no consti com a assistent. La desfà qui la podria registrar; la que porta
les dades d'un representant, només AC5. La fila es buida i queda sense data, com si no hi fos.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _lazy

from apps.accounts.invitations import MIN_AGE
from apps.core import audit, guest_links
from apps.core.models import GuestLink
from apps.core.normalization import normalize_email
from apps.core.persons import AgeBand, age_band, age_on
from apps.members import services as members

from . import permissions
from .models import Attendance, Enrolment, EnrolmentGuardian

RECORDED = "activities.guardian.recorded"
CHANGED = "activities.guardian.changed"
AUTHORISED = "activities.guardian.authorised"
UNDONE = "activities.guardian.undone"
LINK_ACTOR = audit.system("activities.guardian_undone")
FIELDS = ("name", "email", "phone")
REQUIRED = _lazy(
    "Cal el nom, el correu i el telèfon del pare, la mare o el tutor legal i la seva autorització "
    "per a aquesta activitat."
)
# Al web, sense dir per què ni cap altra dada (decisió 128).
CONTACT_CLUB = _lazy(
    "Aquesta inscripció no es pot fer des del web. Posa't en contacte amb el club i t'ajudarem."
)


def under_14(birth_date, today=None) -> bool:
    return birth_date is not None and age_on(birth_date, today or timezone.localdate()) < MIN_AGE


def needed(person, now=None) -> bool:
    today = timezone.localdate(now)
    return under_14(person.birth_date, today) and not members.is_member(person, on=today)


def missing(enrolment, now=None) -> bool:
    found = EnrolmentGuardian.objects.filter(enrolment=enrolment).exclude(email="")
    return needed(enrolment.person, now) and not found.exists()


def authorised(enrolment) -> bool:
    return getattr(getattr(enrolment, "guardian", None), "authorised_at", None) is not None


def unauthorised(enrolment) -> bool:
    minor = age_band(enrolment.person, enrolment.activity.starts_on) == AgeBand.MINOR
    return minor and not authorised(enrolment)


def can_authorise(by, activity) -> bool:
    return permissions.can(by, permissions.ENROL_IN_PERSON, activity) or (
        permissions.responsible_for(by, activity)
        and permissions.can(by, permissions.PARTICIPANTS, activity, write=False)
    )


@transaction.atomic
def authorise(enrolment, *, by, request=None) -> None:
    """RN-M02-69: qui pot (`can_authorise`) registra que el club té l'autorització per a aquesta
    inscripció viva. Un convidat de menys de 14 anys necessita, a més, les dades del representant
    (`guests.record_guardian`)."""
    if not can_authorise(by, enrolment.activity):
        raise Http404
    row = Enrolment.objects.select_for_update(of=("self",)).get(pk=enrolment.pk)
    if row.status not in Enrolment.LIVE or not unauthorised(row) or needed(row.person):
        raise ValidationError(_("Aquesta inscripció no necessita que hi registris l'autorització."))
    EnrolmentGuardian.objects.update_or_create(
        enrolment=row, defaults={"authorised_at": timezone.now(), "recorded_by": by}
    )
    audit.record(AUTHORISED, actor=by, target=row, request=request)


def attended(enrolment) -> bool:
    return Attendance.objects.filter(enrolment=enrolment, present=True).exists()


def can_undo(by, enrolment) -> bool:
    if enrolment.guardian.email or needed(enrolment.person):
        return permissions.can(by, permissions.ENROL_IN_PERSON, enrolment.activity)
    return can_authorise(by, enrolment.activity)


@transaction.atomic
def undo(enrolment, *, reason, by, request=None) -> None:
    """P-1221 B: treu l'autorització i, si n'hi ha, les dades del representant. El que hi havia va
    al registre amb el motiu. L'enllaç per pagar que tenia el representant deixa de funcionar;
    en registrar-ne un altre, `guests.record_guardian` n'envia un de nou."""
    # Amb la inscripció bloquejada, com `attendance.mark`: no es pot marcar «Hi és» alhora.
    row = Enrolment.objects.select_for_update(of=("self",)).get(pk=enrolment.pk)
    if row.status not in Enrolment.LIVE or not authorised(row):
        raise ValidationError(_("Aquesta inscripció no té cap autorització per desfer."))
    if not can_undo(by, row):
        raise Http404
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Escriu el motiu per desfer l'autorització."))
    if attended(row):
        raise ValidationError(
            _("Aquesta persona ja consta com a assistent: l'autorització no es pot desfer.")
        )
    guardian = row.guardian
    changes = {"authorised_at": (guardian.authorised_at, None)}
    changes |= {name: (getattr(guardian, name), "") for name in FIELDS}
    audit.record_changes(
        UNDONE, actor=by, target=guardian, changes=changes, reason=reason, request=request
    )
    if guardian.email and row.charge_id:
        for link in GuestLink.objects.filter(charge=row.charge_id, replaced_by=None):
            guest_links.revoke(link, by=LINK_ACTOR, request=request)
    for name, (_old, new) in changes.items():
        setattr(guardian, name, new)
    guardian.save(update_fields=list(changes))


def latest(person):
    """`(quan, correu)` del representant més recent, o `None`."""
    return (
        EnrolmentGuardian.objects.filter(enrolment__person=person)
        .exclude(email="")
        .order_by("-authorised_at", "-pk")
        .values_list("authorised_at", "email")
        .first()
    )


def clean(data) -> dict:
    data = data or {}
    fields = {name: str(data.get(f"guardian_{name}") or "").strip() for name in FIELDS}
    if not all(fields.values()) or data.get("guardian_authorised") is not True:
        raise ValidationError(REQUIRED)
    return {**fields, "email": normalize_email(fields["email"])}


@transaction.atomic
def save(enrolment, data, *, by, request=None) -> EnrolmentGuardian:
    """Desa o corregeix el representant de la inscripció. Qui crida ja ha comprovat el permís. Al
    registre, l'alta sense cap dada seva; una correcció, amb el valor anterior (l'esborrat el
    substitueix, `privacy.audit_targets`)."""
    fields = clean(data)
    row = EnrolmentGuardian.objects.select_for_update().filter(enrolment=enrolment).first()
    created = row is None or row.authorised_at is None  # nova, o desfeta i tornada a registrar
    row = row or EnrolmentGuardian(enrolment=enrolment)
    changes = {name: (getattr(row, name), value) for name, value in fields.items()}
    if not created and all(old == new for old, new in changes.values()):
        return row
    for name, value in fields.items():
        setattr(row, name, value)
    row.authorised_at, row.recorded_by = timezone.now(), by
    row.full_clean(exclude=["enrolment", "recorded_by"])
    row.save()
    if created:
        audit.record(RECORDED, actor=by, target=row, details={"enrolment": enrolment.pk},
                     request=request)  # fmt: skip
    else:
        audit.record_changes(CHANGED, actor=by, target=row, changes=changes, request=request)
    return row
