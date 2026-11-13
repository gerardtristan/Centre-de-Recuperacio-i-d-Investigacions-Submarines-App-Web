"""Pantalles d'avaluació, reforç, resultat i certificat (T-M02-17, T-M02-18 i T-M02-19; AC10a,
AC10b, AC11, AC12 i AC13; C3; CA-M02-16, CA-M02-18 i CA-M02-19). Accés directe a cada adreça, amb
permís i sense. Només dades inventades.
"""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.activities import (
    assessment,
    catalogue,
    certificates,
    enrolment,
    permissions,
    reinforcement,
    sessions,
    waitlist,
)
from apps.activities.models import (
    Activity,
    CourseOutcome,
    DiverCertification,
    PracticeAssessment,
    ReinforcementRequest,
    Session,
)
from apps.core.models import AuditEntry, Charge
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import (
    BEFORE_DEADLINE,
    REASON,
    a_member,
    an_entry,
    an_open_course,
    at,
    client_for,
    pay,
)

pytestmark = pytest.mark.django_db

NOW = BEFORE_DEADLINE


def page(response):
    return main_of(response.content.decode())


def confirmed(activity, first="Alumna"):
    account = a_member(first)
    row = enrolment.enrol(activity, account.person, channel="account", actor=account, now=NOW)
    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    row.refresh_from_db()
    return row


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


@pytest.fixture
def course(manager, make_admin):  # noqa: F811
    """Un curs en marxa avui (les vistes miren l'hora real), amb una pràctica de `own`, una de
    `other` i dos alumnes confirmats."""
    own, other = make_admin("instructor"), make_admin("instructor")
    entry = an_entry(manager, reinforcement_price_cents=3000, level="Nivell inventat B1")
    activity = an_open_course(manager, entry, title="Curs inventat d'avaluació")
    practice = sessions.add_session(
        activity,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=at(2027, 6, 14, 11),
        ends_at=at(2027, 6, 14, 13),
        is_practice=True,
        instructors=[own.person],
    )
    sea = sessions.add_session(
        activity,
        by=manager,
        kind=Session.Kind.SEA,
        starts_at=at(2027, 6, 15, 9),
        ends_at=at(2027, 6, 15, 12),
        is_practice=True,
        instructors=[other.person],
    )
    student, mate = confirmed(activity), confirmed(activity, "Company")
    today = timezone.localdate()
    began = timezone.now() - datetime.timedelta(hours=3)
    Activity.objects.filter(pk=activity.pk).update(
        starts_on=today, ends_on=today, status=Activity.Status.IN_PROGRESS
    )
    Session.objects.filter(pk=practice.pk).update(
        starts_at=began, ends_at=began + datetime.timedelta(hours=1)
    )
    Session.objects.filter(pk=sea.pk).update(
        starts_at=began + datetime.timedelta(hours=1), ends_at=began + datetime.timedelta(hours=2)
    )
    for item in (activity, practice, sea):
        item.refresh_from_db()
    return type(
        "Course",
        (),
        {
            "activity": activity,
            "practice": practice,
            "sea": sea,
            "own": own,
            "other": other,
            "student": student,
            "mate": mate,
        },
    )


def sheet_url(course, session):
    return (
        reverse("administration:activity_assessment", args=[course.activity.pk])
        + f"?sessio={session.pk}"
    )


def student_url(course, name="assessment_student", row=None):
    row = row or course.student
    return reverse(f"administration:{name}", args=[course.activity.pk, row.pk])


def a_class(prefix, teacher, day="2099-03-01"):
    return {
        f"{prefix}-kind": "pool",
        f"{prefix}-starts_at": f"{day}T18:00",
        f"{prefix}-ends_at": f"{day}T20:00",
        f"{prefix}-location": "Piscina inventada",
        f"{prefix}-instructors": [str(teacher.person.pk)],
    }


# --- L'instructor avalua (T-M02-17) --------------------------------------------------------------


def test_the_instructor_fills_the_assessment_sheet_of_the_own_practice(course):
    client = client_for(course.own)
    overview = page(
        client.get(reverse("administration:activity_assessment", args=[course.activity.pk]))
    )
    assert (
        f"?sessio={course.practice.pk}" in overview and f"?sessio={course.sea.pk}" not in overview
    )
    assert "Alumna Prova" in overview and "example.org" not in overview

    url = sheet_url(course, course.practice)
    shown = page(client.get(url))
    assert "Alumna Prova" in shown and "Company Prova" in shown and "Sense dades de salut" in shown

    data = {
        "sessio": str(course.practice.pk),
        f"result_{course.student.pk}": "needs_reinforcement",
        f"notes_{course.student.pk}": "Li costa la flotabilitat (dada inventada).",
        f"result_{course.mate.pk}": "",  # sense avaluar: no es desa
        f"notes_{course.mate.pk}": "",
    }
    response = client.post(url, data)

    assert response.status_code == 303 and response["Location"] == url
    mark = PracticeAssessment.objects.get()
    assert (mark.enrolment, mark.result, mark.recorded_by) == (
        course.student,
        "needs_reinforcement",
        course.own,
    )
    assert "Li costa la flotabilitat" in page(client.get(url))


