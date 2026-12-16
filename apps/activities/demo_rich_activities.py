"""Activitats inventades de l'ampliació de les dades de demostració (MILLORES C4; decisions 090 i
099). Només les crida `seed_demo_data`, que es nega fora de desenvolupament amb `DEBUG` i amb una
base que no sigui buida. Va al final del seed, amb el catàleg, els llocs i les persones de
`demo_rich.py`, i passa pels serveis del 02 amb els comptes de prova del responsable de cursos i
sortides i de l'instructor, perquè el registre d'activitat quedi com quedaria de debò.

Què crea (les dates són relatives al dia que s'executa):

- **Sortides:** immersions obertes, una de plena amb llista d'espera, una de tancada a inscripcions,
  una en esborrany, una de cancel·lada, una de feta; sèniors, jornada oberta i bateig, amb alguns
  convidats; i dues de medi ambient fetes amb els seus resultats.
- **Cursos:** un acabat (alumnes avaluats, uns aptes amb el certificat i la titulació del club i
  un no apte), un en marxa, un d'obert amb llista d'espera, un en esborrany, una especialitat
  oberta i un curs cancel·lat.
"""

import datetime

from django.utils import timezone

from . import assessment, attendance, certificates, environment, services, sessions, states
from .demo_data import _at, _desk, _paid, _teachers
from .models import Activity, Enrolment, EnvironmentalSubtype, Session

POOL, SEA, THEORY = Session.Kind.POOL, Session.Kind.SEA, Session.Kind.THEORY


class _Maker:
    def __init__(self, *, manager, instructor, cat, members, guests, today):
        self.manager, self.instructor, self.cat = manager, instructor, cat
        self.members, self.guests, self.today = members, guests, today
        self.count = {"activities": 0, "enrolments": 0}
        self.room = cat.places["Aula del club (prova)"]
        self.pool = cat.places["Piscina municipal de prova"]
        self.sea = cat.places["Illes de prova, a mar obert"]

    def day(self, n) -> datetime.date:
        return self.today + datetime.timedelta(days=n)

    def outing(self, title, type_name, offset, *, place, publish=0, **fields):
        """Una sortida publicada avui (o en esborrany, amb `publish=None`)."""
        outing = services.create_outing(
            by=self.manager, outing_type=self.cat.outing_types[type_name], today=self.day(0),
            title=title, description="Sortida inventada.", starts_on=self.day(offset),
            ends_on=self.day(offset), registration_closes_at=_at(self.day(offset - 3), 20),
            place=self.cat.places[place], max_places=fields.pop("max_places", 12),
            responsible=self.manager.person, requirements_mode="warn", **fields,
        )  # fmt: skip
        self.count["activities"] += 1
        if publish is not None:
            states.publish(outing, by=self.manager, now=_at(self.day(0), 10))
        return outing

    def enrol(self, activity, people, *, paid=0, on):
        """Inscriu `people` al taulell; els `paid` primers paguen (mode de proves)."""
        rows = [_desk(activity, p, manager=self.manager, now=_at(on, 11)) for p in people]
        self.count["enrolments"] += len(rows)
        return [_paid(row) if i < paid else row for i, row in enumerate(rows)]

    def course(self, entry, title, starts, ends, *, publish, places=None, closes=None):
        course = services.create_course(
            by=self.manager, catalogue_entry=entry, today=self.day(0), title=title,
            description="Curs inventat.", starts_on=self.day(starts), ends_on=self.day(ends),
            registration_closes_at=_at(self.day(closes if closes is not None else starts - 3), 20),
            place=self.pool, responsible=self.manager.person,
            **({"max_places": places} if places else {}),
        )  # fmt: skip
        self.count["activities"] += 1
        return course

    def shift(self, activity, days):
        """Porta l'activitat `days` dies enrere (negatiu) perquè sembli feta fa temps: la data de
        cada cosa i les inscripcions. Es crea i s'hi inscriu la gent amb l'activitat oberta, avui.
        shortcut: cap servei porta una activitat al passat; només per a dades de demostració."""
        delta = datetime.timedelta(days=days)
        activity.refresh_from_db()
        Activity.objects.filter(pk=activity.pk).update(
            starts_on=activity.starts_on + delta, ends_on=activity.ends_on + delta,
            registration_closes_at=activity.registration_closes_at + delta,
        )  # fmt: skip
        for session in Session.objects.filter(activity=activity):
            Session.objects.filter(pk=session.pk).update(
                starts_at=session.starts_at + delta, ends_at=session.ends_at + delta
            )
        for row in Enrolment.objects.filter(activity=activity):
            Enrolment.objects.filter(pk=row.pk).update(created_at=row.created_at + delta)
        activity.refresh_from_db()
        return activity

    def session(self, course, kind, offset, place, *, practice=False):
        return sessions.add_session(
            course, by=self.manager, kind=kind, starts_at=_at(self.day(offset), 18),
            ends_at=_at(self.day(offset), 20), place=place, is_practice=practice,
            instructors=_teachers(self.instructor, self.day(offset)),
        )  # fmt: skip


