"""Quant costa el material d'una activitat. Lectura: cap funció no crea assignacions ni càrrecs.

- `forecast_material_cost`: el **previst** (RN-M09-06; ENC-149), per al marge previst del 09 i la
  fitxa de l'activitat.
- `activity_material_cost`: el **real**, el de les assignacions (RN-M03-07 a 10)."""

from collections import Counter
from dataclasses import dataclass, field

from django.utils import timezone

from apps.activities import states, traits
from apps.activities.models import Activity, Enrolment
from apps.core.models import AuditEntry

from .centres import rates_on
from .models import EquipmentAssignment, EquipmentNeed, EquipmentType, UsageRate
from .places import proposed_centre
from .typical import activity_lines

# Les inscripcions que compten al marge previst: les pendents de pagament i les confirmades.
ALIVE = (Enrolment.Status.PENDING_PAYMENT, Enrolment.Status.CONFIRMED)


MONEY_CHANGED = "equipment.assignment_money_changed"  # ENC-151 (b): `prices`


def by_hand(pks) -> set[int]:
    """De les assignacions `pks`, les que tenen un cost posat a mà i no el predeterminat. Ho diu el
    registre d'activitat, com a `handover.refused`."""
    last = dict(
        AuditEntry.objects.filter(
            target_type=EquipmentAssignment._meta.label_lower, target_id__in=map(str, pks),
            action=MONEY_CHANGED, field="cost_cents",
        ).order_by("created_at", "pk").values_list("target_id", "details__by_hand")
    )  # fmt: skip
    return {int(pk) for pk, changed in last.items() if changed}


def usage_cost_on(equipment_type, on) -> int:
    """RN-M03-08: el cost d'ús per dia vigent en una data; sense cap fila, 0."""
    return usage_costs_on([equipment_type], on).get(equipment_type.pk, 0)


def usage_costs_on(types, on) -> dict[int, int]:
    """El mateix per a uns quants tipus, en una consulta. Un tipus sense cap cost d'ús no hi és: no
    és el mateix que un cost de 0 €."""
    last = (
        UsageRate.objects.filter(equipment_type__in=types, valid_from__lte=on)
        .order_by("equipment_type_id", "-valid_from")
        .distinct("equipment_type_id")
    )
    return dict(last.values_list("equipment_type", "cost_per_day_cents"))


def days_of_use(activity) -> int:
    """RN-M03-25 (P-1366): els dies del que s'ha demanat. En un curs, els que tenen alguna pràctica
    del grup programada; si encara no n'hi ha cap, els del calendari. Una assignació ja feta té els
    seus (RN-M03-08): no passa per aquí."""
    if activity.kind == Activity.Kind.COURSE:
        practices = activity.sessions.filter(
            is_practice=True, cancelled=False, reinforcement_for__isnull=True
        )
        starts = practices.values_list("starts_at", flat=True)
        if days := {timezone.localdate(at) for at in starts}:
            return len(days)
    return (activity.ends_on - activity.starts_on).days + 1


def unit_costs(activity, types) -> tuple[dict[int, int], dict[int, int]]:
    """RN-M03-25, per tipus i per unitat: la tarifa del centre habitual del lloc, vigent el primer
    dia, i el cost d'ús del club × els dies (`days_of_use`). La del centre passa davant. Un tipus
    sense cap dels dos costos no surt enlloc."""
    centre, on = proposed_centre(activity.place), activity.starts_on
    rates = rates_on(centre, types, on) if centre else {}
    days = days_of_use(activity)
    return (
        {pk: rate.cost_cents for pk, rate in rates.items()},
        {pk: cents * days for pk, cents in usage_costs_on(types, on).items()},
    )


