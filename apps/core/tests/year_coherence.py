"""Que el conjunt «any» tingui sentit de punta a punta (docs/guies/dades-demo-any.md): el que cap
app no pot mirar sola. Tot surt de la BASE carregada, sense els serveis que l'han escrita; el que
quadra amb les taules de la guia ja ho mira el `year_checks.py` de cada app."""

import datetime
import re
from collections import Counter, defaultdict

from django.apps import apps
from django.db import models
from django.db.migrations.recorder import MigrationRecorder
from django.db.models import Sum
from django.utils import timezone

from apps.activities.models import (
    Activity,
    Attendance,
    CustomFieldValue,
    DiverCertification,
    Enrolment,
    EnvironmentalResult,
    Session,
)
from apps.core import demo_images, demo_year
from apps.core.models import AuditEntry, Charge, Payment
from apps.core.persons import ANONYMOUS_EMAIL_DOMAIN, age_on
from apps.equipment.models import EquipmentAssignment, EquipmentItem, PlaceUsualCentre
from apps.expenses.models import Expense, ExpenseAllocation, OtherIncome, VolunteerHours
from apps.licences.models import Licence
from apps.margins import calc
from apps.margins.models import MarginSnapshot, PeriodEvent
from apps.margins.services import activity_margin
from apps.members import cards
from apps.members.models import AnnualFee, Member, MemberRequest
from apps.treasury import demo_year_bank
from apps.treasury.models import CashCount, Movement, StatementLineState
from apps.website import media
from apps.website.models import ActivityPhoto, MediaAsset, NewsItem, Page

S = Member.Status
LIVE = (S.ACTIVE, S.UNPAID)
E = Enrolment.Status
M = Movement.Kind


def _day(moment):
    return timezone.localdate(moment)


def _none(wrong):
    wrong = list(wrong)
    assert not wrong, f"{len(wrong)}:\n" + "\n".join(map(str, wrong))


def _hour(moment):
    return f"{timezone.localtime(moment):%d/%m/%Y %H:%M}"


# --- Socis ------------------------------------------------------------------------------------


def _memberships() -> dict[int, list[tuple]]:
    """{persona: [(primer dia, últim dia o res)]} dels dies que ha estat soci, de l'historial."""
    found = defaultdict(list)
    for member in Member.objects.prefetch_related("status_changes"):
        since = None
        for change in sorted(member.status_changes.all(), key=lambda c: c.pk):
            live = change.to_status in LIVE
            if live and since is None:
                since = change.effective_on
            elif not live and since is not None:
                found[member.person_id].append((since, change.effective_on))
                since = None
        if since is not None:
            found[member.person_id].append((since, None))
    return found


def _was_member(periods, person_id, day) -> bool:
    return any(a <= day and (b is None or day <= b) for a, b in periods.get(person_id, ()))


def check_hi_ha_101_socis(year):
    found = Counter(Member.objects.values_list("status", flat=True))
    assert (found[S.ACTIVE], found[S.UNPAID]) == (96, 5), found


def check_l_historial_de_cada_soci_no_te_forats(year):
    wrong = []
    for member in Member.objects.prefetch_related("status_changes"):
        changes = sorted(member.status_changes.all(), key=lambda c: c.pk)
        status, kind, day, at = "", None, None, None
        for change in changes:
            if (change.from_status, change.from_type_id) != (status, kind):
                wrong.append(f"{member}: ve de {change.from_status}, i era {status}")
            if day and (change.effective_on < day or change.created_at < at):
                wrong.append(f"{member}: {change.effective_on} després de {day}")
            status, kind = change.to_status, change.to_type_id
            day, at = change.effective_on, change.created_at
        if (status, kind) != (member.status, member.type_id):
            wrong.append(f"{member}: l'historial acaba a {status} i la fitxa és {member.status}")
        if (member.status == S.LEFT) != (member.left_on is not None):
            wrong.append(f"{member}: {member.status} amb data de baixa {member.left_on}")
        if member.left_on and member.left_on < member.joined_on:
            wrong.append(f"{member}: baixa el {member.left_on}, alta el {member.joined_on}")
    _none(wrong)


