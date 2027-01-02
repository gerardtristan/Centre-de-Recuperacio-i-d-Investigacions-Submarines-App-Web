"""Passar llista i incidències (T-M02-16, part de servei; P-M02-E; RN-M02-17; CA-M02-16 i
CA-M02-17; AC9; C3).

- **Qui.** Qui té AC9. Amb l'abast «les seves sessions» (l'instructor), només les sessions on fa
  classe: fora, «no trobat» i l'intent queda al registre (CA-M02-16). Una sortida no té sessions:
  la llista del dia es comprova sobre l'activitat.
- **Què es veu** (C3; M02-4, «Per objecte»): dels inscrits **confirmats**, nom, titulacions i,
  només amb LC10 sobre la sessió o l'activitat (RN-M06-22, ENC-032), si la llicència és vigent el
  dia: l'instructor, sí o no («en tràmit» és no); la resta, també «en tràmit». Qui té AC9 sobre
  totes les activitats veu, a més, els pendents de pagament, a part, perquè ho resolgui (P-M02-E
  pas 4); l'instructor no. Cap correu, telèfon, document ni pagament.
- **Marcar** (`mark`): present o absent, per sessió (curs) o pel dia (sortida). És **idempotent**:
  tornar a enviar la mateixa marca no crea res ni escriu al registre (CA-M02-17: el mòbil la
  reenvia sola quan torna la cobertura). Corregir-la sí que queda al registre, amb el valor
  anterior.
- **Menors sense autorització** (ENC-054; P-1053 B; RN-M02-69): surten amb «Falta l'autorització»
  i no es poden marcar com a presents fins que es registra (`guardians.authorise`); absents, sí.
- **Incidències** (`add_incident`): només operatives. Només s'hi afegeixen. **Mai dades de salut**
  (RN-M02-17): ho diu el text d'ajuda (`INCIDENT_HELP`); un accident segueix el protocol del club
  fora de la plataforma.

**Concrecions d'implementació** (dins de les regles; al diari de la T-M02-16)

- Només es passa llista d'una activitat publicada que no s'ha cancel·lat (ni tancat), i no abans
  del dia de la sessió (o del primer dia de la sortida).
- Només es marca qui té la inscripció confirmada.
- L'assistència d'una sortida de més d'un dia és una sola marca (M02-6: «el dia de la sortida»).

**Fora d'aquesta peça:** la pantalla del mòbil amb el reintent (vistes i plantilles, amb la ruta
`/gestio/activitats/{id}/llista`), les classes de reforç (T-M02-18) i l'avaluació (T-M02-17).
"""

import datetime
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef, Q, Subquery
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import audit, business_settings
from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import scope_for
from apps.licences import services as licences

from . import certifications, guardians, permissions
from .models import Activity, Attendance, Enrolment, Incident

S = Enrolment.Status
A = Activity.Status
MARKED = "activities.attendance.marked"
INCIDENT_ADDED = "activities.incident.added"
ROLL_STATUSES = (A.OPEN, A.REGISTRATION_CLOSED, A.IN_PROGRESS, A.DONE)
MAX_INCIDENT = Incident._meta.get_field("description").max_length
UNAUTHORISED = gettext_lazy(
    "Falta l'autorització: encara no es pot marcar com a assistent. La registra el taulell o el "
    "responsable de l'activitat, a «Participants»."
)
INCIDENT_HELP = gettext_lazy(
    "Només dades operatives. Sense dades de salut: un accident segueix el protocol del club."
)


@dataclass(frozen=True)
class RollRow:
    enrolment_id: int
    name: str
    certifications: tuple[str, ...]
    licence: str | None  # `licences.ParticipantStatus`; None = sense LC10
    present: bool | None  # None = encara no s'ha marcat
    unauthorised: bool = False  # RN-M02-69


@dataclass(frozen=True)
class Roll:
    activity: Activity
    session: object
    can_record: bool
    rows: tuple[RollRow, ...] = field(default=())
    unpaid: tuple[RollRow, ...] = field(default=())  # buit per a l'abast «les seves sessions»
    shows_licence: bool = False  # LC10

    @property
    def present(self) -> int:
        return sum(1 for row in self.rows if row.present)

    @property
    def unauthorised(self) -> bool:
        return any(row.unauthorised for row in (*self.rows, *self.unpaid))

    @property
    def unmarked(self) -> int:
        return sum(1 for row in self.rows if row.present is None)


def _target(activity, session):
    """L'objecte sobre el qual es comprova l'abast: la sessió, si n'hi ha; si no, l'activitat."""
    return session if session is not None else activity


def _check_session(activity, session) -> None:
    if activity.kind == Activity.Kind.COURSE:
        if session is None or session.activity_id != activity.pk:
            raise Http404
        if session.cancelled:
            raise ValidationError(_("Aquesta sessió està cancel·lada: no se'n passa llista."))
    elif session is not None:
        raise Http404


