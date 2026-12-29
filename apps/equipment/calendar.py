"""El material al calendari de l'administració (ENC-165): què surt i què torna un dia, i les peces
del club que fan falta a dos llocs els mateixos dies. Es registra al 02 amb
`extensions.register_calendar_material`; cap nom de participant en surt.

Una peça no pot ser mai a dues activitats: ho impedeix la base de dades (RN-M03-02). El xoc és el
d'una peça que, en canviar les dates, ja era d'algú altre: la prevista es queda sense dies i la
lliurada conserva els vells (`assignments.follow_dates`)."""

from django.db.backends.postgresql.psycopg_any import DateRange
from django.db.models import Count, Q
from django.utils import timezone

from apps.activities.extensions import CalendarMaterial, MaterialClash
from apps.activities.models import Session
from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import scope_for

from .assignments import DELIVERED, ONE_DAY, ORIGIN, period_of
from .detail import PARTICIPANTS
from .models import EquipmentAssignment

STATUS = EquipmentAssignment.Status


def _visible(account, permissions):
    """Les assignacions que el compte pot veure. Demana MT7; amb «les seves sessions», només les
    d'on fa classe. Sense el permís, `None`."""
    scope = scope_for(account, PARTICIPANTS, permissions=permissions)
    if scope is None:
        return None
    if scope != SCOPE_OWN_SESSIONS:
        return EquipmentAssignment.objects.all()
    taught = Session.objects.filter(cancelled=False, instructors=account.person_id)
    return EquipmentAssignment.objects.filter(
        Q(session__isnull=True, activity__in=taught.values("activity")) | Q(session__in=taught)
    )


def day_material(account, day, *, permissions=None) -> dict | None:
    """El material del club i el llogat que surt (primer dia) i que torna (últim), per activitat,
    del que el compte pot veure (`_visible`). Sense el permís, `None`."""
    rows = _visible(account, permissions)
    if rows is None:
        return None
    rows = rows.exclude(origin=ORIGIN.OWN).exclude(status__in=(STATUS.NOT_USED, STATUS.CANCELLED))

    def listed(**edge):
        found = rows.filter(Q(session__isnull=True, **edge) | Q(session__starts_at__date=day))
        found = found.values("activity", "activity__title", "equipment_type__name")
        found = found.annotate(n=Count("pk")).order_by("activity__title", "equipment_type__name")
        return [
            {
                "nom": f"{row['equipment_type__name']} × {row['n']}",
                "per": row["activity__title"],
            }
            for row in found
        ]

    return {"surt": listed(activity__starts_on=day), "torna": listed(activity__ends_on=day)}


def reserved(account, activity, *, permissions=None) -> list[str] | None:
    """El material del club i el llogat previst o lliurat d'una activitat, per tipus."""
    rows = _visible(account, permissions)
    if rows is None:
        return None
    rows = rows.filter(activity=activity, status__in=EquipmentAssignment.LIVE)
    rows = rows.exclude(origin=ORIGIN.OWN).values_list("equipment_type__name")
    found = rows.annotate(n=Count("pk")).order_by("equipment_type__name")
    return [f"{name} × {n}" for name, n in found]


def _held(row) -> DateRange:
    """Els dies que la peça de `row` no és lliure (`assignments.busy`); si s'ha quedat sense dies,
    els que li caldrien."""
    if row.period.isempty:
        return period_of(row.activity, row.session)
    if row.status == DELIVERED:
        given = timezone.localdate(row.delivered_at)
        return DateRange(min(given, row.period.lower), row.period.upper)
    return row.period


def clashes(account, start, end, *, permissions=None) -> list[MaterialClash] | None:
    """Les peces que falten a una activitat perquè són d'una altra, entre `start` i `end`, si el
    compte pot veure els dos costats (`_visible`). Sense el permís, `None`."""
    rows = _visible(account, permissions)
    if rows is None:
        return None
    live = rows.filter(item__isnull=False, status__in=EquipmentAssignment.LIVE)
    live = live.select_related("item__type", "activity", "session")
    near = live.filter(
        Q(session__isnull=True, activity__starts_on__lte=end, activity__ends_on__gte=start)
        | Q(session__starts_at__date__range=(start, end))
    )
    stuck = [row for row in near if row.period != period_of(row.activity, row.session)]
    others = list(live.filter(item__in={row.item_id for row in stuck})) if stuck else []
    found, seen = [], set()
    for row in stuck:
        wanted = period_of(row.activity, row.session)
        for other in others:
            pair = frozenset((row.pk, other.pk))
            if other.item_id != row.item_id or other.pk == row.pk or pair in seen:
                continue
            held = _held(other)
            first = max(wanted.lower, held.lower, start)
            last = min(wanted.upper - ONE_DAY, held.upper - ONE_DAY, end)
            if first <= last:
                seen.add(pair)
                name = f"{row.item.type.name} {row.item.code}"
                sides = ((row.activity, row.session), (other.activity, other.session))
                found.append(MaterialClash(name, first, last, sides))
    return found


MATERIAL = CalendarMaterial(day=day_material, reserved=reserved, clashes=clashes)
