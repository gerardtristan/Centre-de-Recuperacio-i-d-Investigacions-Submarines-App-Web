"""Informes operatius (T-M02-24): participants d'una activitat (AC8), horari per imprimir i
ocupació de les activitats (AC20). Portat de la branca aparcada; el CSV és el de la resta de la
plataforma (`members.roster.to_csv`: UTF-8 amb BOM, «;» i cap cel·la que sembli una fórmula).

- **Permís i abast.** Tot el que porta noms (la llista, el CSV i la fitxa resumida) demana AC8; els
  recomptes i l'horari, AC20 (P-1080 B, decisió 130: la junta no veu cap nom). Amb l'abast «les
  seves sessions» (l'instructor), només les activitats on fa classe; fora, «no trobat» i registre
  (`permissions.require` amb l'objecte).
- **Minimització (C3).** L'instructor només hi veu els confirmats, amb nom, titulacions i
  llicència vigent sí o no. La llicència, només amb LC10 sobre l'activitat (RN-M06-22, ENC-032): el
  responsable hi veu «vigent», «en tràmit» o «no», mai cap data ni la categoria; sense LC10, cap
  columna. La resta de rols amb AC8 hi veuen també l'estat, la posició a la
  llista d'espera, el canal i els requisits per revisar; el preu, només amb AC19. Cap correu,
  telèfon, document ni adreça en cap informe.
- **L'horari** no porta cap nom de persona: les sessions (curs) o els blocs del programa
  (sortida), amb l'hora i el lloc.
- **Ocupació:** només recomptes.

- **El CSV dels participants** porta noms: cada descàrrega queda al registre (qui, quina
  activitat, quantes files i l'empremta del fitxer; cap nom).

Les pàgines d'impressió i les descàrregues són a `views/reports.py` (T-M02-24b).
"""

import hashlib
from dataclasses import dataclass

from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit
from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import has_perm, scope_for
from apps.licences import services as licences
from apps.members import roster
from apps.members.roster import to_csv

from . import certifications, permissions, requirements, traits
from . import enrolment as enrolments
from .models import Activity, Enrolment

A = Activity.Status
S = Enrolment.Status
PARTICIPANTS_EXPORTED = "activities.participants.exported"


def _yes_no(value) -> str:
    return str(_("Sí") if value else _("No"))


def _licences(viewer, activity, rows) -> dict | None:
    """La llicència de cada participant que `viewer` pot veure (LC10) el dia que comença
    l'activitat, o `None` si no en pot veure cap."""
    people = [row.person for row in rows]
    return licences.participant_statuses(viewer, people, activity.starts_on, context=activity)


def _name(person) -> str:
    return f"{person.first_name} {person.last_name}".strip()


def _member_id(person):
    """El soci de la persona (un convidat no en té); ja carregat amb `select_related`."""
    return getattr(person, "member", None) and person.member.pk


def _requirements(row) -> str:
    """Què faltava en inscriure's i, si algú ho ha acceptat (R18-08; RN-M02-65), per qui i quan."""
    text = row.requirements_warning.replace("\n", "; ")
    if row.requirements_accepted_at is None:
        return text
    accepted = _("Requisits acceptats per %(who)s, %(day)s.") % {
        "who": _name(row.requirements_accepted_by.person),
        "day": timezone.localdate(row.requirements_accepted_at).strftime("%d/%m/%Y"),
    }
    return f"{text} {accepted}".strip()


