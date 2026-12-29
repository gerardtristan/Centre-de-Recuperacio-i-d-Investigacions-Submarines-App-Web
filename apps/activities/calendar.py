"""El calendari de l'administració: una setmana o un dia, amb els xocs (ENC-165, decisió 134).

- **Què hi surt.** Amb AC7, totes les sessions i, dels dies que no en tenen cap, les activitats que
  no són un curs; també els esborranys. Sense AC7 i amb AC9, l'instructor: només les sessions on
  fa classe, sense cap esborrany. El que és cancel·lat no hi surt mai.
- **Xocs:** un instructor, un lloc o una peça que fan falta a dues bandes alhora. Avisen i prou. Els
  de les peces els dona el 03 (RN-M03-02), a qui té MT7. Dues sessions de la mateixa
  activitat poden compartir lloc. Una activitat d'un sol dia ocupa el seu programa; si no en té, o
  si dura més d'un dia, el dia sencer (P-1330).
- **Abast d'objecte.** L'instructor hi veu els xocs entre sessions seves; d'un company o d'una
  activitat d'altri no en surt res, ni el nom ni que hi sigui.

El nombre de consultes no depèn de quantes activitats hi ha."""

import datetime
from dataclasses import dataclass, field
from itertools import combinations

from django.db.models import Count
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import has_perm

from . import extensions, traits
from .models import Activity, Enrolment, Session
from .permissions import ATTENDANCE, MANAGE, PARTICIPANTS

DAY = datetime.timedelta(days=1)
COURSE = Activity.Kind.COURSE
S = Activity.Status


@dataclass
class Entry:
    """Una sessió o, sense sessió, un dia d'una activitat."""

    activity: Activity
    session: Session | None
    day: datetime.date
    start: datetime.datetime
    end: datetime.datetime
    hours: str
    clashes: list[str] = field(default_factory=list)

    @property
    def title(self) -> str:
        if self.session is None:
            return self.activity.title
        return session_title(self.session)

    @property
    def place(self) -> str:
        return self.session.place.name if self.session else self.activity.place_name

    @property
    def teachers(self) -> dict[int, str]:
        people = self.session.instructors.all() if self.session else ()
        return {p.pk: person_name(p) for p in sorted(people, key=person_name)}


def person_name(person) -> str:
    return f"{person.first_name} {person.last_name}".strip()


def session_title(session) -> str:
    return f"{session.activity.title}: {session.get_kind_display().lower()}"


def _moment(day, time=datetime.time.min) -> datetime.datetime:
    return timezone.make_aware(datetime.datetime.combine(day, time))


def _span(first, last) -> str:
    if first == last:
        return f"{first:%d/%m}"
    return _("del %(first)s al %(last)s") % {"first": f"{first:%d/%m}", "last": f"{last:%d/%m}"}


