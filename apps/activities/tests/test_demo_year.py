"""Catàlegs i cursos del conjunt «any» (docs/guies/dades-demo-any.md, 3.2 a 3.4, 3.6, 9 i 16), amb
una sola càrrega per a tot el fitxer."""

import datetime
from collections import Counter

import pytest
from django.db import transaction
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.accounts import demo_year as accounts_year
from apps.activities import demo_year as activities_year
from apps.activities.models import (
    Activity,
    Attendance,
    CertificationFiling,
    CourseOutcome,
    DiverCertification,
    Enrolment,
    Incident,
    PracticeAssessment,
    ReinforcementRequest,
    TrainingCatalogueEntry,
)
from apps.core import demo_year
from apps.core.models import AuditEntry, Payment, Person
from apps.equipment import demo_year as equipment_year
from apps.equipment.models import CentreRate, DiveCentre
from apps.licences import demo_year as licences_year
from apps.licences.models import Licence
from apps.margins.models import MarginSnapshot
from apps.members import demo_year as members_year
from apps.members.models import Member, MembershipType, MemberStatusChange
from apps.treasury import demo_year as treasury_year

pytestmark = pytest.mark.django_db
TODAY = datetime.date(2026, 12, 22)
PASSWORD = "contrasenya-de-proves-1954"  # noqa: S105 (dada inventada de proves)
SECRET = "PROVESCRISNOESSECRETPROVESCRIS22"  # noqa: S105 gitleaks:allow (TOTP de prova)
APPS = (accounts_year, treasury_year, licences_year, members_year, equipment_year, activities_year)


def join(year, row):
    """Els socis 141 a 156 arriben amb les quotes, en una altra branca: aquí, actius i prou."""
    person = members_year.create_person(
        year, row["Núm."], Person.Origin.WEB, **members_year.person_fields(row)
    )
    kind = MembershipType.objects.get(full_rights=row["Tipus"] == "Ple dret")
    member = Member.objects.create(
        person=person, member_number=int(row["Núm."]), type=kind,
        status=Member.Status.ACTIVE, joined_on=timezone.localdate(),
    )  # fmt: skip
    MemberStatusChange.objects.create(
        member=member, to_status=Member.Status.ACTIVE, to_type=kind, effective_on=member.joined_on
    )
    if person.contact_email:
        accounts_year.open_personal(year, row["Núm."])


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for app in APPS:
            app.plan(year)
        for row in demo_year.table("4"):
            if int(row["Núm."]) > members_year.LAST_IMPORTED:
                year.at(year.day(row["Alta"]), "12:00", join, year, row)
        year.run()
        yield year
        transaction.set_rollback(True)


def courses():
    return Activity.objects.filter(kind=Activity.Kind.COURSE)


def test_els_catalegs_del_document(year):
    entries = TrainingCatalogueEntry.objects.all()
    assert (entries.count(), entries.filter(active=False).get().name) == (
        12, "Instructor 1 estrella",
    )  # fmt: skip
    first_star = year.get("entry", "B1E")
    assert first_star.official_level.name == "B1E"
    assert first_star.prices.latest("pk").includes_first_licence
    assert year.get("entry", "INTROTEC").price_non_member_cents == 34000
    assert year.get("entry", "BATEIG").min_age == 14
    assert year.get("place", "Boreas").notes.startswith("Zona: Palamós. Nivell habitual: B2E.")
    assert year.get("project", "MINKA") and year.get("subtype", "Restauració")
    assert year.get("outing_type", "Xerrada").default_department.name == "Història"


def test_els_centres_i_les_tarifes_amb_data_de_vigencia(year):
    assert DiveCentre.objects.count() == 2
    boat = CentreRate.objects.filter(
        centre=year.get("centre", "Centre de busseig de Palamós (prova)"),
        label="Immersió amb vaixell i ampolla",
    ).order_by("valid_from")
    assert [(r.valid_from.year, r.valid_from.month, r.cost_cents) for r in boat] == [
        (2025, 1, 2800), (2025, 9, 3000),
    ]  # fmt: skip
    assert boat[0].superseded_by == boat[1]
    assert CentreRate.objects.count() == 7


