"""Catàlegs, cursos i activitats del conjunt «any» (docs/guies/dades-demo-any-activitats.md i
16 de la guia). Les executa `apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a
totes les apps. Els valors es llegeixen de les taules."""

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
    Session,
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


def _differ(found: Counter, expected: Counter) -> str:
    return f"de més {found - expected}, falten {expected - found}"


def _students(year) -> dict[int, tuple[str, str]]:
    """{inscripció: (curs, alumne)} dels alumnes de l'apartat 9."""
    return {
        year.get("enrolment", f"{code}/{_number(student)}").pk: (code, _number(student))
        for code in _codes("9")
        for student in demo_year.table(code)
    }


# Com queda la inscripció de qui surt a «Què passa» de 10.10.
ENDS = {
    "S'esborra": S.CANCELLED, "Se li accepta la baixa": S.CANCELLED,
    "El club l'esborra": S.CANCELLED, "No vol la plaça": S.EXPIRED, "Accepta la plaça": S.CONFIRMED,
}  # fmt: skip


def _ends(row, people: str, waiting=()) -> tuple[dict, list]:
    """({qui: estat}, llista d'espera) d'una activitat de 10.1 o de l'11, amb el que hi passa
    després (10.10) i qui s'hi apunta al taulell (10.11)."""
    code, free, waiting = row["Codi"], row["Preu"] == "Gratuïta", list(waiting)
    status = {
        number: S.PENDING_PAYMENT if "pendent de pagar" in tail else S.CONFIRMED
        for number, tail in re.findall(r"\b(G\d\d|\d{2,3})\b([^,;]*)", people)
    }
    for case in demo_year.table("10.10"):
        who, what = case["Qui"], case["Què passa"]
        if case["Codi"] != code:
            continue
        if what.startswith("S'inscriu") and who not in waiting:
            status[who] = S.CONFIRMED if case["Detall"] or free else S.PENDING_PAYMENT
        elif what == "Passen els terminis":
            status[re.search(r"\d+", case["Detall"])[0]] = S.EXPIRED
        elif what == "Puja a la llista":
            waiting.remove(who)
            waiting.insert(int(case["Detall"].split(":")[0]) - 1, who)
        elif what in ENDS:
            status[who] = ENDS[what]
    for new in demo_year.table("10.11"):
        if new["Codi"] == code:
            paid = new["Paga"] or free
            status[new["Nom i cognoms"]] = S.CONFIRMED if paid else S.PENDING_PAYMENT
    taken = sum(one in (S.CONFIRMED, S.PENDING_PAYMENT) for one in status.values())
    # Amb les inscripcions tancades, la plaça que queda lliure no s'ofereix sola.
    shut = row["Estat"] in ("Tancada", "Feta", "Inscripcions tancades")
    if waiting and taken < int(row["Places"]) and not shut:
        status[waiting.pop(0)] = S.OFFERED  # la plaça que ha quedat lliure
    if row["Estat"].startswith("Cancel·lada"):
        status = dict.fromkeys(status, S.CANCELLED)
    return status, waiting


def _check_enrolments(year, code, status, waiting):
    """Tothom qui toca, en l'estat que toca i amb la llista d'espera en ordre, i ningú més."""
    people = {who: year.get("enrolment", f"{code}/{who}").person_id for who in [*status, *waiting]}
    expected = Counter((people[who], value, None) for who, value in status.items())
    expected.update((people[who], S.WAITLISTED, n) for n, who in enumerate(waiting, start=1))
    found = Counter(_enrolments([code], year).values_list("person", "status", "waitlist_position"))
    assert found == expected, (code, _differ(found, expected))


def _done_rows():
    more = {row["Codi"]: row for row in demo_year.table("10.2")}
    return [more[row["Codi"]] | row for row in demo_year.table("10.1")]


def _waiting(written: str) -> list[str]:
    found = re.search(r"espera[^:]*: ([\d, ]+)", written)
    return re.findall(r"\d+", found[1]) if found else []


def _leaver(row):
    """(qui, dia que s'esborra) de «S'havia inscrit el 120 (T): «…; anul·lat 9 dies abans…»»."""
    return re.search(r"inscrit el (\d{2,3}) \(\w\): «.+?; anul·lat (\d+) dies abans", row["Nota"])


def _ends_done(row) -> tuple[dict, list]:
    status, waiting = _ends(row, row["Inscrits"], _waiting(row["Nota"]))
    if leaver := _leaver(row):
        status[leaver[1]] = S.CANCELLED
    return status, waiting


