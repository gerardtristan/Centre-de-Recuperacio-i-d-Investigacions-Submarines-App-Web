"""El quadrant de la setmana (ENC-171 (b); RN-M02-74): les sessions on falten instructors (en
tenen menys dels que calen, P-1383) i qui les podria donar. Mirar-lo o proposar no desa res.

- **Qui pot donar una sessió** (`Roster.blocks`): compleix la RN-M02-26 aquell dia, també si l'ajust
  VC-46 només avisa; té, verificada o d'un curs del club, la titulació que demana la fitxa del
  curs, si en demana cap
  (P-1384; la mateixa comparació que la RN-M02-27); ha dit que pot (`availability.state`: «no ho ha
  dit» no val); no en té cap altra a la mateixa hora; i respecta el descans (VC-95) i el màxim de la
  setmana (VC-96).
- **Proposta** (`propose`): primer que cap sessió no es quedi sense ningú; després, les sessions amb
  menys gent possible i, a cada una, qui té menys sessions aquell mes; si empaten, per nom. Si ningú
  no hi cap, mira de passar-ne una altra de la proposta a algú que la pugui fer. Amb les mateixes
  dades surt sempre la mateixa.
- **On no pot** (`why`): quines regles ho impedeixen, a qui, i què ho arreglaria.
- **Confirmar** (`confirm`): ho desa `reassign.confirm` (versió, bloquejos, requisits, registre i
  avisos) i, amb les persones encara bloquejades, es torna a mirar tot; si res no quadra, no es desa
  cap sessió.

El nombre de consultes no depèn de quantes sessions o instructors hi ha."""

import datetime
from collections import Counter

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import business_settings

from . import availability, certifications, permissions, reassign, sessions
from .availability import DAY, WEEK
from .calendar import person_name, session_title
from .models import Activity, InstructorAvailability, Session

REST_KEY = "activities.instructor_rest_hours"  # VC-95
MAX_KEY = "activities.instructor_max_sessions_week"  # VC-96; 0, sense límit
REQUIREMENTS, LEVEL, CANNOT, BUSY, REST, FULL, UNSAID = (
    "requirements", "level", "cannot", "busy", "rest", "full", "unsaid",
)  # fmt: skip
MAX_STEPS = 5_000  # el límit de temps: comptar passos dona sempre el mateix; un rellotge, no


def _month(session):
    return timezone.localtime(session.starts_at).strftime("%Y-%m")


def level_asked(session):
    """La titulació d'instructor que demana la fitxa del curs, o `None` (P-1384)."""
    entry = session.activity.catalogue_entry
    return entry and entry.instructor_level


def missing(session) -> int:
    """Quants instructors falten a la sessió (P-1383)."""
    return session.instructors_needed - len(session.instructors.all())


