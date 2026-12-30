"""«Costos i preus» del material d'una activitat (ENC-151 b, decisió 134; RN-M03-10 i 11): canviar
el cost per al club i el preu per al participant de tots els d'un tipus i origen alhora, o d'un en
un. Una fila per tipus, origen i preu (de soci o de no soci: el predeterminat no és el mateix).

- **Qui:** qui veu els costos (MT12) i els preus (C4) de l'activitat i pot canviar d'on surten: el
  del llogat, les tarifes dels centres (MT8); el del club, el cost i el preu d'ús (AJ03-3; P-1392).
- **Tot o res:** es confirma el que s'ha ensenyat (`Screen.token`). Si mentrestant ha canviat, o si
  un import no val, no se'n desa cap. Panys: activitat, assignacions i càrrecs, per `pk`.
- **No es toca** el que ja és pagat, té un pagament en curs o té un càrrec que no és pendent: ho
  porta el tresorer (`held`). Tampoc res d'una activitat cancel·lada o tancada econòmicament.
- **El cost** és el de l'assignació, el mateix que llegeix `costs`: el nou substitueix l'estimat.
- **El preu**, si baixa, canvia el càrrec pendent; amb 0 €, l'anul·la. Amb els càrrecs encesos no
  puja sol: queda proposat i el participant l'accepta o no (`price_rises`); la fila ensenya el
  proposat. Apagats, el del club no se sap ni es desa enlloc.
- **Motiu** si un import no és el predeterminat. Cada import deixa una fila al registre, amb el
  valor d'abans.
"""

import hashlib
import json
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.activities import enrolment as enrolments
from apps.core import audit
from apps.core.models import Charge
from apps.core.money import EuroField
from apps.core.permissions import has_perm
from apps.payments import checkout

from . import price_rises, rental_charges
from .access import TYPES, allowed
from .assignments import defaults
from .bulk import allowed as open_for_changes
from .costs import MONEY_CHANGED
from .models import EquipmentAssignment

COSTS = "equipment.costs.view"  # MT12
PRICE = "equipment.field.participant_price"  # C4
USAGE = "settings.edit.equipment.usage_rates"  # AJ03-3
ORIGIN = EquipmentAssignment.Origin
S = EquipmentAssignment.Status
EDIT = {ORIGIN.RENTED: TYPES, ORIGIN.CLUB: USAGE}
MAX_REASON = 200
CLOSED = gettext_lazy(
    "L'activitat està cancel·lada o tancada econòmicament: els costos i els preus ja no es canvien."
)
CHANGED = gettext_lazy("Mentrestant ha canviat alguna cosa i no s'ha desat res. Torna-ho a mirar.")
NO_PRICE = gettext_lazy("El preu es pot canviar quan els càrrecs són encesos.")
INCLUDED = gettext_lazy("Va inclòs al preu del curs: no es cobra a part.")  # P-1371


@dataclass
class Line:
    key: str
    rows: list
    lock: str = ""  # per què no se'n pot canviar res
    note: str = ""
    cost: int | None = None  # `None`: no són tots iguals
    price: int | None = None  # també, si el del club no en té
    price_lock: bool = False
    raw: dict = field(default_factory=dict)  # el que s'ha escrit
    errors: dict = field(default_factory=dict)

    @property
    def free(self) -> list:
        return [] if self.lock else [row for row in self.rows if not row.held]

    def amount(self, name) -> int | None:
        """El que s'hi veu o el que s'hi ha escrit, si s'entén."""
        return self.raw[name][1] if name in self.raw else getattr(self, name)


@dataclass
class Screen:
    lines: list[Line]
    charges: bool
    token: str
    error: str = ""
    reason: str = ""
    reason_error: str = ""
    asked: int = 0  # participants que han d'acceptar un preu nou
    confirm: str = ""  # l'empremta dels imports que fan perdre diners, per confirmar-los


def can_change(by, activity) -> bool:
    sees = has_perm(by, COSTS, activity) and has_perm(by, PRICE, activity)
    return sees and any(allowed(by, code) for code in EDIT.values())


def _rows(activity):
    return (
        EquipmentAssignment.objects.filter(activity=activity, origin__in=EDIT)
        .exclude(status__in=(S.NOT_USED, S.CANCELLED))
        .select_related(
            "session", "equipment_type", "item", "centre", "rate", "charge", "enrolment__person"
        )
        .order_by("equipment_type__name", "origin", "centre__name", "pk")
    )