def _ends_future(row) -> tuple[dict, list]:
    people, _, waiting = row["Inscrits"].partition("; espera: ")
    people = people.partition("; devolució")[0]
    return _ends(row, people.replace("Òscar Vilanova (174)", "305"), re.findall(r"\d+", waiting))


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
    rows = demo_year.table("3.6")
    assert entries.count() == len(rows)
    retired = {row["Nom"] for row in rows if "fitxa inactiva" in row["Altres preus"]}
    assert {entry.name for entry in entries.filter(active=False)} == retired
    assert year.get("entry", "B1E").official_level.name == "B1E"
    for row in rows:
        entry = year.get("entry", row["Codi d'aquest document"])
        latest = entry.prices.order_by("valid_from", "pk").last()
        outside = re.search(r"(\d+ €) no soci", row["Altres preus"])
        assert (
            latest.price_member_cents, latest.price_non_member_cents,
            latest.includes_first_licence, entry.min_age, entry.active,
        ) == (
            demo_year.cents(row["Preu"]), demo_year.cents(outside[1] if outside else row["Preu"]),
            "Llicència del 1r any inclosa" in row["Descripció"],
            int(re.match(r"\d+", row["Edat mín."])[0]), row["Nom"] not in retired,
        ), row  # fmt: skip
    for row in demo_year.tables("3.6")[1]:
        first = year.get("entry", row["Codi"]).prices.order_by("valid_from", "pk").first()
        assert first.price_member_cents == demo_year.cents(row["Preu"]), row
        assert first.price_non_member_cents == demo_year.cents(row["No soci"] or row["Preu"]), row
    kinds, subtypes, projects = demo_year.tables("3.2")
    for row in kinds:
        kind = year.get("outing_type", row["Tipus"])
        if not row["Origen"].startswith("Ja hi és"):  # els altres conserven el de l'app
            assert kind.default_department.name == row["Departament"], row
    for row in subtypes:
        assert year.get("subtype", row["Subtipus"]).name == row["Subtipus"]
    for row in projects:
        project = EnvironmentalProject.objects.get(name=row["Projecte"])
        assert (project.status == "finished") == bool(row["Acabat"]), row
    for row in demo_year.table("3.3"):
        notes = year.get("place", row["Lloc"]).notes
        level = f"Nivell habitual: {row['Nivell habitual']}." if row["Nivell habitual"] else ""
        assert f"Zona: {row['Zona']}." in notes and level in notes, row
        assert row["Nota pública"] in notes, row
    fields = CustomField.objects.filter(name__in=[r["Camp"] for r in demo_year.table("10.8")])
    assert fields.count() == len(demo_year.table("10.8"))


def check_els_cursos_i_els_alumnes(year):
    courses = demo_year.table("9")
    assert str(len(courses)) == _written()["Cursos i especialitats de l'apartat 9"]
    for row in courses:
        code = row["Codi"]
        activity, students = year.get("activity", code), demo_year.table(code)
        assert activity.status == STATES[row["Estat a D"]], (code, activity.status)
        assert len(students) == int(row["Alumnes"]), code
        own = activity.sessions.filter(reinforcement_for=None).count()
        assert own == len(activities_year.course_sessions(code)), (code, own)
        status = dict.fromkeys(map(_number, students), S.CONFIRMED)
        _check_enrolments(year, code, status, _waiting(demo_year.text(code)))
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
    """A cada sessió ja feta hi ha tothom, amb «Assolit» a les pràctiques, tret del que diu la
    taula 9.1. I res de les que encara han de venir (C12)."""
    said = {
        (row["Curs"], row["Alumne"], year.day(day)): row["Què passa"]
        for row in demo_year.table("9.1")
        for day in row["Dies"].split(", ")
    }
    students = _students(year)
    attendance, assessments = Counter(), Counter()
    for code, number in students.values():
        for day, _start, _end, kind, _place in activities_year.course_sessions(code):
            if day > year.today:
                continue
            if said.get((code, "", day)) == activities_year.NO_ROLL:
                continue
            what = said.get((code, number, day), "")
            present = what != activities_year.ABSENT
            attendance[code, number, day, present] += 1
            assessed = present and what != activities_year.NOT_ASSESSED
            if assessed and kind != Session.Kind.THEORY:
                result = activities_year.ASSESSED.get(what, "achieved")
                assessments[code, number, day, result] += 1
    for row in demo_year.table("9.2"):  # la classe de reforç també es passa llista
        if row["Resposta"] == "Confirmat":
            attendance[row["Curs"], row["Alumne"], year.day(row["Classe o motiu"]), True] += 1

    def found(model, field):
        rows = model.objects.exclude(session=None).select_related("session")
        return Counter(
            (*students.get(row.enrolment_id, ("cap curs", row.enrolment_id)),
             timezone.localdate(row.session.starts_at), getattr(row, field))
            for row in rows
        )  # fmt: skip

    for model, field, expected in (
        (Attendance, "present", attendance), (PracticeAssessment, "result", assessments),
    ):  # fmt: skip
        rows = found(model, field)
        assert rows == expected, _differ(rows, expected)