class Roster:
    """La setmana que comença `monday`, amb tot el que cal per decidir ja llegit."""

    def __init__(self, monday, *, now=None):
        self.monday, sunday = monday, monday + 6 * DAY
        self.days = [monday + n * DAY for n in range(7)]
        self.people = list(sessions.instructor_people().order_by("first_name", "last_name", "pk"))
        self.rest = datetime.timedelta(hours=business_settings.get(REST_KEY))
        self.maximum = business_settings.get(MAX_KEY)
        self.problems = sessions.instructors_problems(self.people, self.days)
        self.levels = certifications.levels_that_count(self.people)
        self.said = {person.pk: [] for person in self.people}
        for row in InstructorAvailability.objects.filter(
            person__in=self.people, starts_on__lte=sunday + DAY
        ).order_by("starts_on", "pk"):
            self.said[row.person_id].append(row)
        # El mes sencer, per repartir la feina, i els dies del voltant, pel descans.
        start = min(monday.replace(day=1), monday - 3 * DAY)
        end = max((sunday.replace(day=1) + 31 * DAY).replace(day=1), sunday + 3 * DAY)
        self.lessons = {person.pk: [] for person in self.people}
        given = (
            Session.objects.filter(cancelled=False, starts_at__date__range=(start, end))
            .exclude(activity__status=Activity.Status.CANCELLED)
            .select_related("activity")
            .prefetch_related("instructors")
        )
        for session in given.order_by("starts_at", "pk"):
            for person in session.instructors.all():
                if person.pk in self.lessons:
                    self.lessons[person.pk].append(session)
        self.short = list(
            sessions.sessions_short_of_instructors(now)
            .filter(starts_at__date__range=(monday, sunday))
            .select_related("activity__catalogue_entry__instructor_level", "place")
            .prefetch_related("instructors")
            .order_by("starts_at", "pk")
        )
        self.can = {
            s.pk: [p for p in self._others(s) if self.blocks(p, s) is None] for s in self.short
        }

    def _others(self, session, proposed=()) -> list:
        """Els que no donen `session` ni s'hi han proposat."""
        there = {*session.instructors.all(), *proposed}
        return [person for person in self.people if person not in there]

    def in_week(self, session) -> bool:
        return self.monday <= timezone.localdate(session.starts_at) < self.monday + WEEK

    def blocks(self, person, session, extra=()) -> str | None:
        """La primera regla que impedeix que `person` doni `session`, o `None`. `extra`: les que ja
        se li proposen."""
        if self.problems[person.pk, timezone.localdate(session.starts_at)]:
            return REQUIREMENTS
        level = level_asked(session)
        held = self.levels[person.pk]
        if level and not certifications.level_held(person, level, certifications=held):
            return LEVEL
        said = availability.state(self.said[person.pk], session.starts_at, session.ends_at)
        if said == availability.CANNOT:
            return CANNOT
        others = [s for s in (*self.lessons[person.pk], *extra) if s.pk != session.pk]
        if any(reassign._overlap(session, other) for other in others):
            return BUSY
        if any(
            session.starts_at - other.ends_at < self.rest
            and other.starts_at - session.ends_at < self.rest
            for other in others
        ):
            return REST
        if self.maximum and sum(map(self.in_week, others)) >= self.maximum:
            return FULL
        return UNSAID if said == availability.UNSAID else None

    def propose(self) -> dict:
        """`{sessió: [persones]}`: qui podria cobrir els que falten a cada sessió."""
        given = {person.pk: [] for person in self.people}
        done, load = {}, Counter()
        for pk, lessons in self.lessons.items():
            load.update((pk, _month(session)) for session in lessons)
        steps = MAX_STEPS

        def put(session, person, times=1):
            load[person.pk, _month(session)] += times
            if times == 1:
                given[person.pk].append(session)
                done.setdefault(session, []).append(person)
            else:
                given[person.pk].remove(session)
                done[session].remove(person)

        def place(session, tried) -> bool:
            nonlocal steps
            # `can` ja ve per nom, i ordenar ho respecta si empaten.
            able = [p for p in self.can[session.pk] if p not in done.get(session, ())]
            able.sort(key=lambda p: load[p.pk, _month(session)])
            for person in able:
                if self.blocks(person, session, given[person.pk]) is None:
                    put(session, person)
                    return True
            for person in able:  # ningú no hi cap: mou-ne una altra de la proposta
                for other in list(given[person.pk]):
                    steps -= 1
                    if other in tried or steps < 0:
                        continue
                    rest = [s for s in given[person.pk] if s != other]
                    if self.blocks(person, session, rest) is not None:
                        continue
                    put(other, person, -1)
                    put(session, person)
                    tried.add(other)
                    if place(other, tried):
                        return True
                    put(session, person, -1)
                    put(other, person)
            return False

        seats = [
            (bool(have), len(self.can[s.pk]), s.starts_at, s.pk, s)
            for s in self.short
            for have in range(
                len(s.instructors.all()),
                min(s.instructors_needed, len(s.instructors.all()) + len(self.can[s.pk])),
            )
        ]
        for *_order, session in sorted(seats, key=lambda seat: seat[:-1]):
            place(session, {session})
        return {session: people for session, people in done.items() if people}

    def why(self, session, done) -> list[tuple[str, list[str]]]:
        """`(regla, noms)` del que impedeix cobrir `session` amb la proposta `done`. Qui ja la
        dona o s'hi proposa no hi surt."""
        found = {}
        for person in self._others(session, done.get(session, ())):
            extra = [s for s, chosen in done.items() if person in chosen]
            found.setdefault(self.blocks(person, session, extra), []).append(person_name(person))
        order = (UNSAID, BUSY, REST, FULL, CANNOT, LEVEL, REQUIREMENTS)
        return [(rule, found[rule]) for rule in order if rule in found]


def explained(rule, names, level=None) -> dict:
    """La regla, a qui atura i què ho arreglaria, en paraules. `level`: el que demana el curs."""
    texts = {
        UNSAID: (
            _("No han dit si poden"),
            _("Pregunta'ls-ho i apunta-ho a la seva disponibilitat."),
        ),
        BUSY: (
            _("Fan una altra sessió a la mateixa hora"),
            _("Canvia l'hora d'una de les dues, o qui dona l'altra."),
        ),
        REST: (
            _("No tindrien les hores de descans"),
            _("Separa més les sessions, o canvia el descans a Ajustos."),
        ),
        FULL: (
            _("Ja fan el màxim de sessions de la setmana"),
            _("Passa'n una a algú altre, o canvia el màxim a Ajustos."),
        ),
        CANNOT: (_("Han dit que no poden"), _("Canvia la sessió de dia o d'hora.")),
        LEVEL: (
            _("No els consta la titulació d'instructor que demana el curs, verificada o del club"),
            _(
                "Cal «%(level)s» o un nivell més alt: carrega'ls o verifica'ls la titulació, o "
                "canvia la que demana la fitxa del curs."
            )
            % {"level": level},
        ),
        REQUIREMENTS: (
            _("No són socis actius o no tenen la llicència tècnica vigent aquell dia"),
            _("Posa al dia la seva alta de soci o la seva llicència."),
        ),
    }
    rule_text, fix = texts[rule]
    return {"norma": rule_text, "qui": ", ".join(names), "arregla": fix}


@transaction.atomic
def confirm(choices, monday, *, by, request=None) -> list[Session]:
    """Desa `{id de sessió: (versió vista, [ids de qui la donarà])}`, tot o res. Només s'avisa cada
    instructor: els inscrits, no (P-1385)."""
    permissions.require(by, permissions.MANAGE)
    rows = reassign.confirm(choices, by=by, request=request, tell_enrolled=False)
    roster = Roster(monday)
    people = {person.pk: person for person in roster.people}
    for session, pk in [(row, pk) for row in rows for pk in choices[row.pk][1]]:
        person = people[pk]
        rule = REQUIREMENTS if not roster.in_week(session) else roster.blocks(person, session)
        if rule:
            text = _("%(who)s ja no pot donar «%(title)s»: %(rule)s. No s'ha desat res.")
            told = explained(rule, [])["norma"].lower()
            raise ValidationError(
                text % {"who": person_name(person), "title": session_title(session), "rule": told}
            )
    return rows