def participants_table(activity, *, viewer, request=None):
    """Capçaleres, files, de cada fila el soci de la persona o `None` (per enllaçar la fitxa) i
    les inscripcions, en el mateix ordre (per a les accions de la fila)."""
    permissions.require(viewer, permissions.PARTICIPANTS, activity, write=False, request=request)
    rows = Enrolment.objects.filter(activity=activity).select_related(
        "person__member", "requirements_accepted_by__person", "charge", "activity", "guardian"
    )
    rows = rows.order_by("person__last_name", "person__first_name", "id")
    if scope_for(viewer, permissions.PARTICIPANTS) == SCOPE_OWN_SESSIONS:
        headers = [_("Nom"), _("Titulacions")]
        rows = list(rows.filter(status=S.CONFIRMED))
        body = [
            [_name(row.person), ", ".join(str(c) for c in certifications.of(row.person))]
            for row in rows
        ]
        seen = _licences(viewer, activity, rows)
        if seen is not None:
            headers.append(_("Llicència vigent"))
            for cells, row in zip(body, rows, strict=True):
                cells.append(_yes_no(seen[row.person_id] == licences.ParticipantStatus.VALID))
        return [str(h) for h in headers], body, [_member_id(row.person) for row in rows], rows
    show_price = permissions.can(viewer, permissions.INCOME, write=False)
    headers = [_("Nom"), _("Inscripció"), _("Posició a la llista d'espera"), _("Canal"),
               _("Requisits per revisar")]  # fmt: skip
    rows = list(rows.exclude(status__in=Enrolment.ENDED))
    seen = _licences(viewer, activity, rows)
    if seen is not None:
        headers.append(_("Llicència"))
    if show_price:
        headers += [_("Preu (cèntims)"), _("Tipus de preu")]
    body, people, enrolled = [], [], []
    for row in rows:
        cells = [
            _name(row.person), row.get_status_display(), row.waitlist_position or "",
            row.get_channel_display(), _requirements(row),
        ]  # fmt: skip
        if seen is not None:
            cells.append(licences.ParticipantStatus(seen[row.person_id]).label)
        if show_price:
            cells += [row.price_cents, row.get_price_kind_display()]
        body.append(cells)
        people.append(_member_id(row.person))
        enrolled.append(row)
    return [str(h) for h in headers], body, people, enrolled


def confirmed_with(viewer, rows):
    """C3: l'instructor només veu els confirmats de les activitats on fa classe."""
    return rows.filter(status=S.CONFIRMED, activity__in=permissions.taught_by(viewer))


def enrolments_of(person, *, viewer, perms=None):
    """Les inscripcions d'una persona per a la seva fitxa (ENC-123, P-1275 B), de l'activitat més
    recent a la més antiga, o `None` si `viewer` no les pot veure. També les cancel·lades i les
    caducades, que la llista de participants no ensenya (P-1276 B, decisió 137): la fitxa en diu
    l'estat, mai el motiu. Demana AC7 (la fitxa de l'activitat) i AC8 (qui hi va inscrit); amb «les
    seves sessions», només les confirmades d'on fa classe."""
    codes = (permissions.MANAGE, permissions.PARTICIPANTS)
    if not all(has_perm(viewer, code, permissions=perms) for code in codes):
        return None
    rows = Enrolment.objects.filter(person=person)
    if scope_for(viewer, permissions.PARTICIPANTS, permissions=perms) == SCOPE_OWN_SESSIONS:
        rows = confirmed_with(viewer, rows)
    return rows.select_related("activity").order_by("-activity__starts_on", "-pk")


@dataclass(frozen=True)
class ParticipantCard:
    """La fitxa resumida d'un participant (R18-03; P-1114): només el que cal per decidir."""

    name: str
    member_pk: int | None  # `None`: qui mira no pot obrir la fitxa del soci (cap enllaç)
    member_type: str
    certifications: list[str] | None  # `None`: qui mira no té AC29 ni AC32 (no se'n diu res)
    requirements: tuple[requirements.Check, ...]


def participant_card(activity, enrolment_id, *, viewer, request=None) -> ParticipantCard:
    """La fitxa d'una inscripció viva d'`activity` per al diàleg de la llista de participants.
    Permís: AC8 amb l'objecte (com la llista) i, a més, AC32 també amb l'objecte (P-1137 C) o
    `members.list`, el que protegeix la fitxa del soci: només amb aquest hi ha l'enllaç. Sense
    això, o si la persona no té fitxa de soci (un convidat), «no trobat». Mai document, data de
    naixement, correu, adreça ni telèfon; les titulacions, amb AC32 o AC29 (dada personal)."""
    permissions.require(viewer, permissions.PARTICIPANTS, activity, write=False, request=request)
    full = has_perm(viewer, roster.LIST)
    summary = permissions.can(viewer, permissions.PARTICIPANT_CARD, activity, write=False)
    if not (full or summary):
        raise Http404
    rows = Enrolment.objects.filter(activity=activity, pk=enrolment_id)
    rows = rows.exclude(status__in=Enrolment.ENDED).select_related("person__member__type")
    if scope_for(viewer, permissions.PARTICIPANTS) == SCOPE_OWN_SESSIONS:
        rows = rows.filter(status=S.CONFIRMED)  # com la llista: l'instructor, només els confirmats
    row = rows.first()
    member = row and getattr(row.person, "member", None)
    if not member:
        raise Http404
    held = None
    if summary or permissions.can(viewer, permissions.CERTIFICATIONS, write=False):
        held = [str(c) for c in certifications.of(row.person)]
    return ParticipantCard(
        name=_name(row.person), member_pk=member.pk if full else None,
        member_type=member.type.name,
        certifications=held, requirements=requirements.check(activity, row.person).checks,
    )  # fmt: skip


