"""Accions en bloc de la pestanya «Material» (ENC-150 b, decisió 134; MT6): als participants que
necessiten una cosa i encara no en tenen prou (`grid.MISSING`), assignar-los totes les unitats que
els falten

- `centre`: el lloguer al centre habitual del lloc de l'activitat (RN-M03-24), a la tarifa vigent;
- `club`: una peça lliure del club de la mida que van demanar. Si no n'hi ha per a tothom, primer
  per a qui es va inscriure abans (P-1356).

Qui ja no el volia (`handover.refused`) queda fora: se li pot assignar a mà. Una activitat
cancel·lada o tancada econòmicament no en té cap (`allowed`); una de finalitzada, sí.

`plan` diu què es farà i a qui, i què no es pot fer i per què; no desa res. `confirm` fa exactament
el pla que es va ensenyar (`token`), amb els mateixos serveis que una assignació sola: si
mentrestant ha canviat, o si una línia falla, no se'n desa cap. Els panys, sempre en el mateix
ordre: activitat, inscripcions i peces, per `pk`.
"""

import hashlib
import json
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.activities import enrolment as enrolments
from apps.activities.models import Activity, Enrolment
from apps.core import mail

from . import assignments, grid, handover, rental_charges
from .access import require
from .centres import rate_on
from .inventory import lock_item
from .measures import same_measure
from .places import proposed_centre_for

CENTRE, CLUB = "centre", "club"
CHANGED = gettext_lazy(
    "Mentrestant ha canviat alguna cosa i no s'ha desat res. Això és el que es faria ara."
)

NOT_ALLOWED = gettext_lazy(
    "L'activitat està cancel·lada o tancada econòmicament. No s'ha desat res."
)


@dataclass
class Line:  # una unitat
    enrolment: Enrolment
    type: object
    need: object
    wanted: int = 1
    item: object = None
    rate: object = None
    price_cents: int = 0  # el que pagarà el participant, si es cobra
    why: str = ""  # per què no es pot fer

    @property
    def asked(self) -> str:  # la mida
        return grid.said(self.need) if self.need.size or self.need.litres else ""


@dataclass
class Plan:
    action: str
    centre: object = None
    charges: bool = False  # l'interruptor dels càrrecs del material (RN-M03-11)
    unreachable: list = field(default_factory=list)  # qui pagarà i no té correu per avisar-lo
    lines: list[Line] = field(default_factory=list)
    skipped: list[Line] = field(default_factory=list)
    token: str = ""

    @property
    def people(self) -> int:
        return len({line.enrolment.pk for line in self.lines})

    @property
    def charged(self) -> int:  # sense preu, no hi ha càrrec
        return sum(1 for line in self.lines if self.charges and line.price_cents)


def confirmed(activity):
    return (
        Enrolment.objects.filter(activity=activity, status=Enrolment.Status.CONFIRMED)
        .select_related("person")
        .order_by("person__last_name", "person__first_name", "pk")
    )


def allowed(activity) -> bool:
    return activity.status not in (Activity.Status.CANCELLED, Activity.Status.CLOSED)


def _missing(activity) -> list[Line]:
    refused, found = handover.refused(activity), []
    for person in grid.build(activity, confirmed(activity))["people"]:
        for cell in person["cells"]:
            if cell["state"] != grid.MISSING:
                continue
            why, when = "", refused.get((cell["enrolment"].pk, cell["type"].pk))
            if when and not any(row.counts and row.created_at > when for row in cell["rows"]):
                why = _("ja no el volia")
            elif not cell["type"].active:
                why = _("aquest tipus de material està desactivat")
            for _unit in range(cell["wanted"] - cell["have"]):
                line = Line(cell["enrolment"], cell["type"], cell["need"], cell["wanted"], why=why)
                found.append(line)
    return found


def plan(activity, action) -> Plan:
    missing = _missing(activity) if allowed(activity) else []
    result = Plan(action, charges=rental_charges.enabled())
    choose = _from_the_centre if action == CENTRE else _from_the_club
    choose(activity, result, [line for line in missing if not line.why])
    if result.charges:
        paying = {x.enrolment.person_id: x.enrolment.person for x in missing if x.price_cents}
        result.unreachable = [who for who in paying.values() if not mail.recipient_for(who)]
    for line in missing:
        (result.skipped if line.why else result.lines).append(line)
    result.token = _token(activity, result)
    return result


def _from_the_centre(activity, result, missing) -> None:
    result.centre = centre = proposed_centre_for(activity)
    rates = {
        kind: rate_on(centre, kind, activity.starts_on) if centre else None
        for kind in {line.type for line in missing}
    }
    for line in missing:
        line.rate = rates[line.type]
        if line.rate:
            line.price_cents = assignments.participant_price(line.enrolment, line.rate)
        elif centre:
            line.why = _("el centre no té cap tarifa vigent per a aquest material")
        else:
            line.why = _("el lloc de l'activitat no té cap centre habitual")


def _from_the_club(activity, result, missing) -> None:
    free = {
        kind: list(assignments.available_items(activity, kind))
        for kind in {line.type for line in missing}
    }
    for line in sorted(missing, key=lambda line: line.enrolment.pk):  # P-1356
        pieces = free[line.type]
        line.item = next((item for item in pieces if same_measure(item, line.need)), None)
        if line.item:
            pieces.remove(line.item)
            if result.charges:
                line.price_cents = assignments.club_price(line.enrolment, line.type) or 0
        else:
            line.why = _("no queda cap peça lliure d'aquesta mida")


def _token(activity, result) -> str:
    """L'empremta del que es farà: el que es confirma és el que es va ensenyar."""
    shown = [
        result.action, str(activity.starts_on), str(activity.ends_on), result.charges,
        [
            [line.enrolment.pk, line.type.pk, line.price_cents,
             line.wanted, line.need.size, str(line.need.litres),
             line.item and line.item.pk, line.rate and line.rate.pk]
            for line in result.lines
        ],
    ]  # fmt: skip
    return hashlib.sha256(json.dumps(shown).encode()).hexdigest()


@transaction.atomic
def confirm(activity, action, token, *, by) -> int:
    """Torna quantes n'ha assignat."""
    require(by, assignments.ASSIGN, activity)
    activity = enrolments.lock(activity)
    if not allowed(activity):
        raise ValidationError(NOT_ALLOWED)
    list(confirmed(activity).select_for_update(of=("self",)).order_by("pk"))
    now = plan(activity, action)
    if not now.lines or now.token != token:
        raise ValidationError(CHANGED)
    for pk in sorted(line.item.pk for line in now.lines if line.item):
        lock_item(pk)
    done = []
    for line in now.lines:
        try:
            if action == CLUB:
                row = assignments.assign_club(line.enrolment, line.item, by=by, tell=False)
            else:
                row = assignments.assign_rented(
                    line.enrolment, line.type, now.centre, by=by, tell=False
                )
            done.append(row)
        except ValidationError as error:
            who = f"{line.type.name}, {line.enrolment.person}"
            raise ValidationError(
                _("No s'ha desat res. %(who)s: %(why)s")
                % {"who": who, "why": " ".join(error.messages)}
            ) from error
    rental_charges.notify_all(done)
    return len(now.lines)