def target(row) -> int:
    """El preu que es veu i es canvia: el que espera resposta o, si no, el que val."""
    return row.participant_price_cents if row.waiting is None else row.waiting


def held(row, charges_on) -> str:
    """Per què el càrrec d'una assignació no deixa canviar-la."""
    # shortcut: una consulta per càrrec, agrupar-les si una activitat en té centenars
    if row.charge is None:
        return ""
    if row.charge.status == Charge.Status.PAID:
        return _("ja pagat")
    if row.charge.status != Charge.Status.PENDING or not charges_on:
        return _("amb un càrrec que no es pot canviar")
    if checkout.payment_status(row.charge).state not in (checkout.PENDING, checkout.FAILED):
        return _("amb un pagament en curs")
    if row.charge.payments.exists():  # `charges.change_amount` tampoc no el canviaria
        return _("amb un pagament desfet")
    return ""


def _same(values) -> int | None:
    values = set(values)
    return values.pop() if len(values) == 1 else None


def _line(key, rows, editable, charges_on) -> Line:
    line = Line(key, rows)
    club = rows[0].origin == ORIGIN.CLUB
    why = {row.held for row in rows if row.held}
    if not editable[rows[0].origin]:
        line.lock = _("No tens permís per canviar-ho.")
    elif all(row.held for row in rows):
        line.lock = _("%(why)s: ho porta el tresorer.") % {"why": ", ".join(sorted(why))}
    shown = line.free or rows
    line.cost = _same(row.cost_cents for row in shown)
    line.price = _same(target(row) for row in shown)
    notes = []
    if why and not line.lock:
        count = sum(1 for row in rows if row.held)
        text = _("%(count)s de %(total)s no es canvien (%(why)s): ho porta el tresorer.")
        notes.append(text % {"count": count, "total": len(rows), "why": ", ".join(sorted(why))})
    if asked := sum(1 for row in shown if row.waiting):
        text = _("Encara han d'acceptar aquest preu: %(count)s de %(total)s. Val el d'abans.")
        notes.append(text % {"count": asked, "total": len(rows)})
    if line.cost is None or line.price is None:
        notes.append(_("No tots tenen el mateix import: en blanc, no canvia."))
    line.note = " ".join(notes)
    if club:  # «sense preu» no és 0 €
        line.price = line.price or None
        included = rental_charges.club_included(rows[0].activity)
        line.price_lock = included or not charges_on
        if included or (line.price_lock and not line.lock):
            line.note = f"{line.note} {INCLUDED if included else NO_PRICE}".strip()
    return line


def screen(activity, *, by, group="") -> Screen:
    """Una fila per tipus i origen; amb `group`, la clau d'una d'aquestes files, una per a cada
    participant (cap fila, si no hi és)."""
    charges_on, groups = rental_charges.enabled(), {}
    editable = {origin: allowed(by, code) for origin, code in EDIT.items()}
    for row in _rows(activity):
        row.activity, row.held = activity, held(row, charges_on)
        row.waiting = row.proposed_price_cents if charges_on and not row.held else None
        kind = row.enrolment.price_kind
        key = f"{row.origin}-{row.equipment_type_id}-{row.centre_id or 0}-{kind}"
        groups.setdefault(key, []).append(row)
    if group:
        groups = {str(row.pk): [row] for row in groups.get(group, [])}
    lines = [_line(key, rows, editable, charges_on) for key, rows in groups.items()]
    seen = [str(activity.starts_on), str(activity.ends_on), charges_on]
    seen += [
        [
            line.key,
            line.lock,
            row.pk,
            row.cost_cents,
            row.participant_price_cents,
            row.proposed_price_cents,
            row.held,
        ]
        for line in lines
        for row in line.rows
    ]
    return Screen(lines, charges_on, _digest(seen))


def _digest(value) -> str:
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()


AMOUNT = EuroField(min_cents=0, required=False)


def _read(line, data) -> None:
    """Els imports escrits: a `raw`, el text i els cèntims; a `errors`, el que no val."""
    for name, locked in (("cost", False), ("price", line.price_lock)):
        text = data.get(f"{'preu' if name == 'price' else name}_{line.key}")
        if text is None or line.lock or locked:
            continue
        try:
            cents = AMOUNT.clean(text)
        except ValidationError as error:
            cents, line.errors[name] = None, " ".join(error.messages)
        else:
            if cents is None and getattr(line, name) is not None:
                line.errors[name] = _("Escriu l'import. Si no se n'ha de pagar res, 0.")
        line.raw[name] = (text, cents)


