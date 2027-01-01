"""Remeses i mandats del conjunt «any» (docs/guies/dades-demo-any.md, apartats 5 i 5.2)."""

import re
from collections import Counter

from django.utils import timezone

from apps.core import demo_year
from apps.members.models import Member
from apps.payments.models import DirectDebitItem, DirectDebitRemittance, SepaMandate


def check_les_remeses_liquidades(year):
    settled = DirectDebitRemittance.objects.filter(status=DirectDebitRemittance.Status.SETTLED)
    totals, counts, retries = Counter(), Counter(), 0
    for remittance in settled:
        month = f"{remittance.collection_date:%m/%Y}"
        for item in remittance.items.exclude(status=DirectDebitItem.Status.EXCLUDED):
            if item.attempt_number > 1:
                retries += 1
                continue  # la taula 5.2 no compta els reintents
            totals[month] += item.amount_cents
            counts[month] += 1
    rows = demo_year.table("5.2")
    assert totals == {r["Mes"]: demo_year.cents(r["Total"]) for r in rows}
    assert counts == {r["Mes"]: int(r["Rebuts"]) for r in rows}
    assert retries == sum("reintent" in r["Nota"] for r in demo_year.table("5"))


def check_els_rebuts_retornats(year):
    returned = DirectDebitItem.objects.filter(status=DirectDebitItem.Status.RETURNED)
    found = {
        (i.mandate.member.member_number, i.returned_on, i.return_reason_code) for i in returned
    }
    for row in demo_year.table("5"):
        if row["Estat"] == "Retornada":
            code = re.search(r"Codi (\w{4})", row["Nota"])[1]
            assert (int(row["Núm."]), year.day(row["Data"]), code) in found, row


def check_els_mandats(year):
    """Qui domicilia en té un d'actiu, tret de les baixes i dels que el banc bloqueja."""
    rows = [r for r in demo_year.table("5") if not r["Nota"].startswith("Anterior")]
    numbers = {int(r["Núm."]) for r in rows if r["Mètode"] == "Domiciliació"}
    for number in numbers:
        member = Member.objects.get(member_number=number)
        status = set(SepaMandate.objects.filter(member=member).values_list("status", flat=True))
        if member.status == Member.Status.LEFT:
            assert status == {"revoked"}, (number, status)
        elif number in (78, 86):  # codis AC04 i MD01
            assert status == {"blocked"}, (number, status)
        else:
            assert "active" in status, (number, status)
    for mandate in SepaMandate.objects.filter(revoked_reason="baixa", member__status="left"):
        assert timezone.localdate(mandate.revoked_at) == mandate.member.left_on, mandate.reference