def check_sol_licitud_aprovacio_quota_i_pagament_en_ordre(year):
    wrong = []
    for row in MemberRequest.objects.exclude(resolved_at=None).select_related("person"):
        if row.created_at > row.resolved_at:
            wrong.append(f"{row.person}: {row.kind} resolta abans de demanar-la")
    joins = MemberRequest.objects.filter(kind="join", status="approved", member__isnull=False)
    for row in joins.select_related("member__person"):
        approved = _day(row.resolved_at)
        fees = AnnualFee.objects.filter(
            member=row.member, charge__created_at__gte=row.created_at
        ).select_related("charge")
        for fee in fees:
            if _day(fee.charge.created_at) < approved:
                wrong.append(f"{row.member}: quota abans de l'aprovació del {approved}")
        if row.member.joined_on and _day(row.created_at) > approved:
            wrong.append(f"{row.member}: alta abans de la sol·licitud")
    for fee in AnnualFee.objects.select_related("charge", "member__person"):
        for payment in fee.charge.payments.exclude(paid_at=None):
            if payment.paid_at < fee.charge.created_at:
                wrong.append(f"{fee.member}: paga el {payment.paid_at} una quota posterior")
        if fee.charge.created_at.date() < demo_year.START:
            wrong.append(f"{fee.member}: quota d'abans de l'inici")
    _none(wrong)


def check_el_valid_fins_al_surt_de_l_ultima_quota_pagada(year):
    """Un any des de l'últim pagament, i cap soci al corrent sense quota que ho digui."""
    wrong = []
    for pk in Member.objects.filter(status__in=LIVE).values_list("pk", flat=True):
        member = cards.load_member(pk)
        card = cards.active_card(member)
        until = cards.validity(member, card).until if card else None
        paid = Payment.objects.filter(
            charge__annual_fee__member=pk, charge__annual_fee__kind="annual",
            charge__status="paid", cancellation=None,
        )  # fmt: skip
        last = max((_day(p.paid_at) for p in paid), default=None)
        supplement = AnnualFee.objects.filter(
            member=pk, kind="type_change_supplement", charge__status="paid"
        ).exists()
        part = AnnualFee.objects.filter(member=pk, kind="instalment").exists()
        exempt = AnnualFee.objects.filter(member=pk, exemption__isnull=False).exists()
        if last and until and not (supplement or part or exempt):
            expected = last.replace(year=last.year + 1)
            if until != expected:
                wrong.append(f"{member}: vàlid fins al {until}, i va pagar el {last}")
        owes = AnnualFee.objects.filter(member=pk).exclude(
            charge__status__in=("paid", "void")
        ).exists()  # fmt: skip
        if member.status == S.ACTIVE and until and until < year.today and not owes:
            wrong.append(f"{member}: actiu, caducat el {until} i sense cap quota per pagar")
    _none(wrong)


# --- Inscripcions -----------------------------------------------------------------------------


def _enrolments():
    return Enrolment.objects.select_related(
        "activity__outing_type", "activity__min_level", "person", "charge"
    )


def _name(row) -> str:
    return f"{row.activity} ({row.activity.starts_on:%d/%m/%Y}) · {row.person} [{row.status}]"


def check_ningu_inscrit_abans_de_l_alta_ni_despres_de_la_baixa(year):
    """El preu de soci és de qui n'era el dia que s'inscriu, i encara n'és el de l'activitat."""
    periods, wrong = _memberships(), []
    for row in _enrolments():
        enrolled = _was_member(periods, row.person_id, _day(row.created_at))
        if enrolled != (row.price_kind == Enrolment.PriceKind.MEMBER):
            wrong.append(f"{_name(row)}: el {_hour(row.created_at)} paga com a {row.price_kind}")
        if row.status not in Enrolment.LIVE or row.activity.open_to_non_members:
            continue
        if not _was_member(periods, row.person_id, row.activity.starts_on):
            wrong.append(f"{_name(row)}: el dia de l'activitat no és soci")
    _none(wrong)


def check_s_inscriuen_a_temps_i_paguen_abans(year):
    wrong = []
    for row in _enrolments():
        activity = row.activity
        late = row.created_at > activity.registration_closes_at
        if late and row.channel != Enrolment.Channel.DESK:
            wrong.append(f"{_name(row)}: inscripció el {_hour(row.created_at)}, fora de termini")
        if row.created_at < activity.created_at:
            wrong.append(f"{_name(row)}: inscripció abans de crear l'activitat")
        if row.charge is None or row.status != E.CONFIRMED:
            continue
        for payment in row.charge.payments.filter(cancellation=None):
            if _day(payment.paid_at) > activity.starts_on:
                wrong.append(f"{_name(row)}: paga el {_hour(payment.paid_at)}")
    _none(wrong)