def check_els_resultats_dels_cursos(year):
    """Aptes, certificats i tramitacions (9.1 i 10.7): tots els aptes tenen certificat i els dels
    cursos, no els de les especialitats, tràmit a la federació."""
    students = {ref: pk for pk, ref in _students(year).items()}
    failed = {(row["Curs"], row["Alumne"]): row["Motiu"] for row in demo_year.tables("9.1")[1]}
    courses = {r["Codi d'aquest document"] for r in demo_year.table("3.6") if r["Classe"] == "Curs"}
    halfway = {row["Codi"]: row["Què hi falta"] for row in demo_year.table("10.7")}
    outcomes, filings = Counter(), Counter()
    for row in demo_year.table("9"):
        code = row["Codi"]
        if row["Estat a D"] == "En curs":
            continue
        unsent = re.search(r"la titulació del (\d+)", halfway.get(code, ""))
        for number in map(_number, demo_year.table(code)):
            passed, pk = (code, number) not in failed, students[code, number]
            outcomes[pk, "pass" if passed else "fail", failed.get((code, number), ""), passed] += 1
            if passed and row["Catàleg"] in courses:
                sent = not (unsent and unsent[1] == number)
                closed = row["Estat a D"] == "Tancada"
                filings[pk, "done" if closed else "filed" if sent else "requested"] += 1
    found = Counter(
        (outcome.enrolment_id, outcome.result, outcome.reason, bool(outcome.certificate_number))
        for outcome in CourseOutcome.objects.all()
    )
    assert found == outcomes, _differ(found, outcomes)
    found = Counter(
        CertificationFiling.objects.exclude(course_outcome=None).values_list(
            "course_outcome__enrolment", "status"
        )
    )
    assert found == filings, _differ(found, filings)
    roger = DiverCertification.objects.get(
        person=year.get("person", "141"), level__name="B1E", source="club_course"
    )
    assert roger.issued_on == activities_year.course_sessions("C01")[-1][0]
    (open_one,) = ReinforcementRequest.objects.filter(status="proposed")
    (waits,) = (ref for ref, reason in failed.items() if reason.startswith("Pendent de reforç"))
    assert open_one.enrolment_id == students[waits]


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


def check_la_fitxa_de_cada_activitat_feta(year):
    """10.1: dies, places, preu, departament, centre de cost i el que se'n diu al web."""
    kinds, subtypes, projects = demo_year.tables("3.2")
    departments = {row["Tipus"]: row["Departament"] for row in kinds}
    centres = {row["Subtipus"]: row["Centre de cost"] for row in subtypes}
    aims = {row["Projecte"]: row["Objectiu"] for row in projects}
    sites = {row["Lloc"]: row["Nota pública"] for row in demo_year.table("3.3")
             if row["Nivell habitual"]}  # fmt: skip
    for row in _done_rows():
        activity, first = year.get("activity", row["Codi"]), year.day(row["Dia"])
        last = re.search(r"Del \d+ al (\d+)/", row["Nota"])
        price = 0 if row["Preu"] == "Gratuïta" else demo_year.cents(row["Preu"])
        assert (
            activity.title, activity.starts_on, activity.ends_on, activity.max_places,
            activity.price_member_cents,
        ) == (
            row["Títol"], first, first.replace(day=int(last[1])) if last else first,
            int(row["Places"]), price,
        ), row["Codi"]  # fmt: skip
        fair = row["Lloc"].startswith("Fira")  # 3.1
        department = "Comunicació" if fair else departments[row["Tipus"]]
        assert activity.department.name == department, row["Codi"]
        if centre := "Fires" if fair else centres.get(row["Subtipus"]):
            assert activity.cost_centre.full_name == f"{department} / {centre}", row["Codi"]
        told = activity.description.lower()
        for said in (sites.get(row["Lloc"]) or row["Lloc"], aims.get(row["Projecte"], "")):
            assert said.lower() in told, (row["Codi"], said)


def check_les_participacions(year):
    students = 0
    attendance = Counter()
    halfway = {row["Codi"]: row["Què hi falta"] for row in demo_year.table("10.7")}
    for row in _done_rows():
        code = row["Codi"]
        status, waiting = _ends_done(row)
        _check_enrolments(year, code, status, waiting)
        came = [who for who, value in status.items() if value == S.CONFIRMED]
        if row["Estat"] == "Cancel·lada":
            continue
        assert len(came) == int(row["Total"]), (code, came)
        students += len(came)
        absent = re.search(r"No es presenta el (\d+)", row["Nota"])
        left = halfway.get(code, "")
        unmarked = re.findall(r"\d+", left) if left.startswith("Passar llista") else []
        for who in set(came) - set(unmarked):
            attendance[
                year.get("enrolment", f"{code}/{who}").pk, who != (absent and absent[1])
            ] += 1
    total = _written()["Participacions a l'apartat 10, sense les cancel·lades"]
    assert str(students) == total, students
    found = Counter(
        Attendance.objects.filter(
            enrolment__in=_enrolments(_codes("10.1"), year), session=None
        ).values_list("enrolment", "present")
    )
    assert found == attendance, _differ(found, attendance)