def _changes(line) -> list[tuple]:
    """(Assignació, cost nou, preu nou) de les que canvien."""
    found = []
    for row in line.free:
        cost, price = row.cost_cents, target(row)
        # Un import que ningú no ha tocat no canvia res, encara que no tots siguin iguals.
        if line.amount("cost") not in (None, line.cost):
            cost = line.amount("cost")
        if line.amount("price") not in (None, line.price):
            price = line.amount("price")
        if (cost, price) != (row.cost_cents, target(row)):
            found.append((row, cost, price))
    return found


def _loses(row, cost, price) -> bool:
    without_price = row.origin == ORIGIN.CLUB and not price and not target(row)
    return price < cost and not without_price


def _set(row, cost, price, *, by, reason) -> None:
    usual = dict(zip(("cost_cents", "participant_price_cents"), defaults(row), strict=True))
    usual["proposed_price_cents"] = usual["participant_price_cents"]
    now, waits = price, None
    if rental_charges.enabled() and price > row.participant_price_cents:
        now, waits = row.participant_price_cents, price
    wanted = {
        "cost_cents": cost, "participant_price_cents": now, "proposed_price_cents": waits,
    }  # fmt: skip
    for name, new in wanted.items():
        old = getattr(row, name)
        if new != old:
            audit.record(
                MONEY_CHANGED, actor=by, target=row, field=name, old=old, new=new, reason=reason,
                details={"by_hand": new != usual[name]},
            )  # fmt: skip
            setattr(row, name, new)
            if name == "participant_price_cents" and row.charge_id:
                rental_charges.set_amount(row, new, by=by)
    row.save(update_fields=list(wanted))


def _asks(screen, row, price) -> bool:
    """Si aquest preu s'ha de preguntar al participant, i no li ha estat preguntat ja."""
    return screen.charges and price > row.participant_price_cents and price != target(row)


@transaction.atomic
def save(activity, data, *, by, group="", token="", confirmed="") -> tuple[int, Screen]:
    """Quantes assignacions ha canviat i la pantalla. Amb 0, no ha desat res i la pantalla diu per
    què."""
    activity = enrolments.lock(activity)
    if not open_for_changes(activity):
        return 0, Screen([], False, "", error=str(CLOSED))
    rows = EquipmentAssignment.objects.filter(activity=activity, origin__in=EDIT)
    rows = list(rows.select_for_update().order_by("pk"))
    paying = {row.charge_id for row in rows if row.charge_id}
    list(Charge.objects.select_for_update().filter(pk__in=paying).order_by("pk"))
    now = screen(activity, by=by, group=group)
    if now.token != token:
        now.error = str(CHANGED)
        return 0, now
    now.reason = data.get("motiu", "").strip()
    for line in now.lines:
        _read(line, data)
    changes = []
    for line in now.lines:
        own = _changes(line)
        rising = [row for row, _cost, price in own if _asks(now, row, price)]
        if why := next(filter(None, map(price_rises.problem, rising)), ""):
            line.errors["price"] = why
        changes += own
    if any(line.errors for line in now.lines):
        now.error = _("No s'ha desat res: hi ha imports per corregir.")
        return 0, now
    if not changes:
        now.error = _("No has canviat cap import.")
        return 0, now
    by_hand = any(
        new != old and new != usual
        for row, *wanted in changes
        for new, old, usual in zip(
            wanted, (row.cost_cents, target(row)), defaults(row), strict=True
        )
    )
    if by_hand and not now.reason:
        now.reason_error = _("Cal el motiu: algun import no és el predeterminat.")
    elif len(now.reason) > MAX_REASON:
        now.reason_error = _("El motiu no pot passar de %(max)s caràcters.") % {"max": MAX_REASON}
    if now.reason_error:
        return 0, now
    losses = [[row.pk, *wanted] for row, *wanted in changes if _loses(row, *wanted)]
    if losses and confirmed != (confirm := _digest(losses)):
        now.confirm = confirm
        return 0, now
    rising = [row for row, _cost, price in changes if _asks(now, row, price)]
    for row, cost, price in changes:
        _set(row, cost, price, by=by, reason=now.reason)
    price_rises.tell(rising)
    now.asked = len({row.enrolment.person_id for row in rising})
    return len(changes), now