def check_cap_activitat_passa_de_l_aforament(year):
    """Ni ara ni cap dia: cada plaça s'ocupa quan s'inscriu i es deixa quan es cancel·la."""
    wrong = []
    for activity in Activity.objects.all():
        taken = Enrolment.objects.filter(activity=activity, status__in=Enrolment.OCCUPYING).count()
        if taken > activity.max_places:
            wrong.append(f"{activity}: {taken} de {activity.max_places}")
        waiting = Enrolment.objects.filter(activity=activity, status=E.WAITLISTED).count()
        if waiting and taken < activity.max_places and activity.status == "open":
            wrong.append(f"{activity}: {waiting} esperen i hi ha lloc ({taken})")
    _none(wrong)


def _hours(activity) -> list[tuple]:
    """[(comença, acaba)] d'una activitat: les sessions o, si no en té, el dia amb el programa.
    Sense hora de final, una de busseig dura tres hores i una altra, dues."""
    sessions = [
        s for s in activity.sessions.all() if not s.cancelled and not s.reinforcement_for_id
    ]
    if sessions:
        return [(s.starts_at, s.ends_at) for s in sessions]
    blocks = list(activity.programme_blocks.all())
    if activity.ends_on > activity.starts_on or not blocks:
        midnight = datetime.time.min
        ends = activity.ends_on + datetime.timedelta(days=1)
        return [tuple(timezone.make_aware(datetime.datetime.combine(d, midnight))
                      for d in (activity.starts_on, ends))]  # fmt: skip
    first = min(b.starts_at for b in blocks)
    starts = timezone.make_aware(datetime.datetime.combine(activity.starts_on, first))
    diving = activity.outing_type and activity.outing_type.is_diving
    last = max(b.ends_at or b.starts_at for b in blocks)
    ends = timezone.make_aware(datetime.datetime.combine(activity.starts_on, last))
    if last == first:
        ends = starts + datetime.timedelta(hours=3 if diving else 2)
    return [(starts, ends)]


def _agenda() -> dict[int, list[tuple]]:
    """{persona: [(comença, acaba, què, paper)]} de tot el que fa: hi va, hi dona classe."""
    found, hours, held_by = defaultdict(list), {}, {}
    held = Activity.objects.exclude(status="cancelled").select_related("outing_type")
    for activity in held.prefetch_related("sessions__instructors", "programme_blocks"):
        hours[activity.pk], held_by[activity.pk] = _hours(activity), activity
        for session in activity.sessions.all():
            if session.cancelled:
                continue
            for teacher in session.instructors.all():
                found[teacher.pk].append((session.starts_at, session.ends_at, activity, "classe"))
    missed = set(
        Attendance.objects.filter(present=False, session=None).values_list("enrolment", flat=True)
    )
    gone = set(
        Attendance.objects.filter(present=False)
        .exclude(session=None).values_list("enrolment", "session__starts_at")
    )  # fmt: skip
    for row in Enrolment.objects.filter(status__in=(E.CONFIRMED, E.PENDING_PAYMENT, E.OFFERED)):
        if row.activity_id not in hours or row.pk in missed:
            continue
        for starts, ends in hours[row.activity_id]:
            if (row.pk, starts) not in gone:
                found[row.person_id].append((starts, ends, held_by[row.activity_id], "hi va"))
    for session in Session.objects.exclude(reinforcement_for=None).select_related(
        "reinforcement_for", "activity"
    ):
        who = session.reinforcement_for.person_id
        found[who].append((session.starts_at, session.ends_at, session.activity, "reforç"))
    return found


def _clashes():
    people = apps.get_model("core", "Person").objects.in_bulk()
    for person, rows in _agenda().items():
        rows = sorted(rows, key=lambda row: row[:2])
        for i, one in enumerate(rows):
            for other in rows[i + 1 :]:
                if other[0] >= one[1]:
                    break
                yield people[person], one, other


def check_ningu_a_dos_llocs_alhora(year):
    """Tret del xoc d'instructor posat expressament, que és a l'última taula de 9.3."""
    meant = {
        (row["Instructor"], year.day(row["Dia"]),
         frozenset(year.get("activity", row[code]).pk for code in ("Un curs", "L'altre")))
        for row in demo_year.tables("9.3")[3]
    }  # fmt: skip
    clashes = list(_clashes())
    found = {(str(p), _day(a[0]), frozenset((a[2].pk, b[2].pk))) for p, a, b in clashes}
    assert meant and meant <= found, f"no hi ha el xoc de la guia: {meant - found}"
    _none(
        f"{person}: {_hour(one[0])} {one[2]} ({one[3]}) i {_hour(other[0])} {other[2]} ({other[3]})"
        for person, one, other in clashes
        if (str(person), _day(one[0]), frozenset((one[2].pk, other[2].pk))) not in meant
    )


