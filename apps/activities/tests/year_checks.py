"""Catàlegs, cursos i activitats del conjunt «any» (docs/guies/dades-demo-any-activitats.md i
16 de la guia). Les executa `apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a
totes les apps. Els valors es llegeixen de les taules."""

import datetime
import re
from collections import Counter

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.activities import demo_year as activities_year
from apps.activities import environment
from apps.activities.models import (
    Activity,
    Attendance,
    CertificationFiling,
    CourseOutcome,
    CustomField,
    DiverCertification,
    Enrolment,
    EnvironmentalPhoto,
    EnvironmentalProject,
    EnvironmentalResult,
    Incident,
    InstructorAvailability,
    LeaveRequest,
    PracticeAssessment,
    RefundProposal,
    ReinforcementRequest,
    TrainingCatalogueEntry,
)
from apps.core import demo_year
from apps.core.models import AuditEntry, Charge, Payment
from apps.licences.models import Licence

S = Enrolment.Status
STATES = {
    "Tancada": "closed", "Feta": "done", "Cancel·lada": "cancelled", "Esborrany": "draft",
    "Inscripcions tancades": "registration_closed", "En curs": "in_progress",
}  # fmt: skip


def _written():
    return {row["Què"]: row["Valor"] for row in demo_year.table("16.1")}


def _codes(section):
    return [row["Codi"] for row in demo_year.table(section)]


def _enrolments(codes, year):
    return Enrolment.objects.filter(activity__in=[year.get("activity", code) for code in codes])


def _number(row) -> str:
    return row["Alumne"].split()[0]


def _by_month(charges) -> dict:
    months = (
        Payment.objects.filter(charge__in=list(charges))
        .annotate(month=TruncMonth("paid_at"))
        .values_list("month")
        .annotate(total=Sum("amount_cents"))
    )
    return {month.strftime("%m/%Y"): total for month, total in months}


def _expected(column) -> tuple[dict, int]:
    cents = {row["Mes"]: demo_year.cents(row[column]) for row in demo_year.table("16.2")}
    total = cents.pop("**Total**")
    return {month: value for month, value in cents.items() if value}, total


def check_els_catalegs_del_document(year):
    entries = TrainingCatalogueEntry.objects.all()
    assert entries.count() == len(demo_year.table("3.6"))
    assert entries.get(active=False).name == "Instructor 1 estrella"
    first_star = year.get("entry", "B1E")
    assert first_star.official_level.name == "B1E"
    for row in demo_year.table("3.6"):
        entry = year.get("entry", row["Codi d'aquest document"])
        latest = entry.prices.order_by("valid_from", "pk").last()
        assert latest.price_member_cents == demo_year.cents(row["Preu"]), row
    for row in demo_year.tables("3.6")[1]:
        first = year.get("entry", row["Codi"]).prices.order_by("valid_from", "pk").first()
        assert first.price_member_cents == demo_year.cents(row["Preu"]), row
    for row in demo_year.tables("3.2")[2]:
        project = EnvironmentalProject.objects.get(name=row["Projecte"])
        assert (project.status == "finished") == bool(row["Acabat"]), row
    fields = CustomField.objects.filter(name__in=[r["Camp"] for r in demo_year.table("10.8")])
    assert fields.count() == len(demo_year.table("10.8"))


def check_els_cursos_i_els_alumnes(year):
    courses = demo_year.table("9")
    assert str(len(courses)) == _written()["Cursos i especialitats de l'apartat 9"]
    for row in courses:
        activity = year.get("activity", row["Codi"])
        assert activity.status == STATES[row["Estat a D"]], (row["Codi"], activity.status)
        enrolled = Enrolment.objects.filter(activity=activity, status=S.CONFIRMED)
        assert enrolled.count() == int(row["Alumnes"]), (row["Codi"], enrolled.count())
    students = _enrolments(_codes("9"), year).filter(status=S.CONFIRMED).count()
    assert str(students) == _written()["Alumnes d'aquests cursos"], students


def check_els_cobraments_dels_cursos_mes_a_mes(year):
    found = _by_month(_enrolments(_codes("9"), year).values_list("charge", flat=True))
    expected, total = _expected("Cursos")
    assert found == expected, {k: (found.get(k), expected.get(k)) for k in found | expected
                               if found.get(k) != expected.get(k)}  # fmt: skip
    assert sum(found.values()) == total


