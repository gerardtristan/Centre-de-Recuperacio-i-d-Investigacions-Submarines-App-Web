"""Sortides fetes i activitats futures del conjunt «any» (docs/guies/dades-demo-any.md, 10, 11 i
16), amb una sola càrrega per a tot el fitxer."""

import datetime
import re
from collections import Counter

import pytest
from django.db import transaction
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.accounts import demo_year as accounts_year
from apps.activities import demo_year as activities_year
from apps.activities import demo_year_outings as outings_year
from apps.activities.models import (
    Activity,
    Attendance,
    Enrolment,
    EnvironmentalResult,
    Incident,
    RefundProposal,
)
from apps.core import demo_year
from apps.core.models import AuditEntry, Charge, Payment
from apps.licences import demo_year as licences_year
from apps.members import demo_year as members_year
from apps.treasury import demo_year as treasury_year

from .test_demo_year import PASSWORD, SECRET, TODAY, join

pytestmark = pytest.mark.django_db
S = Enrolment.Status
DONE = [row["Codi"] for row in demo_year.table("10.1")]
FUTURE = [row["Codi"] for row in demo_year.table("11")]
STATES = {
    "Tancada": "closed", "Feta": "done", "Cancel·lada": "cancelled", "Esborrany": "draft",
    "Inscripcions tancades": "registration_closed",
}  # fmt: skip


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for app in (accounts_year, treasury_year, licences_year, members_year):
            app.plan(year)
        year.at(demo_year.START, "09:05", activities_year.create_catalogue, year)
        for row in demo_year.table("4"):
            if int(row["Núm."]) > members_year.LAST_IMPORTED:
                year.at(year.day(row["Alta"]), "12:00", join, year, row)
        # El soci pendent 157 també arriba amb les quotes: aquí, la persona i prou.
        name = {"first_name": "Òscar", "last_name": "Vilanova Reñé"}
        year.at("D−6", "12:00", members_year.create_person, year, "305", "web", **name)
        outings_year.plan(year)
        year.run()
        yield year
        transaction.set_rollback(True)


def enrolments(codes, year):
    return Enrolment.objects.filter(activity__in=[year.get("activity", code) for code in codes])


def test_les_activitats_fetes_en_l_estat_que_toca(year):
    assert len(DONE) == 38
    activities = {code: year.get("activity", code) for code in DONE}
    for row in demo_year.table("10.1"):
        assert activities[row["Codi"]].status == STATES[row["Estat"]], row["Codi"]
    environmental = [a for a in activities.values() if a.outing_type.is_environmental]
    assert len(environmental) == 22
    reef = activities["S05"]
    assert reef.description == (
        "Llosa de Palamós: escull amb molta vida, ideal per a fotografia. Projecte MINKA: censar "
        "la biodiversitat marina amb fotografies que es pugen al portal de ciència ciutadana "
        "MINKA. Cal portar càmera; si no en tens, te la deixem."
    )
    assert reef.cost_centre.full_name == "Biologia i Medi Ambient / Censos de biodiversitat"
    fair = activities["J01"]
    assert (fair.ends_on.day, fair.cost_centre.name) == (15, "Fires")


def test_320_participacions_amb_les_absencies_i_la_llista_d_espera(year):
    rows = enrolments(DONE, year)
    total = 0
    for row in demo_year.table("10.2"):
        found = rows.filter(activity=year.get("activity", row["Codi"]))
        expected = 0 if row["Codi"] == "S06" else int(row["Total"])
        assert found.filter(status=S.CONFIRMED).count() == expected, row["Codi"]
        total += expected
    assert total == 320
    assert Attendance.objects.filter(enrolment__in=rows).count() == 320
    absent = len(re.findall(r"No es presenta el \d+", demo_year.text("10.2")))
    assert Attendance.objects.filter(enrolment__in=rows, present=False).count() == absent == 12
    waiting = rows.filter(status=S.WAITLISTED).order_by("waitlist_position")
    assert [row.person_id for row in waiting] == [
        year.get("person", "119").pk, year.get("person", "117").pk,
    ]  # fmt: skip


def test_els_cobraments_mes_a_mes_i_les_devolucions(year):
    charges = enrolments(DONE, year).filter(charge__status=Charge.Status.PAID).values("charge")
    months = (
        Payment.objects.filter(charge__in=charges)
        .annotate(month=TruncMonth("paid_at"))
        .values_list("month")
        .annotate(total=Sum("amount_cents"))
    )
    found = {month.strftime("%m/%Y"): total for month, total in months}
    expected = {
        row["Mes"]: demo_year.cents(row["Sortides i trobades"]) for row in demo_year.table("16.2")
    }
    total = expected.pop("**Total**")
    assert found == {month: cents for month, cents in expected.items() if cents}
    assert sum(found.values()) == total == 673400
    refunds = RefundProposal.objects.filter(enrolment__in=enrolments(DONE, year))
    assert {r.status for r in refunds} == {"done"}
    assert sum(r.amount_cents for r in refunds) == 30400


def test_els_resultats_ambientals_i_les_incidencies(year):
    results = EnvironmentalResult.objects.all()
    assert sum(r.waste_grams for r in results) == 136650
    assert len({species for r in results for species in r.species.splitlines()}) == 30
    pending = year.get("activity", "S29")
    assert not results.filter(activity=pending).exists()
    assert Counter(Incident.objects.values_list("kind", flat=True)) == {
        "weather": 1, "boat": 1, "equipment": 1, "delay": 1,
    }  # fmt: skip


def test_les_dotze_futures(year):
    assert len(FUTURE) == 12
    found = {code: year.get("activity", code) for code in FUTURE}
    for row in demo_year.table("11"):
        state = STATES.get(row["Estat"].split(" a D")[0], "open")
        assert found[row["Codi"]].status == state, row["Codi"]
        assert found[row["Codi"]].starts_on > TODAY
    counts = Counter(
        (row.activity_id, row.status) for row in enrolments(FUTURE, year).only("activity", "status")
    )
    assert counts[found["F02"].pk, S.CONFIRMED] == found["F02"].max_places == 6
    assert counts[found["F02"].pk, S.WAITLISTED] == 3
    for code in ("F01", "F06", "F09"):
        assert counts[found[code].pk, S.PENDING_PAYMENT] == 1, code
    assert counts[found["F12"].pk, S.CONFIRMED] == 7
    course = found["F09"]
    assert (course.kind, course.sessions.count()) == (Activity.Kind.COURSE, 10 + 5 + 4)
    waiting = RefundProposal.objects.filter(enrolment__activity=found["F08"])
    assert [(r.status, r.amount_cents) for r in waiting] == [("proposed", 3800)] * 3


def test_el_registre_porta_la_data_dels_fets(year):
    cancelled = year.get("activity", "S06")
    entries = AuditEntry.objects.filter(
        target_type="activities.activity", target_id=str(cancelled.pk), field="status"
    ).order_by("pk")
    steps = [(timezone.localtime(e.created_at).date(), e.new_value) for e in entries]
    assert steps == [
        (datetime.date(2026, 3, 4), "open"), (datetime.date(2026, 3, 27), "cancelled"),
    ]  # fmt: skip