def day_of(activity, session):
    """El dia de la llista: el de la sessió o el primer de la sortida."""
    return timezone.localdate(session.starts_at) if session is not None else activity.starts_on


def can_record_now(activity, session, today=None) -> bool:
    today = today or timezone.localdate()
    return activity.status in ROLL_STATUSES and day_of(activity, session) <= today


def roll_url(activity, session=None) -> str:
    """On es passa la llista d'una sessió. La d'una sortida és una de sola, la de l'activitat."""
    if session is not None and activity.kind == Activity.Kind.COURSE:
        return reverse("administration:attendance_roll_session", args=[activity.pk, session.pk])
    return reverse("administration:attendance_roll", args=[activity.pk])


def unrecorded_sessions(account, now=None, *, own=False):
    """Les sessions ja acabades sense cap marca (ENC-029), de la més antiga a la més nova, amb el
    mateix abast que «Passar llista»: l'instructor, només les seves. Sense cap inscripció confirmada
    no hi ha ningú per marcar, i en una activitat tancada ja no es passa llista. D'una sortida, que
    té una sola llista, només la primera sessió. Amb `own`, les que dona la persona del compte,
    encara que tingui AC9 de totes (MAN-91)."""
    enrolled = Enrolment.objects.filter(activity=OuterRef("activity"), status=S.CONFIRMED)
    marks = Attendance.objects.filter(enrolment__activity=OuterRef("activity"))
    rows = permissions.sessions_for(account, permissions.ATTENDANCE, write=False)
    if own:
        rows = rows.filter(instructors=account.person_id)
    rows = rows.filter(
        Exists(enrolled),
        ~Exists(marks.filter(Q(session=OuterRef("pk")) | Q(session=None))),
        cancelled=False,
        ends_at__lt=now or timezone.now(),
        activity__status__in=ROLL_STATUSES,
    ).order_by("starts_at", "pk")
    first = rows.filter(activity=OuterRef("activity")).values("pk")[:1]
    return rows.filter(Q(activity__kind=Activity.Kind.COURSE) | Q(pk=Subquery(first)))


def unrecorded_count(account) -> int:
    """Cua de feina de l'Inici de l'instructor (ENC-029): només les seves. Sense AC9, 0."""
    return unrecorded_sessions(account, own=True).count()


def coming_sessions(account, now=None):
    """Les sessions que dona la persona del compte, d'ara fins als dies de VC-99 (MAN-91), també la
    que ja ha començat i no ha acabat. Només les seves, encara que tingui AC9 de totes."""
    now = now or timezone.now()
    days = datetime.timedelta(days=business_settings.get(business_settings.WORK_QUEUE_DAYS))
    return (
        permissions.sessions_for(account, permissions.ATTENDANCE, write=False)
        .filter(
            instructors=account.person_id,
            cancelled=False,
            ends_at__gte=now,
            starts_at__date__lte=timezone.localdate(now) + days,
            activity__status__in=ROLL_STATUSES,
        )
        .order_by("starts_at", "pk")
    )


def roll(activity, session=None, *, viewer, today=None, request=None) -> Roll:
    """La llista per passar: «no trobat» sense AC9 o fora de l'abast (i queda al registre)."""
    target = _target(activity, session)
    permissions.require(viewer, permissions.ATTENDANCE, target, write=False, request=request)
    _check_session(activity, session)
    limited = scope_for(viewer, permissions.ATTENDANCE) == SCOPE_OWN_SESSIONS
    marks = dict(
        Attendance.objects.filter(enrolment__activity=activity, session=session).values_list(
            "enrolment_id", "present"
        )
    )
    statuses = (S.CONFIRMED,) if limited else (S.CONFIRMED, S.PENDING_PAYMENT)
    enrolled = (
        Enrolment.objects.filter(activity=activity, status__in=statuses)
        .select_related("person", "activity", "guardian")
        .order_by("person__last_name", "person__first_name", "id")
    )
    # LC10 (RN-M06-22): qui mira decideix què se'n veu; sense el permís, cap columna.
    seen = licences.participant_statuses(
        viewer, [row.person for row in enrolled], day_of(activity, session), context=target
    )
    rows, unpaid = [], []
    for row in enrolled:
        person = row.person
        item = RollRow(
            enrolment_id=row.pk,
            name=f"{person.first_name} {person.last_name}".strip(),
            certifications=tuple(str(c) for c in certifications.of(person)),
            licence=seen and seen[person.pk],
            present=marks.get(row.pk),
            unauthorised=guardians.unauthorised(row),
        )
        (rows if row.status == S.CONFIRMED else unpaid).append(item)
    return Roll(
        activity=activity,
        session=session,
        can_record=can_record_now(activity, session, today)
        and permissions.can(viewer, permissions.ATTENDANCE, target),
        rows=tuple(rows),
        unpaid=tuple(unpaid),
        shows_licence=seen is not None,
    )


