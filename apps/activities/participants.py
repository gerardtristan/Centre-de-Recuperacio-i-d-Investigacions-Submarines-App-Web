"""Llista de participants d'una activitat (AC8; M02-4, «Per objecte»; S-M02-17; C3).

`listing(activitat, viewer=compte)` torna **només** el que aquell compte pot veure: la minimització
es fa aquí, al servidor, no a la plantilla.

- **AC8 amb l'abast «les seves sessions»** (instructor): només si fa classe a l'activitat i té
  C3. Dels inscrits **confirmats**: nom, titulacions i llicència vigent sí o no. Ni l'estat del
  pagament, ni imports, ni la llista d'espera, ni cap dada de contacte.
- **AC8 sense AC19** (per exemple, el responsable de material): qui té plaça i qui espera, amb
  els requisits per revisar. Sense distingir qui ha pagat i sense imports.
- **AC8 i AC19:** a més, l'estat de cada inscripció, el preu aplicat, l'import i els terminis.

De la llicència mai en surt el tipus, el número ni la data de caducitat: només el resultat del
requisit (RN-M01-48; RN-M06-22). Cap correu, telèfon, document ni adreça.

Fora de l'abast, «no trobat» i l'intent queda al registre (CA-M02-16): ho fa `permissions.require`.
"""

import datetime
from dataclasses import dataclass, field

from django.http import Http404
from django.utils.translation import gettext as _

from apps.core.charges import euros
from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import scope_for
from apps.members import services as members

from . import certifications, permissions, requirements
from . import enrolment as enrolments
from .models import Enrolment

S = Enrolment.Status


@dataclass(frozen=True)
class Row:
    enrolment_id: int
    name: str
    group: str  # `in`, `waiting` o `ended`
    status_label: str
    # Només amb AC19 (estat del pagament i imports):
    status: str | None = None
    price: str | None = None
    price_kind: str | None = None
    payment_due_at: datetime.datetime | None = None
    # Només sense l'abast limitat:
    waitlist_position: int | None = None
    offer_expires_at: datetime.datetime | None = None
    channel: str | None = None
    warnings: tuple = ()
    ended_reason: str = ""
    # Només amb l'abast limitat (C3):
    certifications: tuple[str, ...] | None = None
    licence_valid: bool | None = None


@dataclass(frozen=True)
class Listing:
    limited: bool  # abast «les seves sessions»: només els camps de C3
    show_payment: bool
    max_places: int
    occupied: int | None
    free: int | None
    inside: tuple[Row, ...] = field(default=())
    waiting: tuple[Row, ...] = field(default=())
    ended: tuple[Row, ...] = field(default=())


def name_of(person) -> str:
    return f"{person.first_name} {person.last_name}".strip()


def licence_valid(person, day) -> bool:
    info = members.licence_record(person)
    if info is None or info.expiry_unknown:
        return False
    return info.issued_on <= day <= info.expires_on


def held_names(person) -> tuple[str, ...]:
    names = []
    for row in certifications.of(person):
        name = row.level.name if row.level_id else row.speciality.name
        if name not in names:
            names.append(name)
    return tuple(names)


def _limited_rows(activity) -> tuple[Row, ...]:
    rows = enrolments.enrolments(activity, [S.CONFIRMED]).order_by(
        "person__last_name", "person__first_name", "id"
    )
    return tuple(
        Row(
            enrolment_id=row.pk,
            name=name_of(row.person),
            group="in",
            status_label=str(_("Inscrit")),
            certifications=held_names(row.person),
            licence_valid=licence_valid(row.person, activity.starts_on),
        )
        for row in rows
    )


def _full_row(row, activity, show_payment) -> Row:
    if row.status in Enrolment.OCCUPYING:
        group, label = "in", _("Inscrit")
    elif row.status == S.WAITLISTED:
        group, label = "waiting", _("En llista d'espera")
    else:
        group, label = "ended", row.get_status_display()
    warnings = ()
    if group != "ended":
        warnings = requirements.check(activity, row.person).warnings
    data = {
        "enrolment_id": row.pk,
        "name": name_of(row.person),
        "group": group,
        "status_label": str(row.get_status_display() if show_payment else label),
        "waitlist_position": row.waitlist_position,
        "offer_expires_at": row.offer_expires_at if row.status == S.OFFERED else None,
        "channel": str(row.get_channel_display()),
        "warnings": warnings,
        "ended_reason": row.cancelled_reason if row.status == S.CANCELLED else "",
    }
    if row.status == S.OFFERED and not show_payment:
        data["status_label"] = str(row.get_status_display())  # una oferta no és un pagament
    if show_payment:
        data.update(
            status=row.status,
            price=euros(row.price_cents),
            price_kind=str(row.get_price_kind_display()),
            payment_due_at=row.payment_due_at if row.status == S.PENDING_PAYMENT else None,
        )
    return Row(**data)


def listing(activity, *, viewer, request=None, code=permissions.PARTICIPANTS) -> Listing:
    """La llista de participants que `viewer` pot veure. «No trobat» sense el permís o fora del
    seu abast. `code`: AC8 (la pantalla) o AC20 (l'informe); la minimització és la mateixa."""
    permissions.require(viewer, code, activity, write=False, request=request)
    limited = scope_for(viewer, code) == SCOPE_OWN_SESSIONS
    if limited:
        if not permissions.can(viewer, permissions.STUDENT_FIELDS, activity, write=False):
            raise Http404
        return Listing(
            limited=True,
            show_payment=False,
            max_places=activity.max_places,
            occupied=None,
            free=None,
            inside=_limited_rows(activity),
        )
    show_payment = permissions.can(viewer, permissions.INCOME, write=False)
    rows = [
        _full_row(row, activity, show_payment)
        for row in enrolments.enrolments(activity).order_by("created_at", "id")
    ]
    waiting = sorted(
        (r for r in rows if r.group == "waiting"), key=lambda r: r.waitlist_position or 0
    )
    occupied = enrolments.occupied(activity)
    return Listing(
        limited=False,
        show_payment=show_payment,
        max_places=activity.max_places,
        occupied=occupied,
        free=max(0, activity.max_places - occupied),
        inside=tuple(r for r in rows if r.group == "in"),
        waiting=tuple(waiting),
        ended=tuple(r for r in rows if r.group == "ended"),
    )