def _level_days() -> dict[int, list[tuple]]:
    """{persona: [(rang, des de quan compta)]}, sense les rebutjades ni les retirades."""
    found = defaultdict(list)
    rows = DiverCertification.objects.filter(rejected_at=None).exclude(level=None)
    for row in rows.select_related("level"):
        found[row.person_id].append((row.level.rank, row.issued_on or _day(row.created_at)))
    return found


def _licence_days() -> dict[int, list[tuple]]:
    found = defaultdict(list)
    for row in Licence.objects.filter(status__in=("active", "expired")).exclude(expires_on=None):
        found[row.person_id].append(
            (row.starts_on or row.expires_on.replace(month=1, day=1), row.expires_on)
        )
    return found


def check_cadascu_te_el_nivell_la_llicencia_i_l_edat(year):
    """El dia que comença l'activitat, tret del requisit que algú ha acceptat. A una de futura
    val també la que ja s'ha pagat per a aquell dia i encara es tramita (8.2): l'app ho avisa."""
    levels, licences, wrong = _level_days(), _licence_days(), []
    rows = _enrolments().filter(status=E.CONFIRMED, requirements_accepted_at=None)
    for row in rows.exclude(activity__status="cancelled"):
        activity, who, day = row.activity, row.person_id, row.activity.starts_on
        diving = activity.kind == "course" or activity.outing_type.is_diving
        if diving and activity.min_level:
            held = [rank for rank, since in levels[who] if since <= day]
            if max(held, default=0) < activity.min_level.rank:
                wrong.append(f"{_name(row)}: nivell {held}, cal {activity.min_level}")
        if activity.licence_required:
            in_process = day > year.today and Licence.objects.filter(
                person=who, status__in=("paid", "filed"), starts_on__lte=day, expires_on__gte=day
            )
            if not in_process and not any(since <= day <= until for since, until in licences[who]):
                wrong.append(f"{_name(row)}: sense llicència; en té {licences[who]}")
        if activity.min_age and row.person.birth_date:
            if (age := age_on(row.person.birth_date, day)) < activity.min_age:
                wrong.append(f"{_name(row)}: {age} anys, en calen {activity.min_age}")
    _none(wrong)


def check_cadascu_paga_el_preu_de_l_activitat(year):
    wrong = []
    for row in _enrolments():
        activity = row.activity
        price = (
            activity.price_member_cents
            if row.price_kind == Enrolment.PriceKind.MEMBER
            else activity.price_non_member_cents
        )
        if row.price_cents != price:
            wrong.append(f"{_name(row)}: {row.price_cents}, i val {price}")
        if row.charge and row.charge.amount_cents != row.price_cents:
            wrong.append(f"{_name(row)}: càrrec de {row.charge.amount_cents}, i {row.price_cents}")
        if row.charge and row.charge.person_id != row.person_id:
            wrong.append(f"{_name(row)}: el càrrec és de {row.charge.person}")
        if (
            row.status == E.CONFIRMED
            and price
            and (row.charge is None or row.charge.status != "paid")
        ):
            wrong.append(f"{_name(row)}: confirmada sense pagar")
    _none(wrong)


# --- Instructors ------------------------------------------------------------------------------


def check_els_instructors_son_socis_titulats_i_amb_llicencia(year):
    periods, levels, licences, wrong = _memberships(), _level_days(), _licence_days(), set()
    sessions = Session.objects.filter(cancelled=False).select_related(
        "activity__catalogue_entry__instructor_level"
    )
    for session in sessions.prefetch_related("instructors"):
        day, entry = _day(session.starts_at), session.activity.catalogue_entry
        needed = entry.instructor_level.rank if entry and entry.instructor_level else 4  # IN1E
        for person in session.instructors.all():
            if not _was_member(periods, person.pk, day):
                wrong.add(f"{person}: {session.activity}, no és soci")
            if max((r for r, since in levels[person.pk] if since <= day), default=0) < needed:
                wrong.add(f"{person}: {session.activity}, sense la titulació")
            if day <= year.today and not any(a <= day <= b for a, b in licences[person.pk]):
                wrong.add(f"{person}: {session.activity} el {day}, sense llicència")
    _none(sorted(wrong))


