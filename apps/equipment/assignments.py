"""Assignar material a un participant (T-M03-08; P-M03-D passos 1-3; RN-M03-01, 02, 03, 06 i 08;
CA-M03-02, 03, 04 i 06; MT6).

- **Del club** (`assign_club`): una peça disponible de la talla. No es pot assignar una peça en
  revisió o de baixa (CA-M03-03), ni una amb la revisió vençuda abans de l'últim dia (CA-M03-04).
  Dues assignacions vives de la mateixa peça amb dies que es toquin les rebutja la base de dades
  (restricció d'exclusió, RN-M03-02; CA-M03-02). Una peça ja lliurada és fora fins al final dels
  seus dies, també abans que comencin (`busy` i `taken`; decisió 132). Cost per al club: dies ×
  cost d'ús vigent el primer dia (RN-M03-08).
- **Llogat** (`assign_rented`): la tarifa vigent el primer dia al centre (actiu) per a aquell tipus;
  es copien el preu de cost i el preu per al participant (de soci o de no soci, segons el preu de la
  inscripció; sense preu de no soci, el de soci [A validar: junta, S-M03-01]; RN-M03-06).
  Sense centre, el que proposa el lloc (`places.proposed_centre_for`, RN-M03-24; CA-M03-23).
  Un **lloguer puntual** porta el cost que ha cobrat el centre, escrit a mà (MT6b; CA-M03-20).
- **Propi** (`assign_own`): cost 0.
- **En canviar les dates** de l'activitat o de la sessió (`follow_dates`, ENC-095), les peces del
  club previstes o lliurades passen als dies nous, dins la mateixa transacció. Si la peça ja és
  ocupada, el canvi tira endavant: una de prevista es queda sense dies, surt marcada (`blocked`) i
  no es pot lliurar fins que es torna a assignar; una de lliurada conserva els dies vells, i així
  continua a «no retornat» (RN-M03-14). El llogat en segueix només els dies: el cost, el preu i el
  càrrec no canvien sols, i qui desa veu quants lloguers ha de revisar amb el centre (RN-M03-06,
  decisió 132). El propi, també només els dies (MAN-72, decisió 133).
- Només per a inscripcions confirmades. Amb l'abast «les seves sessions» (instructor), només a les
  activitats on fa classe. Cada assignació queda al registre.

`available_items` dona les peces que es poden oferir (CA-M03-06). El càrrec al
participant (RN-M03-11; T-M03-11 i ENC-151) el crea `rental_charges.charge_for`, només amb
l'interruptor encès.
"""

import datetime

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.backends.postgresql.psycopg_any import DateRange
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from apps.activities import enrolment as enrolments
from apps.activities import traits
from apps.activities.models import Enrolment, Session
from apps.core import audit

from . import rental_charges
from .access import require
from .centres import rate_on
from .costs import by_hand, usage_cost_on
from .inventory import lock_item, unusable
from .models import EquipmentAssignment, EquipmentItem
from .places import proposed_centre_for
from .typical import NOT_DIVING
from .usage_rates import price_on

ASSIGN = "equipment.assignments.manage"  # MT6
ADHOC = "equipment.rentals.adhoc"  # MT6b
ASSIGNED = "equipment.assignment_created"
DAYS_CHANGED = "equipment.assignment_days_changed"
ORIGIN = EquipmentAssignment.Origin
DELIVERED = EquipmentAssignment.Status.DELIVERED
NO_DAYS = DateRange(empty=True)  # prevista, però la peça és en una altra activitat (ENC-095)
ONE_DAY = datetime.timedelta(days=1)


def days_of(activity, session=None) -> tuple:
    """(Primer, últim) dia de l'activitat o de la sessió d'una classe de reforç."""
    if session is not None:
        day = timezone.localdate(session.starts_at)  # el dia local, no el d'UTC (T-M02-56)
        return day, day
    return activity.starts_on, activity.ends_on


