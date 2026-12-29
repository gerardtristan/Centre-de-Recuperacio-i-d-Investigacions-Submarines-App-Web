"""El que el 02 té programat, per al calendari dels camps de data (ENC-170; `apps/core/dates.py`).

Cada compte, només el que ja veu: amb AC7, totes les activitats; amb AC8 sencer o «Cons.», les
publicades, i amb «les seves sessions», les que fa. Sense cap dels dos, res. De les altres no se'n
diu ni que hi siguin."""

import datetime

from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import scope_for

from . import permissions
from .models import Activity, Session

DAY = datetime.timedelta(days=1)


def days(account, start, end):
    """Parelles `(dia, títol)`: cada sessió i cada dia d'una sortida, sense les cancel·lades."""
    activities = Activity.objects.exclude(status=Activity.Status.CANCELLED)
    sessions = permissions.sessions_for(account, permissions.PARTICIPANTS, write=False)
    if permissions.can(account, permissions.MANAGE, write=False):
        sessions = Session.objects.all()
    else:
        activities = activities.exclude(status=Activity.Status.DRAFT)
        if scope_for(account, permissions.PARTICIPANTS) in (None, SCOPE_OWN_SESSIONS):
            activities = activities.filter(sessions__in=sessions.filter(cancelled=False))
    sessions = sessions.filter(
        cancelled=False, activity__in=activities, starts_at__date__range=(start, end)
    )
    found = set(sessions.values_list("starts_at__date", "activity__title"))
    outings = activities.filter(
        kind=Activity.Kind.ACTIVITY, starts_on__lte=end, ends_on__gte=start
    ).distinct()
    for title, first, last in outings.values_list("title", "starts_on", "ends_on"):
        day = max(first, start)
        while day <= min(last, end):
            found.add((day, title))
            day += DAY
    return found