# --- Material ---------------------------------------------------------------------------------


def _out_of_use() -> dict[int, list[tuple]]:
    """{peça: [(des de, fins a)]} dels moments que era en revisió o donada de baixa."""
    found, since = defaultdict(list), {}
    entries = AuditEntry.objects.filter(
        target_type="equipment.equipmentitem", field="status"
    ).order_by("pk")  # fmt: skip
    for entry in entries:
        item = int(entry.target_id)
        if entry.new_value in ("in_review", "retired"):
            since.setdefault(item, entry.created_at)
        elif item in since:
            found[item].append((since.pop(item), entry.created_at))
    for item, start in since.items():
        found[item].append((start, None))
    return found


def check_cada_peca_es_a_un_sol_lloc_i_disponible(year):
    wrong, last, out = [], {}, _out_of_use()
    used = EquipmentAssignment.objects.filter(origin="club").exclude(
        status__in=("cancelled", "not_used")
    )
    for row in used.select_related("item", "activity", "enrolment__person").order_by(
        "period", "pk"
    ):
        item, days = row.item, row.period
        if item.pk in last and days.lower < last[item.pk].period.upper:
            wrong.append(f"{item}: {row.activity} ({days}) i {last[item.pk].activity}")
        last[item.pk] = row
        if item.purchased_on and days.lower < item.purchased_on:
            wrong.append(f"{item}: a {row.activity} abans de comprar-la")
        if row.delivered_at:
            if row.returned_at and row.returned_at < row.delivered_at:
                wrong.append(f"{item}: torna abans de sortir ({row.activity})")
            if not days.lower - datetime.timedelta(days=15) <= _day(row.delivered_at) < days.upper:
                wrong.append(f"{item}: lliurada el {_day(row.delivered_at)}, i és per al {days}")
            for start, end in out[item.pk]:
                if start < row.delivered_at and (end is None or row.delivered_at < end):
                    wrong.append(f"{item}: lliurada a {row.activity} en revisió o de baixa")
        if row.status == "planned" and item.status != EquipmentItem.Status.AVAILABLE:
            wrong.append(f"{item}: preparada per a {row.activity} i és {item.status}")
    _none(wrong)


def check_el_material_es_de_qui_hi_va(year):
    rows = EquipmentAssignment.objects.exclude(status__in=("cancelled", "not_used"))
    _none(
        f"{_name(row.enrolment)}: {row}"
        for row in rows.select_related("enrolment__activity", "enrolment__person")
        if row.enrolment.status not in (E.CONFIRMED, E.PENDING_PAYMENT)
        or row.enrolment.activity_id != row.activity_id
    )


# --- Diners -----------------------------------------------------------------------------------


def check_cada_carrec_pagat_te_pagament_i_moviment(year):
    wrong = []
    incomes = defaultdict(list)
    for row in Movement.objects.filter(kind=M.INCOME, reversal=None):
        incomes[row.payment_id].append(row.amount_cents)
    for charge in Charge.objects.prefetch_related("payments__cancellation"):
        live = [p for p in charge.payments.all() if not hasattr(p, "cancellation")]
        paid = [p.amount_cents for p in live if p.paid_at]
        if charge.status == "paid" and sum(paid) != charge.amount_cents:
            wrong.append(f"{charge}: pagat {paid} de {charge.amount_cents}")
        if charge.status in ("pending", "void") and paid:
            wrong.append(f"{charge}: {charge.status} amb {paid} pagats")
        for payment in live:
            if payment.paid_at and incomes[payment.pk] != [payment.amount_cents]:
                wrong.append(
                    f"{charge}: pagament de {payment.amount_cents}, moviments {incomes[payment.pk]}"
                )
    _none(wrong)


def check_cada_devolucio_te_el_seu_origen(year):
    wrong, back = [], Counter()
    for row in Movement.objects.filter(kind__in=(M.REFUND, M.RETURN)).select_related(
        "payment", "linked_movement"
    ):
        if row.payment_id is None:
            wrong.append(f"{row}: sense el cobrament d'origen")
            continue
        back[row.payment_id] += row.amount_cents
        if row.value_date < _day(row.payment.paid_at):
            wrong.append(f"{row}: abans de cobrar-lo")
    for payment in Payment.objects.filter(pk__in=back):
        if back[payment.pk] > payment.amount_cents:
            wrong.append(f"{payment}: torna {back[payment.pk]} de {payment.amount_cents}")
    _none(wrong)


