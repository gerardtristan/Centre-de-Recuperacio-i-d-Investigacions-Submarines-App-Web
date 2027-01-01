"""Ajuts del conjunt «any» (docs/guies/dades-demo-any-diners.md, 13.4). Les executa
`apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a totes les apps."""

from django.db.models import Sum

from apps.core import demo_year
from apps.core.models import AuditEntry, Notice
from apps.grants.models import (
    ApplicationTransition,
    GrantApplication,
    GrantCall,
    GrantReminder,
    GrantRequirement,
    JustificationPackage,
)


def _all(year) -> dict[str, GrantApplication]:
    return {row["Codi"]: year.get("grant", row["Codi"]) for row in demo_year.tables("13.4")[1]}


def check_hi_ha_una_sollicitud_a_cada_estat(year):
    found = _all(year)
    assert {code: row.status for code, row in found.items()} == {
        "J1": "granted", "J2": "preparing", "J3": "denied", "J4": "detected", "J5": "justified",
        "J6": "submitted", "J7": "closed", "J8": "closed", "J9": "closed",
    }  # fmt: skip
    assert {row.status for row in found.values()} == set(GrantApplication.Status.values)
    assert GrantApplication.objects.count() == len(found)
    assert found["J6"].copied_from == found["J3"]
    assert found["J6"].call.previous_edition == found["J3"].call
    assert set(GrantCall.objects.values_list("eligibility_status", flat=True)) == set(
        GrantCall.Eligibility.values
    )


def check_les_despeses_imputades(year):
    found = _all(year)
    linked = {
        code: row.expense_links.filter(removed_at=None).aggregate(t=Sum("amount_cents"))["t"]
        for code, row in found.items()
    }
    assert linked["J1"] == 118_200
    assert found["J1"].amount_granted_cents - linked["J1"] == 131_800
    assert (linked["J5"], linked["J7"]) == (51_600, 9_000)
    assert found["J5"].expense_links.filter(removed_at__isnull=False).count() == 1


def check_els_paquets_i_els_requeriments(year):
    found = _all(year)
    sent = {code: row.submissions.count() for code, row in found.items() if row.submissions.count()}
    assert sent == {"J5": 2, "J7": 1}
    first, second = found["J5"].submissions.order_by("version")
    assert (first.package.totals["included"], second.package.totals["included"]) == (2, 3)
    assert not first.package.excluded and not second.package.excluded
    draft = JustificationPackage.objects.get(application=found["J1"])
    assert [row["expense"] for row in draft.excluded] == [year.get("expense", "042").pk]
    assert set(GrantRequirement.objects.values_list("origin", flat=True)) == {"body", "club"}
    assert GrantRequirement.objects.get(answered_on__isnull=True).application == found["J1"]
    assert found["J5"].justification_extended_to == year.day("28/02/2026")


def check_els_canvis_i_els_avisos(year):
    found = _all(year)
    assert found["J2"].responsible == year.get("admin", "junta-demo").person
    assert AuditEntry.objects.filter(action="grants.responsible_changed").count() == 1
    undone = ApplicationTransition.objects.filter(application=found["J8"], from_status="closed")
    assert undone.count() == 1
    assert GrantReminder.objects.exists()
    titles = set(Notice.objects.values_list("title", flat=True))
    assert "Un document d'un paquet enviat és il·legible" in titles
    assert "Hi ha despeses fora d'un paquet de justificació" in titles