def test_ca_m02_16_the_sheet_of_another_instructor_is_not_found_and_logged(course):
    client = client_for(course.own)
    url = sheet_url(course, course.sea)
    data = {"sessio": str(course.sea.pk), f"result_{course.student.pk}": "achieved"}

    assert client.get(url).status_code == 404
    assert client.post(url, data).status_code == 404

    assert AuditEntry.objects.filter(action=permissions.OUT_OF_SCOPE).count() == 2
    assert not PracticeAssessment.objects.exists()


def test_an_instructor_of_another_course_opens_nothing_here(course, make_admin):  # noqa: F811
    stranger = client_for(make_admin("instructor"))
    for url in (
        reverse("administration:activity_assessment", args=[course.activity.pk]),
        student_url(course),
    ):
        assert stranger.get(url).status_code == 404
    data = {"reforc-classes": "1", "reforc-reason": REASON}
    assert stranger.post(student_url(course, "reinforcement_propose"), data).status_code == 404
    data = {"resultat-result": "pass"}
    assert stranger.post(student_url(course, "outcome_record"), data).status_code == 404
    assert not ReinforcementRequest.objects.exists() and not CourseOutcome.objects.exists()
    assert AuditEntry.objects.filter(action=permissions.OUT_OF_SCOPE).count() == 4


@pytest.mark.parametrize("role", ["courses_manager", "treasurer", "secretary", "board"])
def test_who_does_not_teach_does_not_assess(course, make_admin, role):  # noqa: F811
    """RN-RP-04: avaluar, proposar reforç i posar apte només ho fa qui fa classe."""
    client = client_for(make_admin(role))
    assert client.get(sheet_url(course, course.practice)).status_code == 404
    assert client.get(student_url(course)).status_code == 404
    data = {"resultat-result": "pass"}
    assert client.post(student_url(course, "outcome_record"), data).status_code == 404
    assert not CourseOutcome.objects.exists()


# --- Reforç (T-M02-18; CA-M02-18) ----------------------------------------------------------------


def test_ca_m02_18_reinforcement_from_proposal_to_the_students_page(course, manager):
    teacher, boss = client_for(course.own), client_for(manager)
    propose = student_url(course, "reinforcement_propose")

    assert "Proposa el reforç" in page(teacher.get(student_url(course)))
    response = teacher.post(propose, {"reforc-classes": "2", "reforc-reason": ""})
    assert response.status_code == 200 and "motiu" in page(response).lower()
    assert (
        teacher.post(propose, {"reforc-classes": "2", "reforc-reason": REASON}).status_code == 303
    )
    proposal = ReinforcementRequest.objects.get()

    listing = page(boss.get(reverse("administration:reinforcement_proposals")))
    decide = reverse("administration:reinforcement_decide", args=[proposal.pk])
    assert decide in listing and "Alumna Prova" in listing
    shown = page(boss.get(decide))
    assert "30,00" in shown and "Classe 2" in shown
    # Falta la data de la segona classe: no es crea res.
    data = {"accio": "confirma", **a_class("classe0", course.own)}
    assert boss.post(decide, data).status_code == 200
    assert not Session.objects.filter(reinforcement_for=course.student).exists()

    data.update(a_class("classe1", course.own, "2099-03-03"))
    assert boss.post(decide, data).status_code == 303

    proposal.refresh_from_db()
    assert proposal.status == "confirmed" and proposal.charge.amount_cents == 3000
    assert Session.objects.filter(reinforcement_for=course.student).count() == 2
    assert decide not in page(boss.get(reverse("administration:reinforcement_proposals")))
    # L'alumna ho veu al seu progrés, amb el preu; el company, no.
    account = course.student.person.accounts.get(kind="personal")
    mine = page(client_for(account).get(reverse("activities:my_detail", args=[course.student.pk])))
    assert "Classes de reforç" in mine and "30,00" in mine and "pendent de pagament" in mine
    mate = course.mate.person.accounts.get(kind="personal")
    theirs = page(client_for(mate).get(reverse("activities:my_detail", args=[course.mate.pk])))
    assert "Classes de reforç" not in theirs and "01/03/2099" not in theirs
    # I el calendari del company no porta les classes de reforç de l'altra (RN-M02-25).
    calendar = client_for(mate).get(reverse("activities:my_calendar", args=[course.mate.pk]))
    assert calendar.content.decode().count("BEGIN:VEVENT") == 2


