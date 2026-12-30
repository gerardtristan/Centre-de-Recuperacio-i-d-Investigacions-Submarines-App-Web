"""Quant triga una alta de soci (ENC-173): sol·licitud, aprovació i quota pagada. Només lectura i
només moments, cap dada de cap persona."""

import datetime
from collections import defaultdict
from itertools import pairwise

from django.utils import timezone

from apps.core.durations import Cases
from apps.core.models import Charge

from .journey import payment
from .models import AnnualFee, Member, MemberRequest, MemberStatusChange

day = timezone.localdate


def _by_member(rows) -> dict:
    found = defaultdict(list)
    for row in rows:
        found[row.member_id].append(row)
    return found


def _end(join, until, fees, activations) -> tuple[bool, datetime.datetime | None]:
    """(Si l'alta s'ha acabat, quan es va pagar la quota). `until`: l'alta següent del mateix soci,
    si en té una (una readmissió); el que ve després ja és d'aquella."""
    since = join.effective_on or day(join.created_at)  # com a «Com va» (`journey`)
    for fee in fees:
        if since <= fee.due_on < until:
            paid, moment = payment(fee.charge)
            if paid:
                return True, moment
    approved_on = day(join.resolved_at)
    return any(approved_on <= day(row.created_at) < until for row in activations), None


def join_cases(starts_on, ends_on) -> Cases:
    """Una alta s'acaba amb la quota pagada; la d'un exempt, que no paga, amb l'aprovació, que ja el
    fa actiu. Una de rebutjada no compta."""
    S = MemberRequest.Status
    joins = MemberRequest.objects.filter(kind=MemberRequest.Kind.JOIN)
    approved = joins.filter(status=S.APPROVED).select_related("member").order_by("created_at", "pk")
    by_member = _by_member(approved)
    fees = _by_member(
        AnnualFee.objects.filter(
            member__in=by_member, kind__in=(AnnualFee.Kind.ANNUAL, AnnualFee.Kind.INSTALMENT)
        )
        .exclude(charge__status=Charge.Status.CANCELLED)
        .select_related("charge")
        .prefetch_related("charge__payments__cancellation")
        .order_by("due_on", "instalment", "pk")
    )
    activations = _by_member(
        MemberStatusChange.objects.filter(member__in=by_member, to_status=Member.Status.ACTIVE)
    )
    finished, waiting = [], joins.filter(status=S.PENDING).count()
    for member_id, own in by_member.items():
        for join, following in pairwise([*own, None]):
            until = day(following.created_at) if following else datetime.date.max
            done, paid_at = _end(join, until, fees[member_id], activations[member_id])
            if done and starts_on <= day(paid_at or join.resolved_at) <= ends_on:
                finished.append((join.created_at, join.resolved_at, paid_at))
            elif not done and not following and join.member.status == Member.Status.PENDING:
                waiting += 1
    return Cases(finished, waiting)