def mark(enrolment, session=None, *, present, by, today=None, request=None) -> Attendance:
    """Marca una persona present o absent. Idempotent: la mateixa marca dues vegades no canvia
    res. L'abast es comprova abans d'obrir la transacció, perquè l'intent quedi al registre."""
    activity = enrolment.activity
    permissions.require(by, permissions.ATTENDANCE, _target(activity, session), request=request)
    _check_session(activity, session)
    if not isinstance(present, bool):
        raise ValidationError(_("Cal dir si hi és o no hi és."))
    if not can_record_now(activity, session, today):
        raise ValidationError(_("Encara no es pot passar llista d'aquesta activitat."))
    with transaction.atomic():
        row = Enrolment.objects.select_for_update().get(pk=enrolment.pk)
        if row.status != S.CONFIRMED:
            raise ValidationError(_("Només es passa llista de qui té la inscripció confirmada."))
        current = Attendance.objects.filter(enrolment=row, session=session).first()
        if current is not None and current.present == present:
            return current
        if present and guardians.unauthorised(row):  # RN-M02-69
            raise ValidationError(UNAUTHORISED)
        old = current.present if current is not None else None
        current = current or Attendance(enrolment=row, session=session)
        current.present = present
        current.recorded_by = by
        current.recorded_at = timezone.now()
        current.save()
        audit.record(
            MARKED,
            actor=by,
            target=current,
            field="present",
            old=old,
            new=present,
            details={"enrolment": row.pk, "session": session.pk if session else None},
            request=request,
        )
        return current


def incidents(activity, session=None, *, viewer, request=None):
    """Les incidències d'una activitat (o d'una sessió), de la més nova a la més antiga."""
    permissions.require(
        viewer, permissions.ATTENDANCE, _target(activity, session), write=False, request=request
    )
    rows = Incident.objects.filter(activity=activity).select_related("session")
    return rows.filter(session=session) if session is not None else rows


def add_incident(activity, *, by, kind, description, session=None, request=None) -> Incident:
    """Afegeix una incidència operativa. Sense dades de salut (RN-M02-17)."""
    permissions.require(by, permissions.ATTENDANCE, _target(activity, session), request=request)
    if session is not None and session.activity_id != activity.pk:
        raise Http404
    if activity.status not in ROLL_STATUSES:
        raise ValidationError(_("No es poden registrar incidències d'aquesta activitat."))
    if kind not in Incident.Kind.values:
        raise ValidationError(_("Classe d'incidència desconeguda."))
    description = (description or "").strip()
    if not description:
        raise ValidationError(_("Cal descriure la incidència."))
    if len(description) > MAX_INCIDENT:
        raise ValidationError(
            _("La descripció no pot passar de %(max)s caràcters.") % {"max": MAX_INCIDENT}
        )
    with transaction.atomic():
        incident = Incident.objects.create(
            activity=activity,
            session=session,
            kind=kind,
            description=description,
            recorded_by=by,
            recorded_at=timezone.now(),
        )
        # Sense la descripció: el registre no ha de repetir text lliure.
        audit.record(
            INCIDENT_ADDED,
            actor=by,
            target=incident,
            details={"activity": activity.pk, "kind": kind},
            request=request,
        )
    return incident


def participants(activity) -> int:
    """Participants d'una activitat per al 09 (RN-M09-10 i 13): qui té alguna marca de present;
    si encara no s'ha passat llista, les inscripcions confirmades. Només un nombre."""
    marked = Attendance.objects.filter(enrolment__activity=activity)
    if marked.exists():
        return marked.filter(present=True).values("enrolment").distinct().count()
    return Enrolment.objects.filter(activity=activity, status=S.CONFIRMED).count()


def attendance_for(person) -> list[dict]:
    """`activities.attendance_for` (M02-8): les activitats a què la persona ha assistit, amb els
    dies, per a «Les meves activitats» i la bitàcola del 12. Només dades de la mateixa persona:
    qui la crida respon de mostrar-les només a ella."""
    marks = (
        Attendance.objects.filter(enrolment__person=person, present=True)
        .select_related("enrolment__activity", "session")
        .order_by("enrolment__activity__starts_on", "session__starts_at", "id")
    )
    found: dict[int, dict] = {}
    for item in marks:
        activity = item.enrolment.activity
        entry = found.setdefault(activity.pk, {"activity": activity, "dates": []})
        day = day_of(activity, item.session)
        if day not in entry["dates"]:
            entry["dates"].append(day)
    return list(found.values())