@dataclass(frozen=True)
class MaterialForecast:
    """El cost de material previst d'una activitat (RN-M09-06)."""

    club_cents: int  # material del club
    rental_cents: int  # lloguers, assignats o demanats: fora amb la factura (RN-M03-10)
    missing: tuple[str, ...] = ()  # tipus sense cap cost posat: mai un zero en silenci
    unpriced: tuple[str, ...] = ()  # peces assignades quan el tipus encara no tenia cost
    unanswered: int = 0  # participants que no han dit si porten algun material obligatori
    places: int = 0  # encara no hi ha cap inscripció: per quantes places s'ha multiplicat

    @property
    def total_cents(self) -> int:
        return self.club_cents + self.rental_cents


def places_if_full(activity, enrolled: int) -> int:
    """RN-M09-06 (P-1364): sense cap inscripció viva (`enrolled`) i abans que l'activitat sigui feta
    o cancel·lada, les places del marge «si s'omple»; si no, 0."""
    if enrolled or not states.is_editable(activity) or not traits.has(activity, "has_enrolment"):
        return 0
    return activity.max_places


def forecast_material_cost(activity) -> MaterialForecast:
    """RN-M09-06. Per a cada unitat, una sola font: la que ja té assignada o, si no, el que ha dit
    que necessita. Un obligatori sense resposta compta com si el necessités (P-1365).

    - De qui ja en té prou (`EquipmentNeed.enough`, P-1358), només el que té assignat.
    - Sense cap inscripció, els obligatoris per les places (`places_if_full`).
    - En un curs, el que s'assigna per a una sessió no treu el que s'havia demanat per a tot el
      curs: compta el més alt dels dos (P-1368). Una peça assignada per a tot el curs sí que el
      treu, com en una sortida, i també que porti la seva.
    - Feta o cancel·lada, només compta el que es va assignar (P-1369)."""
    A = EquipmentAssignment
    club = rental = places = 0
    carried, answered, without_cost = set(), set(), {}
    assigned, by_session = Counter(), Counter()
    for row in A.objects.filter(activity=activity).exclude(status=A.Status.CANCELLED):
        key = (row.enrolment_id, row.equipment_type_id)
        answered.add(key)
        if row.origin == A.Origin.OWN:  # porta el seu: ja no li falta cap unitat
            carried.add(key)
        if row.session_id is None:
            assigned[key] += 1
        if row.status == A.Status.NOT_USED:  # ja se sap que no costa res (RN-M03-09)
            continue
        if row.session_id:
            by_session[key] += row.cost_cents
        if row.origin == A.Origin.RENTED:
            rental += row.cost_cents
        elif row.origin == A.Origin.CLUB:
            club += row.cost_cents
            if not row.cost_cents:
                without_cost[row.pk] = row.equipment_type_id
    # Un cost de 0 € que algú ha posat a mà no és un cost que falta (ENC-151 b).
    chosen = by_hand(without_cost) if without_cost else set()
    free = {kind for pk, kind in without_cost.items() if pk not in chosen}
    lines = {line.equipment_type.pk: line for line in activity_lines(activity)}
    unanswered, needed = [], {}
    if traits.has(activity, "is_diving") and states.is_editable(activity):
        # Un tipus desactivat no es demana a ningú més; qui ja l'havia demanat encara l'espera, i
        # compta (P-1085).
        required = [pk for pk, x in lines.items() if x.is_required and x.equipment_type.active]
        alive = Enrolment.objects.filter(activity=activity, status__in=ALIVE)
        people = list(alive.values_list("pk", flat=True))
        said = {
            (need.enrolment_id, need.equipment_type_id): need.brings_own or need.enough
            for need in EquipmentNeed.objects.filter(enrolment__in=people)
        }
        unanswered = [
            (who, pk) for who in people for pk in required
            if (who, pk) not in said.keys() | answered
        ]  # fmt: skip
        wanted = {key for key, no_more in said.items() if not no_more}
        wanted |= {(who, pk) for who in people for pk in required if (who, pk) not in said}
        for who, pk in wanted - carried:
            quantity = lines[pk].quantity_per_participant if pk in lines else 1
            if quantity > assigned[who, pk]:
                needed[who, pk] = quantity - assigned[who, pk]
        if required and (places := places_if_full(activity, len(people))):
            needed = {(None, pk): places * lines[pk].quantity_per_participant for pk in required}
    kinds = {pk for _who, pk in needed}
    centre_costs, club_costs = unit_costs(activity, kinds | free)
    for (who, pk), quantity in needed.items():
        rented = pk in centre_costs
        cents = quantity * (centre_costs[pk] if rented else club_costs.get(pk, 0))
        # L'assignat per sessions ja és sumat, cada peça al seu origen: aquí, el que falta fins al
        # demanat. Així la factura del centre treu el llogat i no toca el del club (RN-M03-10).
        rest = max(0, cents - by_session[who, pk])
        if rented:
            rental += rest
        else:
            club += rest
    missing = (kinds - centre_costs.keys() | free) - club_costs.keys()
    unpriced = {pk for pk in free if club_costs.get(pk)}
    names = EquipmentType.objects.filter(pk__in=missing | unpriced).order_by("name")
    names = list(names.values_list("pk", "name"))
    return MaterialForecast(
        club, rental,
        missing=tuple(name for pk, name in names if pk in missing),
        unpriced=tuple(name for pk, name in names if pk in unpriced),
        unanswered=len({who for who, _pk in unanswered}), places=places,
    )  # fmt: skip