def period_of(activity, session=None) -> DateRange:
    first, last = days_of(activity, session)
    return DateRange(first, last + ONE_DAY)  # com el torna la base de dades: es poden comparar


def busy(period):
    """Assignacions vives de peces del club que no són lliures a `period`: els dies es toquen o la
    peça ja és lliurada i els seus dies encara no s'han acabat (RN-M03-02; decisió 132)."""
    out = Q(
        status=DELIVERED,
        delivered_at__date__lt=period.upper,
        period__endswith__gt=period.lower,
    )
    return EquipmentAssignment.objects.filter(
        out | Q(period__overlap=period),
        item__isnull=False,
        status__in=EquipmentAssignment.LIVE,
    )


def taken(row, period) -> bool:
    """Si la peça de `row` ja és ocupada a `period` o, si `row` ja és lliurada, és d'algú altre
    entre el lliurament i el final de `period`: qui la té la pot recollir un sol cop per a dues
    activitats seves (ENC-111)."""
    counts, days = Q(), period
    if row.status == DELIVERED:
        given = timezone.localdate(row.delivered_at)
        days = DateRange(min(given, period.lower), period.upper)
        # Els dies que es toquen compten sempre: la base de dades no els deixa, ni de qui la té.
        counts = Q(period__overlap=period) | ~Q(enrolment__person=row.enrolment.person_id)
    return busy(days).filter(counts, item=row.item).exclude(pk=row.pk).exists()


def blocked(row, today) -> str:
    """Per què la peça d'una assignació viva no es pot fer servir (RN-M03-03; CA-M03-12); buit, si
    es pot. Acabada l'activitat, també buit: un lliurament que ja es va fer es pot apuntar tard;
    no, si aquells dies la peça era en una altra activitat (RN-M03-02; ENC-095).
    L'últim dia és el d'ara de l'activitat o de la sessió, encara que n'hagin canviat les dates."""
    if row.item is None or row.status not in EquipmentAssignment.LIVE:
        return ""
    if row.period.isempty:
        return str(_("la peça és en una altra activitat aquells dies"))
    last = days_of(row.activity, row.session)[1]
    return unusable(row.item, last) if last >= today else ""


def blocked_activities(today) -> set[int]:
    """Les activitats amb alguna assignació marcada (`blocked`), per a «Material dels
    participants»."""
    rows = EquipmentAssignment.objects.filter(
        item__isnull=False, status__in=EquipmentAssignment.LIVE
    ).select_related("item", "activity", "session")
    return {row.activity_id for row in rows if blocked(row, today)}


def available_items(activity, equipment_type, *, size="", litres=None, session=None):
    """Peces que es poden oferir: disponibles, de la talla, sense revisió vençuda i lliures."""
    last = days_of(activity, session)[1]
    items = EquipmentItem.objects.filter(
        type=equipment_type, status=EquipmentItem.Status.AVAILABLE
    ).exclude(pk__in=busy(period_of(activity, session)).values("item"))
    items = items.filter(Q(next_review_on__isnull=True) | Q(next_review_on__gte=last))
    if size:
        items = items.filter(size=size)
    if litres is not None:
        items = items.filter(litres=litres)
    return items.order_by("code")


def _confirmed(enrolment, by, session, code=ASSIGN):
    require(by, code, session or enrolment.activity)
    # Els dies són els d'ara: qui canvia les dates bloqueja les mateixes files i en aquest ordre.
    if session is not None:
        # `no_key`: qui passa llista té la inscripció i, en desar, necessita la clau de la sessió.
        session.refresh_from_db(from_queryset=Session.objects.select_for_update(no_key=True))
    activity = enrolments.lock(enrolment.activity)
    enrolment = Enrolment.objects.select_for_update().get(pk=enrolment.pk)
    enrolment.activity = activity
    if enrolment.status != Enrolment.Status.CONFIRMED:
        raise ValidationError(_("Només s'assigna material a una inscripció confirmada."))
    if not traits.has(activity, "is_diving"):
        raise ValidationError(NOT_DIVING)
    if session is not None and session.activity_id != activity.pk:
        raise ValidationError(_("Aquesta sessió no és de l'activitat."))
    if session is not None and session.cancelled:
        raise ValidationError(_("Aquesta sessió està cancel·lada."))
    return enrolment