def check_el_banc_i_la_caixa_quadren(year):
    """Fins al dia conciliat (13.6), les línies dels extractes sumen el saldo del banc; i cada
    arqueig compta el que diuen els moviments de la caixa fins aquell dia, sense el seu ajust."""
    wrong, signed, until = [], {"in": 1, "out": -1}, demo_year_bank.RECONCILED_UNTIL
    lines = StatementLineState.objects.filter(statement_line__value_date__lte=until).exclude(
        statement_line__batch__status="undone"
    )
    for state in lines.exclude(status__in=("reconciled", "excluded")):
        wrong.append(f"{state.statement_line}: sense casar")
    said = lines.aggregate(total=Sum("statement_line__amount_cents"))["total"]
    rows = Movement.objects.filter(account__kind="bank", value_date__lte=until)
    total = sum(signed[row.direction] * row.amount_cents for row in rows)
    if total != said:
        wrong.append(f"banc fins al {until}: l'extracte suma {said} i els moviments, {total}")
    for count in CashCount.objects.all():
        rows = Movement.objects.filter(
            account=count.account, value_date__lte=count.counted_on,
            recorded_at__lt=count.recorded_at,
        ).exclude(kind=M.CASH_ADJUSTMENT, value_date=count.counted_on)  # fmt: skip
        total = sum(signed[row.direction] * row.amount_cents for row in rows)
        if total != count.computed_cents:
            wrong.append(f"arqueig del {count.counted_on}: {total} ≠ {count.computed_cents}")
    _none(wrong)


def check_el_marge_congelat_es_el_d_ara(year):
    wrong = []
    for snapshot in MarginSnapshot.objects.filter(superseded_by=None).select_related("activity"):
        now = activity_margin(snapshot.activity, calc.REAL).margin_cents
        if now != snapshot.margin_cents:
            wrong.append(f"{snapshot.activity}: congelat {snapshot.margin_cents}, ara {now}")
    _none(wrong)


def check_cap_moviment_en_un_periode_ja_tancat(year):
    events, wrong = defaultdict(list), []
    for event in PeriodEvent.objects.select_related("period").order_by("at", "pk"):
        events[event.period].append(event)
    for period, steps in events.items():
        for i, step in enumerate(steps):
            if step.action != PeriodEvent.Action.CLOSE:
                continue
            until = steps[i + 1].at if i + 1 < len(steps) else timezone.now()
            rows = Movement.objects.filter(
                value_date__range=(period.starts_on, period.ends_on),
                recorded_at__gt=step.at, recorded_at__lt=until,
            )  # fmt: skip
            wrong += [f"{period}: {row} apuntat el {_hour(row.recorded_at)}" for row in rows]
    _none(wrong)


def check_les_despeses_en_ordre_i_a_prop_de_l_activitat(year):
    wrong = []
    for row in Expense.objects.select_related("paid_movement", "supplier"):
        name = f"{row.supplier} {row.invoice_date} «{row.description}»"
        if not demo_year.START <= row.invoice_date <= year.today:
            wrong.append(f"{name}: fora del període")
        if row.paid_movement and row.paid_movement.value_date < row.invoice_date:
            wrong.append(f"{name}: pagada abans, el {row.paid_movement.value_date}")
        if row.paid_movement and row.paid_movement.amount_cents != row.amount_cents:
            wrong.append(
                f"{name}: {row.amount_cents}, i se'n paguen {row.paid_movement.amount_cents}"
            )
        shared = ExpenseAllocation.objects.filter(expense=row).aggregate(t=Sum("amount_cents"))["t"]
        if (shared or 0) > row.amount_cents:
            wrong.append(f"{name}: repartida per {shared}")
    month = datetime.timedelta(days=45)
    for part in ExpenseAllocation.objects.select_related("expense", "activity"):
        day, activity = part.expense.invoice_date, part.activity
        if not activity.starts_on - month <= day <= activity.ends_on + month:
            wrong.append(
                f"{activity} ({activity.starts_on}): «{part.expense.description}» del {day}"
            )
    for row in OtherIncome.objects.select_related("movement"):
        if row.movement and row.movement.amount_cents != row.amount_cents:
            wrong.append(f"{row}: {row.movement.amount_cents} al compte")
    _none(wrong)