def test_dotze_cursos_i_53_alumnes_en_l_estat_que_toca(year):
    assert courses().count() == 12
    states = {"Tancada": "closed", "Feta": "done", "En curs": "in_progress"}
    for row in demo_year.table("9"):
        assert year.get("activity", row["Codi"]).status == states[row["Estat a D"]], row["Codi"]
    students = Enrolment.objects.filter(activity__in=courses())
    assert students.count() == 53
    assert set(students.values_list("status", flat=True)) == {Enrolment.Status.CONFIRMED}
    assert MarginSnapshot.objects.count() == 10


def test_els_cobraments_dels_cursos_mes_a_mes(year):
    months = (
        Payment.objects.filter(
            charge__in=Enrolment.objects.filter(activity__in=courses()).values("charge")
        )
        .annotate(month=TruncMonth("paid_at"))
        .values_list("month")
        .annotate(total=Sum("amount_cents"))
    )
    found = {month.strftime("%m/%Y"): total for month, total in months}
    expected = {r["Mes"]: demo_year.cents(r["Cursos"]) for r in demo_year.table("16.2")}
    total = expected.pop("**Total**")
    assert found == {month: cents for month, cents in expected.items() if cents}
    assert sum(found.values()) == total == 1301000


def test_l_assistencia_i_les_avaluacions(year):
    absent = Attendance.objects.filter(present=False)
    assert absent.count() == 3 + 1 + 3 + 1 + 1
    held = {code: activities_year._sessions(code) for code in ("C01", "C12")}
    first = Attendance.objects.filter(enrolment__activity=year.get("activity", "C01"))
    assert first.count() == 19 * 5 == len(held["C01"]) * 5
    # Del C12, només les sessions que ja s'han fet.
    last = Attendance.objects.filter(enrolment__activity=year.get("activity", "C12"))
    assert last.count() == sum(day <= TODAY for day, *_rest in held["C12"]) * 4 == 9 * 4
    results = Counter(PracticeAssessment.objects.values_list("result", flat=True))
    assert (results["not_achieved"], results["needs_reinforcement"]) == (3, 3)
    assert {i.kind for i in Incident.objects.all()} == {"boat", "weather"}


def test_els_resultats_els_certificats_i_les_tramitacions(year):
    outcomes = Counter(CourseOutcome.objects.values_list("result", flat=True))
    assert outcomes == {"pass": 53 - 4 - 3, "fail": 3}  # el C12 encara no té resultats
    assert CourseOutcome.objects.exclude(certificate_number="").count() == 46
    assert CertificationFiling.objects.filter(status="done").count() == 4 + 5 + 4
    assert CertificationFiling.objects.filter(status="filed").count() == 3  # C09
    roger = DiverCertification.objects.filter(
        person=year.get("person", "141"), level__name="B1E", source="club_course"
    ).get()
    assert roger.issued_on == datetime.date(2025, 11, 30)
    proposal = ReinforcementRequest.objects.get()
    assert (proposal.status, proposal.enrolment.person) == (
        "proposed", year.get("person", "142"),
    )  # fmt: skip


def test_la_primera_llicencia_nomes_als_aptes_dels_b1e(year):
    included = Licence.objects.filter(price_kind="included").select_related("person__member")
    assert {licence.person.member.member_number for licence in included} == {
        141, 142, 144, 145, 149, 150, 152, 153,
    }  # fmt: skip


def test_el_registre_porta_la_data_dels_fets(year):
    course = year.get("activity", "C03")
    entries = AuditEntry.objects.filter(
        target_type="activities.activity", target_id=str(course.pk), field="status"
    ).order_by("pk")
    steps = [(timezone.localtime(e.created_at).strftime("%d/%m/%Y"), e.new_value) for e in entries]
    assert steps == [
        ("14/12/2025", "open"), ("11/01/2026", "registration_closed"),
        ("13/01/2026", "in_progress"), ("01/03/2026", "done"), ("11/03/2026", "closed"),
    ]  # fmt: skip