def _create(enrolment, *, by, session, details=None, **fields) -> EquipmentAssignment:
    note = (fields.pop("note", "") or "").strip()
    try:
        with transaction.atomic():
            assignment = EquipmentAssignment.objects.create(
                activity=enrolment.activity, enrolment=enrolment, session=session,
                period=period_of(enrolment.activity, session), created_by=by, note=note, **fields,
            )  # fmt: skip
    except IntegrityError as error:
        if "assignment_item_no_overlap" in str(error):
            raise ValidationError(_("Aquesta peça ja és assignada aquells dies.")) from error
        raise
    audit.record(
        ASSIGNED, actor=by, target=assignment,
        details={"activity": enrolment.activity_id, "origin": assignment.origin,
                 "item": assignment.item_id, "cost_cents": assignment.cost_cents,
                 **(details or {})},
    )  # fmt: skip
    return assignment


def _club_cost(equipment_type, activity, session=None) -> int:
    """RN-M03-08: els dies de l'assignació × el cost d'ús vigent el primer dia."""
    first, last = days_of(activity, session)
    return ((last - first).days + 1) * usage_cost_on(equipment_type, first)


def club_price(enrolment, equipment_type, session=None) -> int | None:
    """RN-M03-11 (ENC-151): el que pagaria el participant per una peça del club, i l'única manera
    de saber-ho. Els dies × el preu d'ús, de soci o de no soci com el de la inscripció,
    de la versió vigent el primer dia de l'activitat. `None`: el tipus no té preu, o és un curs, que
    ja l'inclou (P-1371)."""
    activity = enrolment.activity
    if rental_charges.club_included(activity):
        return None
    price = price_on(equipment_type, activity.starts_on)
    if price is None:
        return None
    first, last = days_of(activity, session)
    member = enrolment.price_kind == Enrolment.PriceKind.MEMBER
    per_day = price.member_price_cents if member else price.non_member_price_cents
    return ((last - first).days + 1) * per_day


def defaults(row) -> tuple[int, int]:
    """El cost i el preu predeterminats d'una assignació del club o llogada (ENC-151 b): els que
    tindria si es fes ara; els del llogat, els de la seva tarifa."""
    if row.origin == ORIGIN.RENTED:
        return row.rate.cost_cents, participant_price(row.enrolment, row.rate)
    row.enrolment.activity = row.activity
    price = club_price(row.enrolment, row.equipment_type, row.session)
    return _club_cost(row.equipment_type, row.activity, row.session), price or 0


def _logged(period) -> str:
    return "" if period.isempty else f"{period.lower}/{period.upper - ONE_DAY}"


