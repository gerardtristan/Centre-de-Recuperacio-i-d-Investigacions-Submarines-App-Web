# ruff: noqa: F811
"""ENC-172, segona part: «Com va» d'un curs i d'una activitat, a l'inici i a la fitxa de
l'administració. Només dades inventades."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_PERSONAL
from apps.activities import certificates, filings
from apps.activities.journey import activity_journeys
from apps.activities.models import Activity, CourseOutcome, Enrolment
from apps.core import business_settings, charges
from apps.core.models import Charge, Payment, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, handover
from apps.equipment.models import EquipmentNeed
from apps.equipment.tests.test_assignments import jacket, keeper, kind, outing  # noqa: F401
from apps.members.tests.test_admissions import admin_client

from .helpers import a_course, a_person, a_personal_account, moment
from .test_attendance import a_session, enrolled
from .test_certificates import DAY, course  # noqa: F401 (fixture)
from .test_charge_paid import SYSTEM, enrolment, manager  # noqa: F401 (fixture)
from .test_first_star import with_official_level

pytestmark = pytest.mark.django_db
S = Enrolment.Status
O = CourseOutcome.Result  # noqa: E741
WAITING = "Esperem una cosa teva"
AFTER = moment(2027, 6, 16)  # el curs i la sortida són el 14 i el 15 de juny


def states(journey):
    return [(e["titol"], e["estat"]) for e in journey["etapes"]]


def opened(row):
    """La inscripció, amb l'activitat publicada."""
    Activity.objects.filter(pk=row.activity_id).update(status=Activity.Status.OPEN)
    row.activity.refresh_from_db()
    return row


def one(row, **kwargs):
    (journey,) = activity_journeys(row.person, **kwargs)
    return journey


def pay(row):
    payment = Payment.objects.create(
        charge=row.charge, method=Payment.Method.CARD, amount_cents=row.charge.amount_cents,
        paid_at=timezone.now(),
    )  # fmt: skip
    charges.mark_paid(row.charge, payment, origin="provider", by=SYSTEM)


def home_of(login_as, person):
    client = login_as(a_personal_account(person), AREA_PERSONAL)
    return lambda: main_of(client.get(reverse("core:home")).content.decode())


# --- Una activitat ------------------------------------------------------------------------------


def test_the_payment_is_only_done_when_the_server_has_it_paid(manager):
    """Criteri 1."""
    row = opened(enrolment(manager))
    Payment.objects.create(charge=row.charge, method=Payment.Method.CARD, amount_cents=4500)
    journey = one(row)
    assert journey["titol"] == row.activity.title
    assert states(journey) == [
        ("Inscripció", "feta"),
        ("Pagament", "ara"),
        ("El dia", "pendent"),
        ("Feta", "pendent"),
    ]
    pay(row)
    assert states(one(row))[1:3] == [("Pagament", "feta"), ("El dia", "ara")]
    assert one(row)["etapes"][1]["data"] == timezone.localdate()


def test_a_free_activity_without_material_has_neither_stage(manager):
    """Criteri 3."""
    row = opened(enrolled(outing(manager)))
    assert [title for title, _state in states(one(row))] == ["Inscripció", "El dia", "Feta"]
    assert one(row)["etapes"][1]["detall"].startswith("Del 14/06/2027 al 15/06/2027. ")


def test_after_the_day_it_only_stays_while_something_is_owed(manager, make_admin):
    row = opened(enrolment(manager))
    EquipmentNeed.objects.create(enrolment=row, equipment_type=kind("Jaquet"), brings_own=False)
    late = {"now": AFTER}
    assert dict(states(one(row, **late)))["Pagament"] == "ara"
    viewer = make_admin("administrator")
    assert one(row, viewer=viewer, **late)
    blind = make_admin("administrator", without=["payments.view"])
    assert activity_journeys(row.person, viewer=blind, **late) == []  # no diu que deu diners
    pay(row)
    assert one(row, now=moment(2027, 6, 15, 23))  # l'últim dia encara hi és
    assert activity_journeys(row.person, **late) == []  # ni «Material, ara»


def test_a_cancelled_charge_has_no_payment_stage(manager):
    """Una devolució total anul·la el càrrec: ja no hi ha res a pagar."""
    row = opened(enrolment(manager, status=S.CONFIRMED))
    Charge.objects.filter(pk=row.charge_id).update(
        status=Charge.Status.CANCELLED, cancel_reason="Nota inventada"
    )
    assert [title for title, _state in states(one(row))] == ["Inscripció", "El dia", "Feta"]


def test_the_material_is_done_when_all_of_it_is_delivered(manager, keeper):
    row = opened(enrolled(outing(manager)))
    needs = EquipmentNeed.objects
    own = needs.create(enrolment=row, equipment_type=kind("Aletes"), brings_own=True)
    assert "Material" not in dict(states(one(row)))  # el porta tot
    needs.create(enrolment=row, equipment_type=kind("Jaquet"), brings_own=False)
    assert dict(states(one(row)))["Material"] == "ara"
    given = assignments.assign_club(row, jacket(keeper), by=keeper)
    assert dict(states(one(row)))["Material"] == "ara"  # assignat encara no és lliurat (P-1309)
    handover.deliver(given, by=keeper)
    assert states(one(row))[1:3] == [("Material", "feta"), ("El dia", "ara")]
    needs.filter(pk=own.pk).update(brings_own=False)  # també necessita les aletes
    assert dict(states(one(row)))["Material"] == "ara"