def test_the_manager_rejects_a_proposal_with_a_reason(course, manager, make_admin):  # noqa: F811
    proposal = reinforcement.propose(course.student, by=course.own, classes=1, reason=REASON)
    decide = reverse("administration:reinforcement_decide", args=[proposal.pk])
    for role in ("instructor", "treasurer", "secretary"):
        client = client_for(make_admin(role))
        assert client.get(reverse("administration:reinforcement_proposals")).status_code == 404
        assert client.get(decide).status_code == 404
        data = {"accio": "rebutja", "rebutja-reason": REASON}
        assert client.post(decide, data).status_code == 404
    boss = client_for(manager)
    assert boss.post(decide, {"accio": "rebutja", "rebutja-reason": ""}).status_code == 200
    assert boss.post(decide, {"accio": "rebutja", "rebutja-reason": REASON}).status_code == 303
    proposal.refresh_from_db()
    assert (
        proposal.status == "rejected"
        and not Charge.objects.filter(concept__startswith="Reforç").exists()
    )


# --- Apte i certificat (T-M02-19; CA-M02-19) -----------------------------------------------------


def test_ca_m02_19_from_the_outcome_to_the_certificate_the_student_downloads(course, manager):
    level = catalogue.create_level(by=manager, name="Nivell inventat B1", rank=10)
    teacher, boss = client_for(course.own), client_for(manager)
    account = course.student.person.accounts.get(kind="personal")
    student = client_for(account)
    record = student_url(course, "outcome_record")
    listing = reverse("administration:activity_certificates", args=[course.activity.pk])
    certificate = reverse("activities:my_certificate", args=[course.student.pk])

    # Sense resultat apte no hi ha certificat, ni per al responsable ni per a l'alumna.
    assert "Emet el certificat" not in page(boss.get(listing))
    assert (
        boss.post(
            listing, {"inscripcio": str(course.student.pk), "level": str(level.pk)}
        ).status_code
        == 200
    )
    assert student.get(certificate).status_code == 404
    assert not CourseOutcome.objects.exists()

    assert (
        teacher.post(record, {"resultat-result": "fail", "resultat-reason": ""}).status_code == 200
    )
    assert teacher.post(record, {"resultat-result": "pass"}).status_code == 303
    assert "Emet el certificat" in page(boss.get(listing))
    response = boss.post(listing, {"inscripcio": str(course.student.pk), "level": str(level.pk)})
    assert response.status_code == 303

    outcome = CourseOutcome.objects.get()
    assert outcome.certificate_number.startswith(f"C-{timezone.localdate().year}-0001")
    assert DiverCertification.objects.get(course_outcome=outcome).level == level
    assert outcome.certificate_number in page(boss.get(listing))
    # L'instructor ja no pot canviar el resultat.
    assert "ja no es pot canviar" in page(teacher.get(student_url(course)))
    assert (
        teacher.post(record, {"resultat-result": "fail", "resultat-reason": REASON}).status_code
        == 200
    )
    # L'alumna el veu i el pot imprimir; una altra persona, no.
    detail = page(student.get(reverse("activities:my_detail", args=[course.student.pk])))
    assert certificate in detail and "Apte" in detail
    shown = page(student.get(certificate))
    assert outcome.certificate_number in shown and "Alumna Prova" in shown
    assert "Nivell inventat B1" in shown and "data-imprimeix" in shown
    mate = course.mate.person.accounts.get(kind="personal")
    assert client_for(mate).get(certificate).status_code == 404


@pytest.mark.parametrize("role", ["instructor", "treasurer", "secretary", "board"])
def test_without_ac13_no_certificates(course, make_admin, role):  # noqa: F811
    certificates.record_outcome(course.student, result="pass", by=course.own)
    client = client_for(make_admin(role))
    listing = reverse("administration:activity_certificates", args=[course.activity.pk])
    assert client.get(listing).status_code == 404
    assert client.post(listing, {"inscripcio": str(course.student.pk)}).status_code == 404
    assert not CourseOutcome.objects.exclude(certificate_number="").exists()


def test_the_progress_shows_the_own_assessments_only(course):
    assessment.assess(
        course.practice, course.student, result="achieved", notes="Nota pròpia", by=course.own
    )
    assessment.assess(
        course.practice, course.mate, result="not_achieved", notes="Nota aliena", by=course.own
    )
    account = course.student.person.accounts.get(kind="personal")

    shown = page(client_for(account).get(reverse("activities:my_detail", args=[course.student.pk])))

    assert "El meu progrés" in shown and "Assolit" in shown and "Nota pròpia" in shown
    assert "Nota aliena" not in shown and "No assolit" not in shown