@transaction.atomic
def follow_dates(activity, *, by, session=None, request=None) -> list[str]:
    """RN-M03-02 i 06 (ENC-095, 105 i 116): les peces del club previstes o lliurades d'una
    activitat, o d'una sessió, passen als dies d'ara, amb el cost recalculat; el llogat i el propi,
    només els dies. Es registra al 02 (`register_date_follower`), que hi crida amb l'activitat ja
    bloquejada. Torna els avisos de quantes cal tornar a assignar, quantes de lliurades no hi han
    cabut i quants lloguers cal revisar."""
    period, today = period_of(activity, session), timezone.localdate()
    stuck = kept = rented = charged = owing = priced = 0
    live = EquipmentAssignment.objects.filter(
        activity=activity, session=session, status__in=EquipmentAssignment.LIVE
    )
    # Primer les peces, per ordre, i després les assignacions: ningú més no les pot assignar.
    for pk in sorted(set(live.filter(item__isnull=False).values_list("item", flat=True))):
        lock_item(pk)
    rows = live.select_for_update(of=("self",)).select_related("item__type").order_by("pk")
    hand_made = by_hand([row.pk for row in rows])
    # La peça és per a qui ja la té; després, per a qui hi tenia dies; al final, per a qui l'espera.
    for row in sorted(rows, key=lambda r: (r.status != DELIVERED, r.period.isempty)):
        row.activity, row.session = activity, session
        if row.period != period:
            old = {"period": _logged(row.period), "cost_cents": row.cost_cents}
            if row.item is None:  # llogat o propi: el cost, el preu i el càrrec es queden com són
                row.period = period
                rented += row.origin == ORIGIN.RENTED
            elif not taken(row, period):
                row.period = period
                charged += bool(row.charge_id)  # el preu i el càrrec es queden, com al lloguer
                if row.pk in hand_made:  # el va posar algú, amb un motiu: no es perd (ENC-151 b)
                    priced += 1
                else:
                    row.cost_cents = _club_cost(row.item.type, activity, session)
            elif row.status != DELIVERED:
                row.period = NO_DAYS
            row.save(update_fields=["period", "cost_cents"])
            new = {"period": _logged(row.period), "cost_cents": row.cost_cents}
            audit.record_changes(
                DAYS_CHANGED, actor=by, target=row, request=request,
                changes={name: (old[name], new[name]) for name in old},
            )  # fmt: skip
        owing += bool(row.charge_id) and row.period != period  # no s'anul·la cap càrrec sol
        if row.status == DELIVERED:
            kept += row.period != period
        else:
            stuck += bool(blocked(row, today))
    notices = []
    if stuck:
        text = ngettext(
            "Cal tornar a assignar %(count)s peça del club: amb les dates noves no es pot lliurar.",
            "Cal tornar a assignar %(count)s peces del club: amb les dates noves no es poden "
            "lliurar.",
            stuck,
        )
        notices.append(text % {"count": stuck})
    if kept:
        text = ngettext(
            "Hi ha %(count)s peça ja lliurada que els dies nous, o abans, és en una altra "
            "activitat: conserva els dies vells. Recull-la i assigna'n una altra.",
            "Hi ha %(count)s peces ja lliurades que els dies nous, o abans, són en una altra "
            "activitat: conserven els dies vells. Recull-les i assigna'n unes altres.",
            kept,
        )
        notices.append(text % {"count": kept})
    if rented:
        text = ngettext(
            "Cal revisar %(count)s lloguer amb el centre: té els dies nous, però el cost i el preu "
            "no han canviat.",
            "Cal revisar %(count)s lloguers amb el centre: tenen els dies nous, però el cost i el "
            "preu no han canviat.",
            rented,
        )
        notices.append(text % {"count": rented})
    if charged:
        text = ngettext(
            "Cal revisar %(count)s peça del club que es cobra: té els dies nous, però el càrrec no "
            "ha canviat.",
            "Cal revisar %(count)s peces del club que es cobren: tenen els dies nous, però els "
            "càrrecs no han canviat.",
            charged,
        )
        notices.append(text % {"count": charged})
    if priced:
        text = ngettext(
            "Cal revisar el cost de %(count)s peça del club: es va canviar a mà i, amb els dies "
            "nous, no s'ha tocat.",
            "Cal revisar el cost de %(count)s peces del club: es va canviar a mà i, amb els dies "
            "nous, no s'ha tocat.",
            priced,
        )
        notices.append(text % {"count": priced})
    if owing:
        text = ngettext(
            "Cal revisar el càrrec de %(count)s peça del club que no pot tenir els dies nous: no "
            "s'ha anul·lat i encara es cobra.",
            "Cal revisar els càrrecs de %(count)s peces del club que no poden tenir els dies "
            "nous: no s'han anul·lat i encara es cobren.",
            owing,
        )
        notices.append(text % {"count": owing})
    return notices