@pytest.mark.parametrize("status", [S.WAITLISTED, S.OFFERED, S.CANCELLED, S.EXPIRED])
def test_without_a_place_there_is_no_journey(manager, status):
    row = opened(enrolled(outing(manager)))
    assert one(row)
    Enrolment.objects.filter(pk=row.pk).update(status=status, cancelled_reason="Nota inventada")
    assert activity_journeys(row.person) == []


@pytest.mark.parametrize("status", ["draft", "done", "closed", "cancelled"])
def test_a_finished_or_cancelled_activity_has_no_journey(manager, status):
    row = opened(enrolled(outing(manager)))
    Activity.objects.filter(pk=row.activity_id).update(
        status=status, cancellation_reason="Nota inventada"
    )
    assert activity_journeys(row.person) == []


# --- Un curs ------------------------------------------------------------------------------------


def test_a_course_from_the_classes_to_the_club_certificate(course):
    row = course.student
    journey = one(row)
    assert [s for s in states(journey) if s[0] != "Pagament"] == [
        ("Inscripció", "feta"),
        ("Classes", "pendent"),
        ("Avaluació", "pendent"),
        ("Titulació", "pendent"),
    ]
    detail = journey["etapes"][2]["detall"]
    assert detail.startswith("0 de 1 fetes. La pròxima: 14/06/2027, a les 09:00. ")
    pay(row)
    journey = one(row, now=AFTER)
    assert states(journey)[2:4] == [("Classes", "feta"), ("Avaluació", "ara")]
    assert journey["etapes"][2]["detall"].startswith("1 de 1 fetes. L'horari")
    certificates.record_outcome(row, result=O.PASS, by=course.teacher)
    assert states(one(row, now=AFTER))[3:] == [("Avaluació", "feta"), ("Titulació", "ara")]
    certificates.issue(row, by=course.manager, today=DAY)
    assert activity_journeys(row.person, now=AFTER) == []  # acabat: no hi ocupa lloc


def test_the_homologation_only_with_an_official_level(course, make_admin):
    star, row = with_official_level(course), course.student
    pay(row)
    assert states(one(row))[-2:] == [("Homologació", "pendent"), ("Titulació", "pendent")]
    certificates.record_outcome(row, result=O.PASS, by=course.teacher)
    certificates.issue(row, by=course.manager, today=DAY)
    assert states(one(row, now=AFTER))[-2:] == [("Homologació", "ara"), ("Titulació", "pendent")]
    secretary = make_admin(Role.Code.SECRETARY)
    filing = filings.mark_filed(row.outcome.filings.get(), by=secretary)
    assert states(one(row, now=AFTER))[-2:] == [("Homologació", "feta"), ("Titulació", "ara")]
    filings.mark_done(filing, by=secretary, target_level=star, number="X-1", issued_on=DAY)
    assert activity_journeys(row.person, now=AFTER) == []


def test_a_fail_or_a_rejected_filing_is_not_shown(course, make_admin):
    """Criteris 2 i 5 (P-1308): ni «Rebutjada», ni a mitges, ni cap motiu."""
    with_official_level(course)
    certificates.record_outcome(course.mate, result=O.FAIL, reason="Nota", by=course.teacher)
    assert activity_journeys(course.mate.person) == []
    certificates.record_outcome(course.student, result=O.PASS, by=course.teacher)
    outcome = certificates.issue(course.student, by=course.manager, today=DAY)
    filings.reject(outcome.filings.get(), by=make_admin(Role.Code.SECRETARY), reason="Nota")
    assert activity_journeys(course.student.person) == []


def test_a_closed_course_without_a_result_is_over(course):
    Activity.objects.filter(pk=course.activity.pk).update(status="closed")
    assert activity_journeys(course.student.person) == []


def test_the_next_class_is_one_that_has_not_started(course):
    a_session(course.manager, course.activity, DAY)  # el 20 de juny a les 9 h
    during = one(course.student, now=moment(2027, 6, 14, 10))["etapes"][2]["detall"]
    assert during.startswith("0 de 2 fetes. La pròxima: 20/06/2027, a les 09:00. ")
    last = one(course.student, now=moment(2027, 6, 20, 10))["etapes"][2]["detall"]
    assert last.startswith("1 de 2 fetes. L'horari")


def test_without_classes_the_stage_says_so_and_does_not_stay_open(course):
    course.activity.sessions.update(cancelled=True, cancellation_reason="Nota inventada")
    stage = one(course.student)["etapes"][2]
    assert stage["titol"] == "Classes" and "Encara no hi ha classes programades." in stage["detall"]
    pay(course.student)
    after = states(one(course.student, now=moment(2027, 12, 1)))
    assert "Classes" not in dict(after) and ("Avaluació", "ara") in after


