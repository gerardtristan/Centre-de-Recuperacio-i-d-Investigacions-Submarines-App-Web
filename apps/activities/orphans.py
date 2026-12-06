"""Activitats i sessions sense responsable (T-RP-02b; RN-RP-12, CA-RP-11). Només lectura: el nucli
les llista a «Sense responsable» (`apps.core.orphans`).

- **Activitat:** encara editable (`states.EDITABLE_STATUSES`) i la persona responsable ja no té
  cap compte amb AC7 (`forms.responsible_people`, la mateixa llista on es tria).
- **Sessió:** futura, no cancel·lada, d'una activitat viva, i cap dels seus instructors no té el
  rol d'instructor (també la que no en té cap; L-M02-05, decisió 101).

Les acabades, tancades o cancel·lades no hi surten: ja no s'hi pot canviar el responsable
(P-801)."""

from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

from . import sessions, states
from .forms import responsible_people
from .models import Activity


def orphan_rows(now=None) -> list[dict]:
    activities = (
        Activity.objects.filter(status__in=states.EDITABLE_STATUSES)
        .exclude(responsible__in=responsible_people())
        .select_related("responsible")
        .order_by("starts_on", "pk")
    )
    rows = [
        {
            "kind": _("Activitat"),
            "title": activity.title,
            "status": activity.get_status_display(),
            "responsible": str(activity.responsible),
            "url": reverse("administration:activity_edit", args=[activity.pk]),
            "link": _("Canvia el responsable"),
        }
        for activity in activities
    ]
    orphan_sessions = (
        sessions._future_sessions(now or timezone.now())
        .exclude(instructors__in=sessions.instructor_people())
        .select_related("activity")
        .order_by("starts_at", "pk")
    )
    rows += [
        {
            "kind": _("Sessió"),
            # `str(session)` escriu l'hora en UTC; aquí, la local.
            "title": f"{session.activity.title} "
            f"({date_format(timezone.localtime(session.starts_at), 'd/m/Y H:i')})",
            "status": session.activity.get_status_display(),
            "responsible": _("Cap instructor amb el rol"),
            "url": reverse("administration:activity_detail", args=[session.activity_id]),
            "link": _("Posa-hi un instructor"),
        }
        for session in orphan_sessions
    ]
    return rows