def participants_report(activity, *, viewer, request=None) -> tuple[list[str], list[list]]:
    """Capçaleres i files de l'informe de participants que `viewer` pot veure."""
    headers, body, *_rest = participants_table(activity, viewer=viewer, request=request)
    return headers, body


def participants_csv(activity, *, viewer, request=None) -> bytes:
    headers, rows = participants_report(activity, viewer=viewer, request=request)
    content = to_csv(headers, rows)
    audit.record(
        PARTICIPANTS_EXPORTED, actor=viewer, target=activity,
        details={"rows": len(rows), "sha256": hashlib.sha256(content).hexdigest()},
        request=request,
    )  # fmt: skip
    return content


@dataclass(frozen=True)
class Occupancy:
    activity: Activity
    occupied: int
    free: int
    waiting: int
    percent: int


def _visible_activities(viewer):
    rows = Activity.objects.exclude(status=A.DRAFT).order_by("-starts_on", "-id")
    if scope_for(viewer, permissions.REPORTS) == SCOPE_OWN_SESSIONS:
        rows = rows.filter(
            sessions__instructors=viewer.person_id, sessions__cancelled=False
        ).distinct()
    return rows


def occupancy(*, viewer) -> list[Occupancy]:
    """Places ocupades, lliures i en llista d'espera de cada activitat publicada que `viewer`
    pot veure. Només recomptes: cap dada de cap persona."""
    permissions.require(viewer, permissions.REPORTS, write=False)
    out = []
    for activity in _visible_activities(viewer).filter(traits.having("has_enrolment")):
        taken = enrolments.occupied(activity)
        out.append(
            Occupancy(
                activity=activity,
                occupied=taken,
                free=max(0, activity.max_places - taken),
                waiting=enrolments.waitlist(activity).count(),
                percent=round(100 * taken / activity.max_places) if activity.max_places else 0,
            )
        )
    return out


def occupancy_csv(*, viewer) -> bytes:
    headers = [_("Activitat"), _("Data d'inici"), _("Estat"), _("Places"), _("Ocupades"),
               _("Lliures"), _("En llista d'espera"), _("Ocupació (%)")]  # fmt: skip
    rows = [
        [row.activity.title, row.activity.starts_on.strftime("%d/%m/%Y"),
         row.activity.get_status_display(), row.activity.max_places, row.occupied, row.free,
         row.waiting, row.percent]
        for row in occupancy(viewer=viewer)
    ]  # fmt: skip
    return to_csv([str(h) for h in headers], rows)


def schedule(activity, *, viewer, request=None) -> dict:
    """L'horari per imprimir: les sessions (curs) o el programa del dia (sortida), amb l'hora i
    el lloc. Cap nom de persona."""
    permissions.require(viewer, permissions.REPORTS, activity, write=False, request=request)
    course = activity.kind == Activity.Kind.COURSE
    return {
        "activity": activity.title,
        "generated_on": timezone.localdate(),
        "sessions": [
            {"kind": s.get_kind_display(), "starts_at": s.starts_at, "ends_at": s.ends_at,
             "place": s.place.name if s.place_id else ""}
            for s in activity.sessions.filter(cancelled=False).select_related("place")
            .order_by("starts_at", "id")
        ] if course else [],
        "blocks": [
            {"label": b.label, "starts_at": b.starts_at, "ends_at": b.ends_at,
             "place": b.place.name if b.place_id else "", "responsible": b.responsible_label}
            for b in activity.programme_blocks.select_related("place").order_by("starts_at", "id")
        ] if not course else [],
    }  # fmt: skip