def test_a_closed_course_is_hidden_from_who_cannot_see_the_results(course, make_admin):
    with_official_level(course)
    certificates.record_outcome(course.student, result=O.PASS, by=course.teacher)
    Activity.objects.filter(pk=course.activity.pk).update(status="closed")
    people = (course.student.person, course.mate.person)  # apte i sense resultat
    viewer = make_admin("administrator")
    assert [len(activity_journeys(p, viewer=viewer)) for p in people] == [1, 0]
    viewer = make_admin("administrator", without=["activities.filings.manage"])
    assert [activity_journeys(p, viewer=viewer) for p in people] == [[], []]


def test_more_courses_cost_the_same_queries(manager):
    person = a_person("Alumna")

    def queries(count):
        for _i in range(count):
            row = opened(enrolled(a_course(manager)))
            a_session(manager, row.activity, DAY)
            Enrolment.objects.filter(pk=row.pk).update(person=person)
        with CaptureQueriesContext(connection) as captured:
            found = len(activity_journeys(person))
        return found, len(captured)

    (first, cost), (second, more) = queries(1), queries(3)
    assert (first, second) == (1, 4) and cost == more


# --- Els textos i les pantalles -----------------------------------------------------------------


def test_the_stage_texts_are_editable(manager, make_admin):
    """Criteri 4: el que calcula el servidor es queda davant del text."""
    key = "texts-activities.recorregut-activitat-dia"
    business_settings.change(key, "Porta el carnet.", make_admin("administrator"))
    row = opened(enrolled(outing(manager, days=1)))
    assert one(row)["etapes"][1]["detall"] == "14/06/2027. Porta el carnet."


def test_the_home_offers_the_payment_once(manager, login_as):
    row = opened(enrolment(manager))
    home = home_of(login_as, row.person)
    html = home()
    assert WAITING in html and "Paga la inscripció" in html
    assert html.count(reverse("payments:charge", args=[row.charge_id])) == 1
    assert html.count("boto-principal") == 1 and "Què has de fer ara" not in html
    pay(row)
    Enrolment.objects.filter(pk=row.pk).update(status=S.CONFIRMED)
    html = home()
    assert WAITING not in html and "Etapa 3 de 4, ara" in " ".join(html.split())


def test_what_waits_for_the_person_goes_first_with_its_deadline(manager, login_as):
    quiet, waiting = opened(enrolment(manager, status=S.CONFIRMED)), opened(enrolment(manager))
    pay(quiet)
    Enrolment.objects.filter(pk=waiting.pk).update(
        person=quiet.person, payment_due_at=moment(2027, 5, 3, 18)
    )
    Charge.objects.filter(pk=waiting.charge_id).update(person=quiet.person)
    html = " ".join(home_of(login_as, quiet.person)().split())
    assert "Es pot pagar fins al 03/05/2027, a les 18:00." in html
    ids = [f'id="recorregut-inscripcio-{row.pk}-titol"' for row in (waiting, quiet)]
    assert 0 < html.index(ids[0]) < html.index(ids[1])


def file_of(account, person):
    url = reverse("administration:non_member_detail", args=[person.pk])
    return " ".join(main_of(admin_client(account).get(url).content.decode()).split())


def test_the_administration_sees_each_stage_with_the_permission_of_its_data(manager, make_admin):
    row = opened(enrolment(manager))
    EquipmentNeed.objects.create(enrolment=row, equipment_type=kind("Jaquet"), brings_own=False)
    html = file_of(make_admin("administrator"), row.person)
    assert "Etapa 2 de 5, ara" in html and WAITING not in html and "Paga la" not in html
    without = make_admin("administrator", without=["payments.view"])
    titles = [t for t, _s in states(one(row, viewer=without))]
    assert titles == ["Inscripció", "Material", "El dia", "Feta"]
    without = make_admin("administrator", without=["equipment.participants.view"])
    titles = [t for t, _s in states(one(row, viewer=without))]
    assert titles == ["Inscripció", "El dia", "Feta"]
    without = make_admin("administrator", without=["activities.participants.view"])
    assert "recorregut" not in file_of(without, row.person)


@pytest.mark.parametrize(
    "code",
    [
        ["activities.certificate.issue", "activities.outcome.record"],
        ["activities.filings.manage"],
        ["activities.certifications.manage"],
    ],
)
def test_without_the_permission_of_the_results_a_fail_looks_the_same(course, make_admin, code):
    """Qui no pot veure un resultat tampoc no el dedueix de si el recorregut hi és."""
    certificates.record_outcome(course.mate, result=O.FAIL, reason="Nota", by=course.teacher)
    assert activity_journeys(course.mate.person, viewer=make_admin("administrator")) == []
    viewer = make_admin("administrator", without=code)  # el treu al rol, per a tots els comptes
    passed, failed = [states(one(row, viewer=viewer)) for row in (course.student, course.mate)]
    assert passed == failed and passed[-1][0] == "Classes"
