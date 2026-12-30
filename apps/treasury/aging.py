"""Pendents per antiguitat (ENC-166 b; decisió 134): els càrrecs pendents i retornats, repartits en
trams pels dies que fa que s'havien de pagar. Només lectura.

Des de quin dia es compta (P-1382, opció per defecte): el venciment d'una quota o d'un termini; el
termini de pagament d'una inscripció, i, d'un càrrec que no en té cap (una llicència, un carnet, el
material), el dia que es va crear. El que encara no ha vençut és en un tram a part: així la suma
dels trams és sempre el total pendent."""

import datetime
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db.models import Case, Count, IntegerField, OuterRef, Subquery, Sum, Value, When
from django.db.models.functions import Coalesce, TruncDate
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.activities.models import Enrolment
from apps.core import business_settings
from apps.core.models import Charge

BUCKETS = "treasury.aging_buckets"  # VC-94
OPEN = (Charge.Status.PENDING, Charge.Status.RETURNED)


def check_buckets(value) -> None:
    if value != sorted(value):
        raise ValidationError(_("Escriu els dies de menys a més."))


@dataclass(frozen=True)
class Bucket:
    number: int  # 0, el que encara no ha vençut
    label: str
    count: int
    cents: int


def open_charges():
    """Els càrrecs per cobrar, amb `counts_from` (el dia des del qual es compta)."""
    enrolment = Enrolment.objects.filter(charge=OuterRef("pk"), payment_due_at__isnull=False)
    return Charge.objects.filter(status__in=OPEN).annotate(
        counts_from=Coalesce(
            "annual_fee__due_on",
            Subquery(enrolment.values(day=TruncDate("payment_due_at"))[:1]),
            TruncDate("created_at"),
        )
    )


def _in_buckets(charges, today, limits):
    """Cada càrrec, al primer tram que el conté: mai a dos."""
    ends = [When(counts_from__gt=today, then=Value(0))]
    for number, days in enumerate(limits, start=1):
        ends.append(When(counts_from__gte=today - datetime.timedelta(days), then=Value(number)))
    last = Value(len(limits) + 1)
    return charges.annotate(bucket=Case(*ends, default=last, output_field=IntegerField()))


def _labels(limits) -> list[str]:
    labels, start = [_("Encara no ha vençut")], 0
    for days in limits:
        labels.append(_("De %(start)s a %(end)s dies") % {"start": start, "end": days})
        start = days + 1
    more = ngettext("Més d'%(n)s dia", "Més de %(n)s dies", limits[-1]) % {"n": limits[-1]}
    return [*labels, more]


def aging(today) -> tuple:
    """(Els càrrecs amb `counts_from` i `bucket`, els trams amb el recompte i l'import)."""
    limits = business_settings.get(BUCKETS, today)
    charges = _in_buckets(open_charges(), today, limits)
    sums = charges.order_by().values("bucket").annotate(n=Count("pk"), cents=Sum("amount_cents"))
    found = {row["bucket"]: row for row in sums}
    empty = {"n": 0, "cents": 0}
    return charges, [
        Bucket(number, label, found.get(number, empty)["n"], found.get(number, empty)["cents"])
        for number, label in enumerate(_labels(limits))
    ]