@dataclass(frozen=True)
class ActivityMaterialCost:
    """`equipment.activity_material_cost` (M03-8): el que necessita el marge del 09."""

    club_use_cents: int  # RN-M03-08 i 10: cost d'ús del material del club fet servir
    rental_cost_estimated_cents: int  # preu de cost dels lloguers (mentre no hi ha factura)
    rental_participant_cents: int  # el que paguen els participants pels lloguers
    per_participant: dict = field(default_factory=dict)  # inscripció → cèntims (RN-M03-09)

    @property
    def rental_margin_cents(self) -> int:
        """RN-M03-07: preu per al participant − preu de cost (pot ser negatiu)."""
        return self.rental_participant_cents - self.rental_cost_estimated_cents


def activity_material_cost(activity) -> ActivityMaterialCost:
    """Cost de material d'una activitat (T-M03-13; RN-M03-07 a 10; CA-M03-08). Lectura: qui el
    mostra comprova MT12; el 09 el fa servir per al marge.

    - Cost per participant: les seves assignacions fetes servir (lliurades o retornades); les no
      fetes servir i les cancel·lades no compten (RN-M03-09).
    - Lloguers: els vius o retornats (previstos, lliurats o retornats), al preu copiat de la tarifa.
    """
    rows = EquipmentAssignment.objects.filter(activity=activity).exclude(
        status__in=(EquipmentAssignment.Status.NOT_USED, EquipmentAssignment.Status.CANCELLED)
    )
    used = (EquipmentAssignment.Status.DELIVERED, EquipmentAssignment.Status.RETURNED)
    club = rental_cost = rental_price = 0
    per_participant: dict = {}
    for row in rows:
        if row.origin == EquipmentAssignment.Origin.RENTED:
            rental_cost += row.cost_cents
            rental_price += row.participant_price_cents
        if row.status in used:
            if row.origin == EquipmentAssignment.Origin.CLUB:
                club += row.cost_cents
            per_participant[row.enrolment_id] = per_participant.get(row.enrolment_id, 0)
            per_participant[row.enrolment_id] += row.cost_cents
    return ActivityMaterialCost(club, rental_cost, rental_price, per_participant)


def rentals_for(activity, centre):
    """`equipment.rentals_for` (M03-8): els lloguers vius o retornats de l'activitat en un centre,
    per casar la factura del centre (09)."""
    return (
        EquipmentAssignment.objects.filter(activity=activity, centre=centre)
        .exclude(
            status__in=(EquipmentAssignment.Status.NOT_USED, EquipmentAssignment.Status.CANCELLED)
        )
        .select_related("equipment_type", "rate")
    )