def check_els_cobraments_de_les_activitats_mes_a_mes(year):
    rows = _enrolments(_codes("10.1"), year).filter(charge__status=Charge.Status.PAID)
    found = _by_month(rows.values_list("charge", flat=True))
    expected, total = _expected("Sortides i trobades")
    assert found == expected, {k: (found.get(k), expected.get(k)) for k in found | expected
                               if found.get(k) != expected.get(k)}  # fmt: skip
    assert sum(found.values()) == total


def check_l_assistencia_i_les_avaluacions(year):
    """Falta qui diu la taula, el dia que diu, i ningú més."""
    attendance, assessments = set(), Counter()
    for row in demo_year.table("9.1"):
        for day in row["Dies"].split(", "):
            if row["Què passa"] == activities_year.ABSENT:
                attendance.add((row["Curs"], row["Alumne"], year.day(day)))
            else:
                assessments[activities_year.ASSESSED[row["Què passa"]]] += 1
    found = Attendance.objects.filter(
        present=False, enrolment__activity__in=[year.get("activity", c) for c in _codes("9")]
    )
    assert found.count() == len(attendance)
    for code, number, day in attendance:
        assert found.filter(
            enrolment=year.get("enrolment", f"{code}/{number}"), session__starts_at__date=day
        ).exists(), (code, number, day)
    results = Counter(PracticeAssessment.objects.values_list("result", flat=True))
    del results["achieved"]
    assert set(results) == set(assessments), results


def check_els_resultats_dels_cursos(year):
    for row in demo_year.tables("9.1")[1]:
        outcome = CourseOutcome.objects.get(
            enrolment=year.get("enrolment", f"{row['Curs']}/{row['Alumne']}")
        )
        assert outcome.result == "fail", row
    assert CourseOutcome.objects.filter(result="fail").count() == len(demo_year.tables("9.1")[1])
    assert not CourseOutcome.objects.filter(result="pass", certificate_number="").exists()
    of_c09 = CertificationFiling.objects.filter(
        course_outcome__enrolment__activity=year.get("activity", "C09")
    )
    assert set(of_c09.values_list("status", flat=True)) == {"filed", "requested"}  # 10.7
    roger = DiverCertification.objects.get(
        person=year.get("person", "141"), level__name="B1E", source="club_course"
    )
    assert roger.issued_on == datetime.date(2025, 11, 30)


def check_la_primera_llicencia_nomes_als_aptes_dels_b1e(year):
    expected = {
        year.get("person", _number(student)).pk
        for course in demo_year.table("9")
        if course["Catàleg"] == "B1E" and course["Estat a D"] == "Tancada"
        for student in demo_year.table(course["Codi"])
        if student["Resultat"] == "Apte"
    }
    included = Licence.objects.filter(price_kind="included")
    assert set(included.values_list("person", flat=True)) == expected


def check_les_activitats_fetes_en_l_estat_que_toca(year):
    rows, written = demo_year.table("10.1"), _written()
    done = [row for row in rows if row["Estat"] != "Cancel·lada"]
    assert str(len(done)) == written["Activitats fetes de l'apartat 10"]
    assert str(len(rows) - len(done)) == written["Activitats cancel·lades"]
    environmental = 0
    for row in rows:
        activity = year.get("activity", row["Codi"])
        assert activity.status == STATES[row["Estat"]], (row["Codi"], activity.status)
        if row in done:
            environmental += activity.outing_type.is_environmental
    assert str(environmental) == written["De les fetes, de medi ambient"], environmental


def check_les_participacions(year):
    cancelled = {r["Codi"] for r in demo_year.table("10.1") if r["Estat"] == "Cancel·lada"}
    total = 0
    for row in demo_year.table("10.2"):
        rows = _enrolments([row["Codi"]], year)
        found = rows.filter(status=S.CONFIRMED).count()
        expected = 0 if row["Codi"] in cancelled else int(row["Total"])
        assert found == expected, (row["Codi"], found, expected)
        total += found
    assert str(total) == _written()["Participacions a l'apartat 10, sense les cancel·lades"], total
    absent = sum(
        len(re.findall(r"\d+", found))
        for row in demo_year.table("10.2")
        for found in re.findall(r"No es presenta ([^.;]+)", row["Nota"])
    )
    found = Attendance.objects.filter(
        enrolment__in=_enrolments(_codes("10.1"), year), present=False
    ).count()
    assert found == absent, (found, absent)