def check_les_devolucions(year):
    """Qui havia pagat i ja no hi va: 10.2, 10.10 i 11. La d'una activitat feta ja s'ha tornat; la
    d'una de futura espera el tresorer, si 10.10 no diu què n'ha decidit."""
    cases, D = demo_year.table("10.10"), RefundProposal.Status
    answers = {"Devolució feta": D.DONE, "Devolució no feta": D.REJECTED}
    decided = {(row["Codi"], row["Qui"]): answers[row["Què passa"]]
               for row in cases if row["Què passa"] in answers}  # fmt: skip
    paid = {(row["Codi"], row["Qui"]) for row in cases
            if row["Què passa"] == "S'inscriu" and row["Detall"]}  # fmt: skip
    expected = Counter()
    for rows, ends, otherwise in (
        (_done_rows(), _ends_done, D.DONE), (demo_year.table("11"), _ends_future, D.PROPOSED),
    ):  # fmt: skip
        for row in rows:
            code = row["Codi"]
            payers = set(re.findall(r"\b(G\d\d|\d{2,3}) [TBFM]\b", row["Inscrits"]))
            if leaver := _leaver(row) if "Nota" in row else None:
                payers.add(leaver[1])
            for who, status in ends(row)[0].items():
                if status == S.CANCELLED and (who in payers or (code, who) in paid):
                    enrolment = year.get("enrolment", f"{code}/{who}").pk
                    answer = decided.get((code, who), otherwise)
                    expected[enrolment, demo_year.cents(row["Preu"]), answer] += 1
    found = Counter(RefundProposal.objects.values_list("enrolment", "amount_cents", "status"))
    assert found == expected, _differ(found, expected)


def check_els_resultats_ambientals(year):
    rows, written = demo_year.table("10.3"), _written()
    results = {result.activity_id: result for result in EnvironmentalResult.objects.all()}
    assert set(results) == {year.get("activity", row["Codi"]).pk for row in rows}
    for row in rows:
        result = results[year.get("activity", row["Codi"]).pk]
        kilos = f"{result.waste_grams / 1000:.2f} kg".replace(".", ",")
        found = (kilos, result.species.splitlines(), result.observations)
        expected = (row["Residus"], row["Espècies observades"].split(", "), row["Observacions"])
        assert found == expected, (row["Codi"], found)
    grams = sum(result.waste_grams for result in results.values())
    assert f"{grams / 1000:.2f} kg".replace(".", ",") == written["Residus recollits"], grams
    species = {name for result in results.values() for name in result.species.splitlines()}
    assert str(len(species)) == written["Espècies diferents"], len(species)


def check_les_incidencies(year):
    """Les dels cursos (9.1) i les de les sortides (10.5), i cap altra."""
    told = [(r["Curs"], r["Mena"], r["Descripció"]) for r in demo_year.tables("9.1")[2]]
    told += re.findall(r"(\w\d\d), (\w+), «(.+?)»", demo_year.text("10.5"))
    expected = Counter(
        (year.get("activity", code).pk, activities_year.incident_kind(kind), text)
        for code, kind, text in told
    )
    found = Counter(Incident.objects.values_list("activity", "kind", "description"))
    assert found == expected, _differ(found, expected)


def check_les_activitats_futures(year):
    rows = demo_year.table("11")
    assert str(len(rows)) == _written()["Activitats futures"]
    for row in rows:
        code = row["Codi"]
        activity = year.get("activity", code)
        state = next((s for name, s in STATES.items() if row["Estat"].startswith(name)), "open")
        assert activity.status == state, (code, activity.status)
        price = 0 if row["Preu"] == "Gratuïta" else demo_year.cents(row["Preu"])
        assert (
            activity.title,
            activity.starts_on,
            activity.max_places,
            activity.price_member_cents,
        ) == (row["Títol"], year.day(row["Quan"].split(",")[0]), int(row["Places"]), price), code
        assert activity.starts_on > year.today, code
        _check_enrolments(year, code, *_ends_future(row))
        if sessions := re.findall(r"(\d+) (?:teòriques|de piscina|de mar)", row["Tipus"]):
            assert activity.kind == Activity.Kind.COURSE, code
            assert activity.sessions.count() == sum(map(int, sessions)), code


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