def check_les_hores_de_voluntariat_son_de_qui_hi_va_anar(year):
    """Dues o tres hores per persona: qui no es presenta no en fa cap."""
    wrong = []
    for row in demo_year.table("13.5"):
        if not (found := re.fullmatch(r"(.+) \((S\d+)\)", row["Descripció"])):
            continue
        activity = year.get("activity", found[2])
        there = Enrolment.objects.filter(activity=activity, status=E.CONFIRMED)
        count = there.exclude(attendance__present=False).count()
        done = VolunteerHours.objects.get(date=activity.starts_on, description=found[1])
        if not count or done.hours not in (2 * count, 3 * count):
            wrong.append(f"{activity} ({found[2]}): {done.hours} h, i hi van anar {count}")
    _none(wrong)


def check_cada_vaixell_es_del_centre_del_lloc_i_a_la_seva_tarifa(year):
    """El proveïdor és el centre habitual del lloc, i l'import, els inscrits pel cost del dia."""
    wrong, seen = [], 0
    centres = {
        row.place_id: row.centre for row in PlaceUsualCentre.objects.select_related("centre")
    }
    for part in ExpenseAllocation.objects.filter(
        expense__description__startswith="Vaixell i ampolles"
    ).select_related("expense__supplier", "activity"):
        expense, activity, seen = part.expense, part.activity, seen + 1
        centre = centres.get(activity.place_id)
        if centre is None or expense.supplier.name != centre.name:
            wrong.append(f"{activity} ({activity.starts_on}): {expense.supplier}, i és de {centre}")
            continue
        rate = centre.rates.filter(
            label__startswith="Immersió amb vaixell", valid_from__lte=activity.starts_on
        ).order_by("-valid_from", "-pk").first()  # fmt: skip
        people = Enrolment.objects.filter(activity=activity, status=E.CONFIRMED).count()
        if not rate or expense.amount_cents != people * rate.cost_cents:
            wrong.append(
                f"{activity} ({activity.starts_on}): {expense.amount_cents}, {people} hi són"
            )
    assert seen, "cap factura de vaixell"
    _none(wrong)


# --- Medi ambient -----------------------------------------------------------------------------

WASTE = ("Plàstic", "Metall", "Vidre", "Xarxes i cordes", "Altres residus")


def _measures() -> dict[int, dict[str, object]]:
    """{activitat: {camp: valor}} de les dades pròpies."""
    found = defaultdict(dict)
    for row in CustomFieldValue.objects.select_related("field"):
        value = row.number if row.number is not None else row.text
        found[row.activity_id][row.field.name] = value
    return found


def check_cada_resultat_ambiental_quadra_amb_les_mesures(year):
    """Els residus per tipus sumen el total; les espècies i els exemplars, el recompte."""
    wrong, measures = [], _measures()
    for result in EnvironmentalResult.objects.select_related("activity__outing_type"):
        found, name = measures[result.activity_id], str(result.activity)
        grams = sum(found.get(field) or 0 for field in WASTE) * 1000
        if grams != result.waste_grams:
            wrong.append(f"{name}: {result.waste_grams} g, i per tipus {grams}")
        listed = [part.rpartition(" ") for part in found["Exemplars per espècie"].split(", ")]
        if {kind for kind, _sep, _n in listed} != set(result.species.splitlines()):
            wrong.append(f"{name}: les espècies no són les dels exemplars")
        if sum(int(number) for *_kind, number in listed) != found["Exemplars comptats"]:
            wrong.append(f"{name}: els exemplars no sumen {found['Exemplars comptats']}")
        if found["Fondària mitjana"] > found["Fondària màxima"]:
            wrong.append(f"{name}: la fondària mitjana passa de la màxima")
        if not result.activity.outing_type.is_environmental:
            wrong.append(f"{name}: no és de medi ambient")
        if _day(result.recorded_at) < result.activity.starts_on:
            wrong.append(f"{name}: resultats abans de fer-la")
    _none(wrong)


# --- Imatges ----------------------------------------------------------------------------------