class Calendar:
    """El que `account` pot veure entre `start` i `end`. Sense AC7 ni AC9, `allowed` és fals."""

    def __init__(self, account, start, end, *, permissions):
        self.account, self.start, self.end, self.permissions = account, start, end, permissions
        self.manages = has_perm(account, MANAGE, permissions=permissions)
        self.allowed = self.manages or has_perm(account, ATTENDANCE, permissions=permissions)
        self.sees_material = False
        self.entries = self._entries() if self.allowed else []
        self.clashes = self._clashes() if self.allowed else []

    def _entries(self) -> list[Entry]:
        sessions = Session.objects.filter(
            cancelled=False, starts_at__date__range=(self.start, self.end)
        ).exclude(activity__status=S.CANCELLED)
        if not self.manages:
            sessions = sessions.filter(instructors=self.account.person_id)
            sessions = sessions.exclude(activity__status=S.DRAFT)
        related = sessions.select_related("activity__outing_type", "place")
        found = []
        for session in related.prefetch_related("instructors"):
            start, end = timezone.localtime(session.starts_at), timezone.localtime(session.ends_at)
            hours = f"{start:%H:%M}–{end:%H:%M}"
            found.append(Entry(session.activity, session, start.date(), start, end, hours))
        if self.manages:
            found += self._activity_days({(e.activity.pk, e.day) for e in found})
        return sorted(found, key=lambda e: (e.start, e.title))

    def _activity_days(self, with_session) -> list[Entry]:
        activities = (
            Activity.objects.filter(starts_on__lte=self.end, ends_on__gte=self.start)
            .exclude(kind=COURSE)
            .exclude(status=S.CANCELLED)
            .select_related("outing_type", "place", "responsible")
            .prefetch_related("programme_blocks")
        )
        found = []
        for activity in activities:
            day = max(activity.starts_on, self.start)
            while day <= min(activity.ends_on, self.end):
                if (activity.pk, day) not in with_session:
                    found.append(Entry(activity, None, day, *_programme(activity, day)))
                day += DAY
        return found

    def url(self, activity, session=None) -> str:
        """La fitxa de l'activitat, amb AC7; si no, la llista d'una sessió seva (AC9)."""
        if self.manages:
            return reverse("administration:activity_detail", args=[activity.pk])
        session = session or next(e.session for e in self.entries if e.activity.pk == activity.pk)
        return reverse("administration:attendance_roll_session", args=[activity.pk, session.pk])

    def _clashes(self) -> list[dict]:
        teachers, places = {}, {}
        for entry in self.entries:
            for pk, name in entry.teachers.items():
                if self.manages or pk == self.account.person_id:
                    teachers.setdefault(pk, (name, []))[1].append(entry)
            if entry.place:  # pel nom: el d'una activitat que no és de busseig és un text lliure
                places.setdefault(entry.place.casefold(), (entry.place, []))[1].append(entry)
        found = []
        for who, entries in teachers.values():
            text = _("%(who)s també és a «%(title)s» (%(hours)s)")
            found += self._overlaps(who, _("Instructor"), text, combinations(entries, 2))
        for who, entries in places.values():
            pairs = [(a, b) for a, b in combinations(entries, 2) if a.activity != b.activity]
            text = _("%(who)s també és el lloc de «%(title)s» (%(hours)s)")
            found += self._overlaps(who, _("Lloc"), text, pairs)
        found += self._material()
        return [clash for _when, clash in sorted(found, key=lambda pair: pair[0])]

    def _overlaps(self, who, kind, text, pairs) -> list[tuple]:
        """Els parells que coincideixen en alguna hora, amb el moment, per ordenar-los."""
        found = []
        for a, b in pairs:
            start, end = max(a.start, b.start), min(a.end, b.end)
            if start >= end:
                continue
            for one, other in ((a, b), (b, a)):
                told = {"who": who, "title": other.title, "hours": other.hours}
                one.clashes.append(text % told)
            when = date_format(start, "l d/m").lower()
            if end - start < DAY:
                hours = {"day": when, "start": f"{start:%H:%M}", "end": f"{end:%H:%M}"}
                when = _("%(day)s, de %(start)s a %(end)s") % hours
            sessions = [
                {"titol": e.title, "url": self.url(e.activity, e.session), "hores": e.hours}
                for e in (a, b)
            ]
            row = {"qui": who, "mena": kind, "quan": when, "sessions": sessions}
            found.append((start, row | {"activitats": {a.activity.pk, b.activity.pk}}))
        return found

    def _material(self) -> list[tuple]:
        material, found = extensions.calendar_material(), []
        if material is None:
            return found
        clashes = material.clashes(self.account, self.start, self.end, permissions=self.permissions)
        self.sees_material = clashes is not None
        for clash in clashes or ():
            if not self.manages and not all(self._entries_of(*side) for side in clash.sides):
                continue
            for side, (other, _session) in zip(clash.sides, reversed(clash.sides), strict=True):
                for entry in self._entries_of(*side):
                    if clash.first <= entry.day <= clash.last:
                        text = _("%(who)s també és per a «%(title)s»")
                        entry.clashes.append(text % {"who": clash.name, "title": other.title})
            sessions = [
                {
                    "titol": activity.title,
                    "url": self.url(activity, session),
                    "hores": _span(activity.starts_on, activity.ends_on)
                    if session is None
                    else f"{timezone.localtime(session.starts_at):%d/%m, %H:%M}",
                }
                for activity, session in clash.sides
            ]
            when = _span(clash.first, clash.last)
            row = {"qui": clash.name, "mena": _("Material"), "quan": when, "sessions": sessions}
            row["activitats"] = {activity.pk for activity, _session in clash.sides}
            found.append((_moment(clash.first), row))
        return found

    def _entries_of(self, activity, session) -> list[Entry]:
        return [
            e for e in self.entries
            if e.activity == activity and (session is None or e.session == session)
        ]  # fmt: skip

    def sees_enrolled(self, entry) -> bool:
        """Quanta gent hi va i l'enllaç a la llista: AC8, també amb «les seves sessions»."""
        scope = self.permissions.get(PARTICIPANTS)
        if scope == SCOPE_OWN_SESSIONS:
            return self.account.person_id in entry.teachers
        return scope is not None


def _programme(activity, day) -> tuple:
    """(Comença, acaba, hores) d'un dia sense sessions."""
    start, end = _moment(day), _moment(day + DAY)
    if activity.starts_on != activity.ends_on:
        return start, end, _span(activity.starts_on, activity.ends_on)
    blocks = activity.programme_blocks.all()
    if not blocks:
        return start, end, _("Sense horari")
    first = min(block.starts_at for block in blocks)
    last = max(block.ends_at or block.starts_at for block in blocks)
    if first == last:  # només se'n sap l'inici
        return _moment(day, first), end, f"{first:%H:%M}"
    return _moment(day, first), _moment(day, last), f"{first:%H:%M}–{last:%H:%M}"


def confirmed(entries) -> dict[int, int]:
    """Inscrits confirmats per activitat, sense cap nom."""
    rows = Enrolment.objects.filter(
        activity__in={e.activity.pk for e in entries}, status=Enrolment.Status.CONFIRMED
    )
    return dict(rows.values_list("activity").annotate(n=Count("pk")))


def shown(calendar, entry) -> dict:
    """El que en pinten la setmana i el dia (`templates/core/calendari/`)."""
    course = entry.activity.kind == COURSE
    people = ""
    if calendar.manages:
        people = ", ".join(entry.teachers.values())
        if entry.session is None:
            people = _("%(name)s (responsable)") % {"name": person_name(entry.activity.responsible)}
    return {
        "titol": entry.title,
        "url": calendar.url(entry.activity, entry.session),
        "tipus": "curs" if course else "activitat",
        "tipus_nom": entry.activity.get_kind_display()
        if course
        else entry.activity.outing_type.name,
        "hores": entry.hours,
        "lloc": entry.place,
        "instructors": people,
        "xoc": bool(entry.clashes),
        "xocs": entry.clashes,
    }


def enrolled(calendar, entry, counts) -> dict:
    """Quants inscrits té. Una classe de reforç és d'un sol alumne: no en diu cap."""
    group = entry.session is None or entry.session.reinforcement_for_id is None
    if not (
        group and traits.has(entry.activity, "has_enrolment") and calendar.sees_enrolled(entry)
    ):
        return {}
    url = reverse("administration:activity_participants", args=[entry.activity.pk])
    return {"inscrits": counts.get(entry.activity.pk, 0), "inscrits_url": url}