def check_els_resultats_ambientals(year):
    results = EnvironmentalResult.objects.filter(
        activity__in=[year.get("activity", code) for code in _codes("10.3")]
    )
    written = _written()
    grams = sum(result.waste_grams for result in results)
    assert f"{grams / 1000:.2f} kg".replace(".", ",") == written["Residus recollits"], grams
    species = {name for result in results for name in result.species.splitlines()}
    assert str(len(species)) == written["Espècies diferents"], len(species)
    assert not results.filter(activity=year.get("activity", "S29")).exists()
    assert set(Incident.objects.values_list("kind", flat=True)) >= {
        "weather", "boat", "equipment", "delay",
    }  # fmt: skip


def check_les_activitats_futures(year):
    rows = demo_year.table("11")
    assert str(len(rows)) == _written()["Activitats futures"]
    for row in rows:
        activity = year.get("activity", row["Codi"])
        state = next((s for name, s in STATES.items() if row["Estat"].startswith(name)), "open")
        assert activity.status == state, (row["Codi"], activity.status)
        assert activity.starts_on > year.today, row["Codi"]
        # «espera: 124, 135» i «116 pendent de pagar» no són inscripcions confirmades.
        enrolled = (row["Inscrits"] or "").split("; espera: ")
        counts = Counter(_enrolments([row["Codi"]], year).values_list("status", flat=True))
        waiting = len(enrolled[1].split(", ")) if len(enrolled) > 1 else 0
        assert counts[S.WAITLISTED] + counts[S.OFFERED] >= waiting, (row["Codi"], counts)
    refunds = RefundProposal.objects.filter(enrolment__activity=year.get("activity", "F08"))
    assert {r.status for r in refunds} == {"proposed"} and refunds.count() == 3


def check_el_registre_porta_la_data_dels_fets(year):
    def steps(code):
        entries = AuditEntry.objects.filter(
            target_type="activities.activity", target_id=str(year.get("activity", code).pk),
            field="status",
        ).order_by("pk")  # fmt: skip
        return [(f"{timezone.localtime(e.created_at):%d/%m/%Y}", e.new_value) for e in entries]

    assert steps("C03") == [
        ("14/12/2025", "open"), ("11/01/2026", "registration_closed"),
        ("13/01/2026", "in_progress"), ("01/03/2026", "done"), ("11/03/2026", "closed"),
    ], steps("C03")  # fmt: skip
    assert steps("S06") == [("04/03/2026", "open"), ("27/03/2026", "cancelled")], steps("S06")


def check_cap_activitat_sense_cas(year):
    """Tots els estats de cada cosa hi surten, i tots els tipus de dada pròpia."""
    for model, field in (
        (Activity, "status"), (Enrolment, "status"), (Activity, "requirements_mode"),
        (EnvironmentalPhoto, "publishable"),
        (LeaveRequest, "status"), (RefundProposal, "status"), (ReinforcementRequest, "status"),
        (CertificationFiling, "kind"), (EnvironmentalPhoto, "status"), (CustomField, "kind"),
        (InstructorAvailability, "can"), (PracticeAssessment, "result"),
    ):  # fmt: skip
        choices = {value for value, _name in model._meta.get_field(field).choices or ()}
        found = set(model.objects.values_list(field, flat=True))
        assert found == (choices or {True, False}), (model.__name__, field, choices - found)


def check_una_homologacio_en_cada_pas(year):
    filings = CertificationFiling.objects.filter(kind="homologation")
    assert set(filings.values_list("status", flat=True)) == set(CertificationFiling.Status.values)


def check_impacte_ambiental_suma_el_mateix(year):
    """Els totals de «Medi ambient» són la suma dels resultats, i cada repartiment hi quadra."""
    rows = environment.overview_rows()
    total = environment.totals(rows)
    grams = EnvironmentalResult.objects.aggregate(total=Sum("waste_grams"))["total"]
    assert total["grams"] == grams
    for field in ("project", "subtype"):
        assert sum(g["grams"] or 0 for g in environment.totals_by(rows, field)) == grams, field
