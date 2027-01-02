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


def _direct_debits():
    """Les files de la taula 5 amb domiciliació, tret de les d'abans del primer dia."""
    return [
        row
        for row in demo_year.table("5")
        if row["Mètode"] == "Domiciliació" and not row["Nota"].startswith("Anterior")
    ]


def _returns(year) -> list[tuple]:
    """(soci, dia, codi) de cada rebut retornat, amb els dels reintents."""
    found = []
    for row in _direct_debits():
        if row["Estat"] == "Retornada":
            days = [row["Data"], *re.findall(r"reintent també retornat el (\S+);", row["Nota"])]
            code = re.search(r"Codi (\w{4})", row["Nota"])[1]
            found += [(int(row["Núm."]), year.day(day), code) for day in days]
    return found


def check_els_rebuts_retornats(year):
    """Els de la taula 5 i cap més."""
    found = Counter(
        DirectDebitItem.objects.filter(status=DirectDebitItem.Status.RETURNED).values_list(
            "mandate__member__member_number", "returned_on", "return_reason_code"
        )
    )
    expected = Counter(_returns(year))
    assert found == expected, f"de més {found - expected}, falten {expected - found}"


def check_les_remeses_de_cada_estat(year):
    """Una de liquidada per cada dia de cobrament de la taula 5 i les de 5.6."""
    status = {
        "Anul·lada": "cancelled", "Enviada al banc": "sent_to_bank",
        "Avisada": "notified", "Esborrany": "draft",
    }  # fmt: skip
    days = {year.day(row["Data"]) for row in _direct_debits()}
    days |= {day for _number, day, _code in _returns(year)}
    settled = DirectDebitRemittance.objects.filter(status="settled")
    assert sorted(settled.values_list("collection_date", flat=True)) == sorted(days)
    others = DirectDebitRemittance.objects.exclude(status="settled")
    found = Counter(others.values_list("status", flat=True))
    assert found == Counter(status[row["Queda"]] for row in demo_year.table("5.6")), found


def check_els_mandats(year):
    """Qui domicilia en té un d'actiu, tret de les baixes i dels que el banc bloqueja; a més, els
    de 5.5 i el revocat anterior del 134. I ningú més."""
    signers = {int(row["Núm."]) for row in _direct_debits()}
    left = set(Member.objects.filter(status="left").values_list("member_number", flat=True))
    blocked = {number for number, _day, code in _returns(year) if code in ("AC04", "MD01")}
    expected = Counter(
        (number, "revoked" if number in left else "blocked" if number in blocked else "active")
        for number in signers
    )
    cases = {"Mandat caducat": "expired", "Mandat signat": "active"}
    for row in demo_year.table("5.5"):
        number = int((row["Soci"] or "0").split()[0])
        if status := cases.get(row["Cas"]):
            expected[number, status] += 1
        elif row["Cas"] == "Mandat revocat pel tresorer":
            expected[number, "active"] -= 1
            expected[number, "revoked"] += 1
    for number in re.findall(r"El (\d+) té, a més, un mandat revocat", demo_year.text("5")):
        expected[int(number), "revoked"] += 1
    found = Counter(SepaMandate.objects.values_list("member__member_number", "status"))
    assert found == +expected, f"de més {found - expected}, falten {expected - found}"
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