def _past_outing(m, outing, offset, *, base=10):
    """Una sortida creada per a d'aquí a `base` dies que ja s'ha fet: es porta al passat i es
    marca feta el seu dia."""
    m.shift(outing, offset - base)
    states.mark_done(outing, by=m.manager, now=_at(m.day(offset), 18))


def _environmental(m, title, subtype, offset, grams, species, people):
    outing = m.outing(
        title, "Medi ambient", 10, place="Platja de prova, fons de sorra",
        subtype=EnvironmentalSubtype.objects.get(name=subtype), price_member_cents=0,
        price_non_member_cents=0, price_override_note="Dada de prova: les sortides són gratuïtes.",
    )  # fmt: skip
    m.enrol(outing, people, on=m.day(0))
    _past_outing(m, outing, offset)
    environment.record_results(
        outing, by=m.manager, waste_grams=grams, species=species,
        observations="Observacions inventades.", now=_at(m.day(offset + 1), 10),
    )  # fmt: skip


def _finished_course(m, entry, people):
    """Un curs acabat: alumnes avaluats; tres aptes amb certificat i un no apte."""
    course = m.course(entry, "Bussejador 1 estrella (prova), promoció passada", 5, 6, publish=0)
    m.session(course, THEORY, 5, m.room)
    practice = m.session(course, POOL, 6, m.pool, practice=True)
    states.publish(course, by=m.manager, now=_at(m.day(0), 10))
    students = [_paid(row) for row in m.enrol(course, people, on=m.day(0))]
    m.shift(course, -75)
    states.advance_by_clock(now=_at(m.day(-69), 8))
    practice.refresh_from_db()
    day = m.day(-68)
    if practice.instructors.exists():  # RN-M02-26: sense instructor apte, no hi ha avaluació
        verdicts = zip(students, ["achieved"] * 3 + ["needs_reinforcement"], strict=True)
        for row, result in verdicts:
            attendance.mark(row, practice, present=True, by=m.manager, today=day)
            assessment.assess(
                practice, row, result=result, notes="Observació de prova.", by=m.instructor,
                today=day,
            )  # fmt: skip
        for i, row in enumerate(students):
            fail = i == len(students) - 1
            certificates.record_outcome(
                row, result="fail" if fail else "pass", by=m.instructor,
                reason="Dada de prova: no assoleix el nivell." if fail else "",
            )  # fmt: skip
            if not fail:
                certificates.issue(row, by=m.manager, today=day)
    states.mark_done(course, by=m.manager, now=_at(day, 12))
    return course


