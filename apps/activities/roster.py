"""El quadrant de la setmana (ENC-171 (b); RN-M02-74): les sessions que encara no té ningú i qui
les podria donar. Mirar-lo o proposar no desa res.

- **Qui pot donar una sessió** (`Roster.blocks`): compleix la RN-M02-26 aquell dia, també si l'ajust
  VC-46 només avisa; ha dit que pot (`availability.state`: «no ho ha dit» no val); no en té cap
  altra a la mateixa hora; i respecta el descans (VC-95) i el màxim de la setmana (VC-96).
- **Proposta** (`propose`): primer les sessions amb menys gent possible i, a cada una, qui té menys
  sessions aquell mes; si empaten, per nom. Si ningú no hi cap, mira de passar-ne una altra de la
  proposta a algú que la pugui fer. Amb les mateixes dades surt sempre la mateixa.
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

from . import availability, permissions, reassign, sessions
from .availability import DAY, WEEK
from .calendar import person_name, session_title
from .models import Activity, InstructorAvailability, Session

REST_KEY = "activities.instructor_rest_hours"  # VC-95
MAX_KEY = "activities.instructor_max_sessions_week"  # VC-96; 0, sense límit
REQUIREMENTS, CANNOT, BUSY, REST, FULL, UNSAID = (
    "requirements", "cannot", "busy", "rest", "full", "unsaid",
)  # fmt: skip
MAX_STEPS = 5_000  # el límit de temps: comptar passos dona sempre el mateix; un rellotge, no


def _month(session):
    return timezone.localtime(session.starts_at).strftime("%Y-%m")


class Roster:
    """La setmana que comença `monday`, amb tot el que cal per decidir ja llegit."""

    def __init__(self, monday, *, now=None):
        self.monday, sunday = monday, monday + 6 * DAY
        self.days = [monday + n * DAY for n in range(7)]
        self.people = list(sessions.instructor_people().order_by("first_name", "last_name", "pk"))
        self.rest = datetime.timedelta(hours=business_settings.get(REST_KEY))
        self.maximum = business_settings.get(MAX_KEY)
        self.problems = sessions.instructors_problems(self.people, self.days)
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
        self.empty = list(
            sessions.sessions_without_instructor(now)
            .filter(starts_at__date__range=(monday, sunday))
            .select_related("activity", "place")
            .prefetch_related("instructors")
            .order_by("starts_at", "pk")
        )
        self.can = {s.pk: [p for p in self.people if self.blocks(p, s) is None] for s in self.empty}

    def in_week(self, session) -> bool:
        return self.monday <= timezone.localdate(session.starts_at) < self.monday + WEEK

    def blocks(self, person, session, extra=()) -> str | None:
        """La primera regla que impedeix que `person` doni `session`, o `None`. `extra`: les que ja
        se li proposen."""
        if self.problems[person.pk, timezone.localdate(session.starts_at)]:
            return REQUIREMENTS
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
        """`{sessió: persona}` de les sessions sense ningú que es poden cobrir."""
        given = {person.pk: [] for person in self.people}
        done, load = {}, Counter()
        for pk, lessons in self.lessons.items():
            load.update((pk, _month(session)) for session in lessons)
        steps = MAX_STEPS

        def put(session, person, times=1):
            load[person.pk, _month(session)] += times
            if times == 1:
                given[person.pk].append(session)
                done[session] = person
            else:
                given[person.pk].remove(session)
                del done[session]

        def place(session, tried) -> bool:
            nonlocal steps
            # `can` ja ve per nom, i `sorted` ho respecta si empaten.
            able = sorted(self.can[session.pk], key=lambda p: load[p.pk, _month(session)])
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

        for session in sorted(self.empty, key=lambda s: (len(self.can[s.pk]), s.starts_at, s.pk)):
            place(session, {session})
        return done

    def why(self, session, done) -> list[tuple[str, list[str]]]:
        """`(regla, noms)` del que impedeix cobrir `session` amb la proposta `done`."""
        found = {}
        for person in self.people:
            extra = [s for s, chosen in done.items() if chosen == person]
            found.setdefault(self.blocks(person, session, extra), []).append(person_name(person))
        order = (UNSAID, BUSY, REST, FULL, CANNOT, REQUIREMENTS)
        return [(rule, found[rule]) for rule in order if rule in found]


def explained(rule, names) -> dict:
    """La regla, a qui atura i què ho arreglaria, en paraules."""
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
        REQUIREMENTS: (
            _("No són socis actius o no tenen la llicència tècnica vigent aquell dia"),
            _("Posa al dia la seva alta de soci o la seva llicència."),
        ),
    }
    rule_text, fix = texts[rule]
    return {"norma": rule_text, "qui": ", ".join(names), "arregla": fix}


@transaction.atomic
def confirm(choices, monday, *, by, request=None) -> list[Session]:
    """Desa `{id de sessió: (versió vista, id de qui la donarà)}`, tot o res."""
    permissions.require(by, permissions.MANAGE)
    rows = reassign.confirm(choices, by=by, request=request)
    roster = Roster(monday)
    people = {person.pk: person for person in roster.people}
    for session in rows:
        person = people[choices[session.pk][1]]
        rule = REQUIREMENTS if not roster.in_week(session) else roster.blocks(person, session)
        if rule:
            text = _("%(who)s ja no pot donar «%(title)s»: %(rule)s. No s'ha desat res.")
            told = explained(rule, [])["norma"].lower()
            raise ValidationError(
                text % {"who": person_name(person), "title": session_title(session), "rule": told}
            )
    return rows