@transaction.atomic
def assign_club(enrolment, item, *, by, session=None, note="", tell=True) -> EquipmentAssignment:
    """Amb els càrrecs encesos i un preu d'ús, el participant en té un càrrec (`tell`, com al
    lloguer). Apagats, l'assignació no guarda cap preu: enlloc no pot sortir-ne cap."""
    enrolment = _confirmed(enrolment, by, session)
    item = lock_item(item.pk)
    if why := unusable(item, days_of(enrolment.activity, session)[1]):
        raise ValidationError(_("No es pot assignar: %(why)s.") % {"why": why})
    period = period_of(enrolment.activity, session)
    if busy(period).filter(item=item).exclude(period__overlap=period).exists():
        raise ValidationError(
            _("Aquesta peça ja és lliurada: no és lliure fins que s'acabin els seus dies.")
        )
    price = club_price(enrolment, item.type, session) if rental_charges.enabled() else None
    assignment = _create(
        enrolment, by=by, session=session, equipment_type=item.type, origin=ORIGIN.CLUB, item=item,
        cost_cents=_club_cost(item.type, enrolment.activity, session),
        participant_price_cents=price or 0, note=note,
    )  # fmt: skip
    rental_charges.charge_for(assignment, by=by, tell=tell)
    return assignment


def participant_price(enrolment, rate) -> int:
    """El que paga pel lloguer: el preu de no soci, si la tarifa en té."""
    if enrolment.price_kind == Enrolment.PriceKind.NON_MEMBER and rate.non_member_price_cents:
        return rate.non_member_price_cents
    return rate.member_price_cents


@transaction.atomic
def assign_rented(
    enrolment, equipment_type, centre=None, *, by, session=None, note="", cost_cents=None, tell=True
) -> EquipmentAssignment:
    """Sense centre, el proposat pel lloc (RN-M03-24, T-M03-26); es pot triar qualsevol altre.
    Amb `cost_cents`, és un lloguer puntual (MT6b; CA-M03-20): el cost és el que ha cobrat el
    centre i el preu per al participant, el de la tarifa. Sense tarifa, encara no es pot
    registrar (el «sense preu» de l'addenda de la 059 és [A validar]). Sense `tell`, l'avís del
    càrrec l'envia qui el crida (`rental_charges.notify_all`)."""
    adhoc = cost_cents is not None
    enrolment = _confirmed(enrolment, by, session, ADHOC if adhoc else ASSIGN)
    centre = centre or proposed_centre_for(enrolment.activity, session)
    if centre is None:
        raise ValidationError(_("Tria el centre on es lloga el material."))
    rate = rate_on(centre, equipment_type, days_of(enrolment.activity, session)[0])
    if rate is None:
        raise ValidationError(_("Aquest centre no té cap tarifa vigent per a aquest material."))
    assignment = _create(
        enrolment, by=by, session=session, equipment_type=equipment_type, origin=ORIGIN.RENTED,
        centre=centre, rate=rate, cost_cents=cost_cents if adhoc else rate.cost_cents,
        participant_price_cents=participant_price(enrolment, rate), note=note,
        details={"rate_cost_cents": rate.cost_cents} if adhoc else None,
    )  # fmt: skip
    rental_charges.charge_for(assignment, by=by, tell=tell)  # RN-M03-11, amb l'interruptor
    return assignment


def charge_ahead(enrolment, *, item=None, equipment_type=None, centre=None) -> int:
    """El càrrec que es crearia en assignar-l'hi, per dir-ho abans; 0, si no n'hi hauria cap."""
    activity = enrolment.activity
    if not rental_charges.enabled():
        return 0
    if item:
        return club_price(enrolment, item.type) or 0
    centre = centre or proposed_centre_for(activity)
    rate = rate_on(centre, equipment_type, days_of(activity)[0]) if centre else None
    return participant_price(enrolment, rate) if rate else 0


@transaction.atomic
def assign_own(enrolment, equipment_type, *, by, session=None) -> EquipmentAssignment:
    enrolment = _confirmed(enrolment, by, session)
    return _create(
        enrolment, by=by, session=session, equipment_type=equipment_type, origin=ORIGIN.OWN,
        cost_cents=0, participant_price_cents=0,
    )  # fmt: skip