def create(*, manager, instructor, cat, members, guests, today=None) -> dict:
    """Crea les activitats. `members` i `guests` són persones (actives i no sòcies), amb prou
    gent per a les inscripcions (almenys 12 i 4)."""
    m = _Maker(
        manager=manager, instructor=instructor, cat=cat, members=members, guests=guests,
        today=today or timezone.localdate(),
    )  # fmt: skip
    p, g, on = members, guests, m.day(0)
    entries = {e.name.split(" (")[0]: e for e in cat.courses}
    one = entries["Bussejador 1 estrella"]
    sea, cove, port = (
        "Illes de prova, a mar obert",
        "Cap de prova, cala de l'est",
        "Costa de prova, port esportiu",
    )

    # Sortides: obertes, una de plena amb llista d'espera, una de tancada, una d'esborrany, una de
    # cancel·lada, una de feta i dues de medi ambient fetes.
    m.enrol(
        m.outing("Immersió a mar obert (prova)", "Immersió", 14, place=sea), p[:5], paid=3, on=on
    )
    full = m.outing("Immersió a la cala (prova), plena", "Immersió", 16, place=cove, max_places=3)
    m.enrol(full, p[:5], paid=2, on=on)
    m.enrol(
        m.outing("Sortida de sèniors (prova)", "Sèniors", 21, place=port), p[5:7], paid=1, on=on
    )
    open_day = m.outing(
        "Jornada oberta al port (prova)", "Jornada oberta", 35, place=port, open_to_non_members=True
    )
    m.enrol(open_day, [*g[:3], p[7]], on=on)
    baptism = m.outing(
        "Bateig de mar (prova)", "Bateig de mar (prova)", 7, place=port, open_to_non_members=True
    )
    m.enrol(baptism, [g[3], p[8]], on=on)
    closed = m.outing("Immersió tancada a inscripcions (prova)", "Immersió", 5, place=sea)
    m.enrol(closed, p[:3], paid=3, on=on)
    states.close_registration(closed, by=manager, now=_at(on, 12))
    m.outing("Sortida en esborrany (prova)", "Immersió", 60, place=cove, publish=None)
    cancelled = m.outing("Immersió cancel·lada per mala mar (prova)", "Immersió", 9, place=sea)
    states.cancel(cancelled, by=manager, reason="Dada de prova: mala mar.", now=_at(on, 9))
    done = m.outing("Immersió feta (prova)", "Immersió", 10, place=sea)
    m.enrol(done, p[:4], paid=4, on=on)
    _past_outing(m, done, -12)
    _environmental(
        m, "Neteja de platja (prova)", "Neteja", -30, 48000, "Gamba, cranc (inventat)", p[:5]
    )
    _environmental(
        m,
        "Seguiment de fauna (prova)",
        "Seguiment de fauna (prova)",
        -70,
        0,
        "Mero, escórpora (inventat)",
        p[2:8],
    )

    # Cursos i especialitats.
    _finished_course(m, one, p[8:12])
    running = m.course(
        entries["Bussejador 2 estrelles"],
        "Bussejador 2 estrelles (prova), en marxa",
        4,
        16,
        publish=0,
    )
    m.session(running, THEORY, 4, m.room)
    m.session(running, POOL, 9, m.pool, practice=True)
    states.publish(running, by=manager, now=_at(on, 10))
    m.enrol(running, p[:3], paid=3, on=on)
    m.shift(running, -7)
    states.advance_by_clock(now=_at(on, 8))
    waiting = m.course(
        one, "Bussejador 1 estrella (prova), propera promoció", 45, 47, publish=0, places=5
    )
    m.session(waiting, THEORY, 45, m.room)
    states.publish(waiting, by=manager, now=_at(on, 10))
    m.enrol(waiting, p[:7], paid=2, on=on)
    m.course(
        entries["Bussejador 3 estrelles"],
        "Bussejador 3 estrelles (prova), en esborrany",
        90,
        92,
        publish=0,
    )
    spec = m.course(cat.specialities[0], "Orientació submarina (prova)", 25, 25, publish=0)
    m.session(spec, THEORY, 25, m.room)
    states.publish(spec, by=manager, now=_at(on, 10))
    m.enrol(spec, p[3:6], paid=1, on=on)
    gone = m.course(
        cat.specialities[1], "Fotografia submarina (prova), cancel·lada", 30, 30, publish=0
    )
    m.session(gone, THEORY, 30, m.room)
    states.publish(gone, by=manager, now=_at(on, 10))
    states.cancel(
        gone, by=manager, reason="Dada de prova: no hi ha prou inscrits.", now=_at(on, 11)
    )
    return m.count