def check_cada_imatge_correspon_al_que_il_lustra(year):
    """El que diu la columna «Serveix per a» (17): el lloc de la imatge és el de l'activitat, i
    l'espècie que s'hi veu és a la llista del seu cens."""
    places = {row["Lloc"] for row in demo_year.table("3.3")}
    species = {
        name for row in EnvironmentalResult.objects.all() for name in row.species.split("\n")
    }
    shown = [
        (year.get("activity", row["Codi"]), row["Imatge"])
        for row in demo_year.table("10.15")
        if not row["Retirada"]
    ]
    by_alt = {image.alt_text: name for name, image in demo_images.catalogue().items()}
    for row in ActivityPhoto.objects.select_related("photo"):
        if name := by_alt.get(row.photo.alt_text):  # les fotos pròpies del club no en tenen
            shown.append((Activity.objects.get(pk=row.activity_ref), name))
    wrong = []
    for activity, name in shown:
        serves = set(demo_images.get(name).serves)
        place = {activity.place.name if activity.place else activity.place_text}
        if serves & places - place:
            wrong.append(f"{activity}: «{name}» és de {serves & places}, i es fa a {place}")
        result = EnvironmentalResult.objects.filter(activity=activity).first()
        seen = set(result.species.split("\n")) if result else set()
        if result and serves & species - seen:
            wrong.append(f"{activity}: a «{name}» hi surt {serves & species - seen}, sense anotar")
    _none(wrong)


def check_cap_imatge_sense_text_ni_repetida(year):
    wrong = [f"{a.key}: sense text alternatiu" for a in MediaAsset.objects.filter(alt_text="")]
    wrong += [
        f"«{name}»: sense peu" for name, i in demo_images.catalogue().items() if not i.caption
    ]
    alt = {str(asset.key): asset.alt_text for asset in MediaAsset.objects.all()}
    for page in Page.objects.prefetch_related("versions"):
        if version := page.versions.order_by("number").last():
            keys = Counter(media.block_media_keys(version.blocks, public_only=True))
            wrong += [f"{page}: «{alt.get(str(k))}», {n} vegades" for k, n in keys.items() if n > 1]
    news = Counter(NewsItem.objects.exclude(image=None).values_list("image__alt_text", flat=True))
    wrong += [f"notícies: «{text}», {n} vegades" for text, n in news.items() if n > 1]
    photos = Counter((row["Codi"], row["Imatge"]) for row in demo_year.table("10.15"))
    wrong += [f"{code}: «{name}» repetida" for (code, name), n in photos.items() if n > 1]
    _none(wrong)


# --- Dates i correus --------------------------------------------------------------------------

# El que parla del futur o d'abans del club: terminis, caducitats i hores previstes.
PLANNED = {
    "accounts.Account.last_login",  # hi entren les comprovacions de pantalles, amb l'hora de debò
    "activities.Activity.registration_closes_at", "activities.Session.starts_at",
    "activities.Session.ends_at", "activities.Enrolment.payment_due_at",
    "activities.Enrolment.offer_expires_at", "core.GuestLink.expires_at",
    "accounts.AccountInvitation.expires_at", "website.ScheduledAction.run_at",
}  # fmt: skip


def check_cap_data_fora_del_periode(year):
    """Ni posterior a la càrrega ni anterior a l'inici, a cap taula. El que creen les migracions
    porta l'hora de la instal·lació, que és la de debò, i no compta."""
    applied = MigrationRecorder.Migration.objects
    first = applied.earliest("applied").applied
    last = applied.latest("applied").applied + datetime.timedelta(minutes=10)  # i el `post_migrate`
    start = timezone.make_aware(datetime.datetime.combine(demo_year.START, datetime.time.min))
    end = timezone.make_aware(
        datetime.datetime.combine(year.today + datetime.timedelta(days=1), datetime.time.min)
    )
    wrong = []
    for model in _models():
        for field in model._meta.concrete_fields:
            label = f"{model._meta.label}.{field.name}"
            if not isinstance(field, models.DateTimeField) or label in PLANNED:
                continue
            found = model._base_manager.exclude(
                **{f"{field.name}__range": (first, last)}
            ).aggregate(first=models.Min(field.name), last=models.Max(field.name))
            if found["first"] and not start <= found["first"] <= found["last"] < end:
                wrong.append(f"{label}: del {found['first']} al {found['last']}")
    _none(wrong)


def check_cap_correu_de_debo(year):
    """Tots d'example.org, tret del que hi deixa l'app quan esborra les dades d'algú."""
    wrong = set()
    for model in _models():
        for field in model._meta.concrete_fields:
            if isinstance(field, models.EmailField):
                rows = model._base_manager.exclude(**{field.name: ""}).values_list(
                    field.name, flat=True
                )
                wrong |= {
                    f"{model._meta.label}.{field.name}: {email}"
                    for email in rows
                    if email and not email.endswith(("@example.org", f"@{ANONYMOUS_EMAIL_DOMAIN}"))
                }
    _none(sorted(wrong))


def _models():
    return [
        model
        for config in apps.get_app_configs()
        if config.name.startswith("apps.")
        for model in config.get_models()
    ]
