"""El que espera qui gestiona les activitats (MAN-91, ENC-184): les files de «Cursos» i
«Activitats» amb el filtre «Per atendre», i quantes n'hi ha per a la cua de feina de l'Inici. La
xifra i la llista surten de la mateixa consulta. Cap persona: només activitats."""

from django.db.models import Count, Exists, F, OuterRef, Q
from django.utils import timezone

from . import permissions, sessions, states, traits
from .models import Activity, Enrolment

REVIEW, WAITING, SHORT = "per-revisar", "en-espera", "sense-instructors"
S = Activity.Status


def _of_activity(rows):
    return Exists(rows.filter(activity=OuterRef("pk")))


def rows(what, today=None):
    """- `REVIEW`: alguna inscripció viva amb requisits per revisar que ningú no ha acceptat.
    - `WAITING`: encara no ha començat i té places lliures i gent a la llista d'espera. També amb
      les inscripcions tancades: aleshores cap plaça no s'ofereix sola.
    - `SHORT`: alguna sessió futura amb menys instructors dels que calen (P-1383)."""
    live = Activity.objects.filter(status__in=states.EDITABLE_STATUSES)
    enrolments = Enrolment.objects.all()
    if what == REVIEW:
        waiting = enrolments.filter(
            status__in=Enrolment.LIVE, requirements_accepted_at__isnull=True
        ).exclude(requirements_warning="")
        return live.filter(_of_activity(waiting))
    if what == WAITING:
        taken = Count("enrolments", filter=Q(enrolments__status__in=Enrolment.OCCUPYING))
        return (
            live.filter(
                traits.having("has_enrolment"),
                _of_activity(enrolments.filter(status=Enrolment.Status.WAITLISTED)),
                status__in=(S.OPEN, S.REGISTRATION_CLOSED),
                starts_on__gt=today or timezone.localdate(),
            )
            .annotate(taken=taken)
            .filter(taken__lt=F("max_places"))
        )
    return live.filter(_of_activity(sessions.sessions_short_of_instructors()))


def count(account, what, kind) -> int:
    """Cua de feina de l'Inici. Sense AC7, 0."""
    if not permissions.can(account, permissions.MANAGE, write=False):
        return 0
    return rows(what).filter(kind=kind).count()
