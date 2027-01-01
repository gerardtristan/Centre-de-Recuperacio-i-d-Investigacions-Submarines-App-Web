"""Remeses i mandats del conjunt «any» (docs/guies/dades-demo-any.md, apartats 5 i 5.2)."""

import datetime
import re
from collections import Counter

from django.utils import timezone

from apps.core import demo_year
from apps.core.models import GuestLink
from apps.members.models import Member
from apps.payments.models import (
    CardSetup,
    DirectDebitItem,
    DirectDebitRemittance,
    MandateCampaign,
    PaymentAttempt,
    ProviderEvent,
    ProviderEventDecision,
    RefundRequest,
    ReviewClosure,
    SavedCard,
    SepaMandate,
)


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


def _all(rows, field="status"):
    return set(rows.values_list(field, flat=True))


def check_hi_ha_un_cas_de_cada_estat(year):
    """Perquè cada llistat i cada filtre dels cobraments tinguin alguna fila (5.5 i 5.6)."""
    assert _all(DirectDebitRemittance.objects) == set(DirectDebitRemittance.Status.values)
    assert _all(DirectDebitItem.objects) == set(DirectDebitItem.Status.values)
    assert _all(SepaMandate.objects) == set(SepaMandate.Status.values)
    assert _all(RefundRequest.objects) == set(RefundRequest.Status.values)
    assert _all(SavedCard.objects) >= {"active"}
    assert _all(CardSetup.objects) >= {"saved", "failed"}
    # «Creat» i «enviat al banc» són estats de pas; «caducat», el de la transferència i el Bizum.
    assert _all(PaymentAttempt.objects) >= {"paid", "failed", "expired", "in_progress", "to_review"}
    assert _all(ReviewClosure.objects, "outcome") >= {"paid", "failed"}
    assert _all(ProviderEventDecision.objects, "outcome") == {"linked", "discarded"}
    assert _all(ProviderEvent.objects, "result") >= {
        "processed", "ignored_duplicate", "rejected_signature", "to_review",
    }  # fmt: skip


def check_les_campanyes_de_mandats(year):
    first, second = MandateCampaign.objects.order_by("opened_at")
    assert first.closed_at and not second.closed_at
    for campaign in (first, second):
        recipients = campaign.recipients
        assert recipients.filter(reminders_sent__gt=0).exists(), campaign
        assert recipients.filter(answered_at__isnull=False).exists(), campaign
        assert recipients.filter(answered_at=None).exists(), campaign


def check_els_enllacos_de_convidat(year):
    links = GuestLink.objects.filter(replaced_by=None, revoked_at=None)
    now = timezone.make_aware(datetime.datetime.combine(year.today, datetime.time(23)))
    member = year.get("person", "174")
    assert links.filter(person=member, expires_at__gt=now).count() == 1
    assert links.filter(expires_at__lt=now, charge__status="pending").exists()
    assert GuestLink.objects.filter(person=member, replaced_by__isnull=False).count() == 1
