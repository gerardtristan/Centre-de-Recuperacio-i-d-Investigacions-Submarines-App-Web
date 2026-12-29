"""Canviar qui dona les sessions d'un dia quan un instructor falta (ENC-165 (b), decisió 134).

- **Proposta** (`propose`): les sessions d'aquell dia que encara s'han de fer i dona qui falta, amb
  els instructors lliures a aquella hora que compleixen els requisits (RN-M02-26), també si l'ajust
  VC-46 només avisa. No desa res.
- **Confirmar** (`confirm`): tot o res. Dins d'una sola transacció bloqueja les sessions, les
  activitats i les persones triades, compara la versió de cada sessió amb la que s'ha vist i torna a
  mirar qui és lliure. Substitueix només qui falta: els companys hi continuen.
- **Avisos** (`notifications.notify_instructors_changed`): qui surt, qui entra i els inscrits.

La sessió no té cap camp de versió: n'és una empremta del que es veu (`version`)."""

import hashlib

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core.models import Person

from . import notifications, permissions, sessions, states
from .calendar import session_title
from .models import Activity, Session


def version(session) -> str:
    """Canvia si algú toca l'hora, el lloc, la classe o els instructors de la sessió."""
    seen = (
        session.kind, session.starts_at.isoformat(), session.ends_at.isoformat(), session.place_id,
        session.is_practice, session.cancelled, sorted(p.pk for p in session.instructors.all()),
    )  # fmt: skip
    return hashlib.sha256(repr(seen).encode()).hexdigest()[:16]


def can_change(session) -> bool:
    """Una sessió que encara s'ha de fer (`sessions._future_sessions`), sense cap consulta."""
    upcoming = session.starts_at > timezone.now() and not session.cancelled
    return upcoming and states.is_editable(session.activity)


def pending(day, absent):
    """Les sessions de `day` que `absent` dona i que encara s'han de fer."""
    return sessions._future_sessions(timezone.now()).filter(starts_at__date=day, instructors=absent)


def candidates(session, *, able=None) -> list[Person]:
    """Els instructors que no donen `session`, compleixen els requisits aquell dia i no tenen cap
    altra sessió a la mateixa hora. `able` guarda els requisits d'un dia entre sessions."""
    busy = Session.objects.filter(
        cancelled=False, starts_at__lt=session.ends_at, ends_at__gt=session.starts_at
    ).exclude(activity__status=Activity.Status.CANCELLED)
    free = sessions.instructor_people().exclude(
        pk__in=Session.instructors.through.objects.filter(session__in=busy).values("person")
    )
    able, day = {} if able is None else able, timezone.localdate(session.starts_at)
    found = []
    # shortcut: dues o tres consultes per instructor lliure; amb desenes, demanar-ho en bloc al 06
    for person in free.order_by("first_name", "last_name", "pk"):
        if (person.pk, day) not in able:
            able[person.pk, day] = not sessions.instructor_problems(person, day)
        if able[person.pk, day]:
            found.append(person)
    return found


def _overlap(one, other) -> bool:
    return one.starts_at < other.ends_at and other.starts_at < one.ends_at


def propose(rows) -> list[tuple]:
    """`(sessió, candidats, proposat)` de cada sessió: el primer que no s'ha proposat ja per a
    una altra a la mateixa hora."""
    able, found = {}, []
    for session in rows:
        free = candidates(session, able=able)
        taken = {chosen for other, _free, chosen in found if _overlap(session, other)}
        found.append((session, free, next((p for p in free if p not in taken), None)))
    return found


def _changed(session) -> ValidationError:
    text = _(
        "Algú ha canviat «%(title)s» mentrestant. No s'ha desat res: mira com ha quedat i torna-ho "
        "a triar."
    )
    return ValidationError(text % {"title": session_title(session)})


@transaction.atomic
def confirm(choices, *, absent=None, by, request=None) -> list[Session]:
    """Desa `{id de sessió: (versió vista, id de qui la donarà)}`: qui hi entra ocupa el lloc
    d'`absent`, o s'hi afegeix si la sessió no tenia ningú. Tot o res. Si tot ja és com es demana
    (dos clics seguits), no fa res i torna una llista buida."""
    permissions.require(by, permissions.MANAGE)
    if not choices:
        raise ValidationError(_("No has triat ningú: no s'ha canviat res."))
    # Sempre en el mateix ordre, com `sessions`: sessions, activitats i, al final, persones. Dues
    # confirmacions que posen la mateixa persona alhora s'esperen, i la segona ja la troba ocupada.
    rows = list(Session.objects.select_for_update().filter(pk__in=choices).order_by("pk"))
    if len(rows) != len(choices):
        raise ValidationError(_("Una de les sessions ja no hi és. No s'ha desat res."))
    list(
        Activity.objects.select_for_update()
        .filter(pk__in={session.activity_id for session in rows})
        .order_by("pk")
    )
    wanted = {person_id for _version, person_id in choices.values()}
    list(Person.objects.select_for_update().filter(pk__in=wanted).order_by("pk"))
    teachers = {session.pk: list(session.instructors.all()) for session in rows}
    if all(
        absent not in teachers[pk] and person_id in {p.pk for p in teachers[pk]}
        for pk, (_version, person_id) in choices.items()
    ):
        return []
    able, changes = {}, []
    for session in rows:
        seen, person_id = choices[session.pk]
        before = teachers[session.pk]
        if version(session) != seen or not can_change(session):
            raise _changed(session)
        if absent not in before if absent else before:
            raise _changed(session)
        person = next((p for p in candidates(session, able=able) if p.pk == person_id), None)
        if person is None:
            text = _(
                "Qui has triat per a «%(title)s» ja no és lliure o no compleix els requisits. No "
                "s'ha desat res."
            )
            raise ValidationError(text % {"title": session_title(session)})
        after = [p for p in before if p != absent] + [person]
        sessions.set_instructors(session, after, by=by, request=request)
        changes.append((session, person))
    notifications.notify_instructors_changed(changes, absent)
    return rows
