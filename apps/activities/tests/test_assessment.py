"""Avaluació, reforç, resultat i certificat (T-M02-17, T-M02-18, T-M02-19 i part de la T-M02-31;
P-M02-F; RN-M02-14 a RN-M02-17 i RN-M02-31; CA-M02-18, CA-M02-19 i CA-M02-33; AC10a, AC10b, AC11,
AC12 i AC13). Només dades inventades.
"""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404

from apps.activities import (
    assessment,
    catalogue,
    certificates,
    duplicate,
    enrolment,
    notifications,
    permissions,
    reinforcement,
    requirements,
    sessions,
    states,
    waitlist,
)
from apps.activities.models import (
    Activity,
    CourseOutcome,
    DiverCertification,
    Enrolment,
    PracticeAssessment,
    ReinforcementRequest,
    Session,
    TrainingCatalogueEntry,
)
from apps.core.models import AuditEntry, Charge, OutgoingEmail
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import (
    BEFORE_DEADLINE,
    REASON,
    a_member,
    an_entry,
    an_open_course,
    an_open_outing,
    at,
    pay,
)

pytestmark = pytest.mark.django_db

S = Enrolment.Status
R = PracticeAssessment.Result
NOW = BEFORE_DEADLINE
DAY = datetime.date(2027, 6, 14)
LATER = datetime.date(2027, 6, 20)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


def confirmed(activity, account=None, first="Alumna"):
    account = account or a_member(first)
    row = enrolment.enrol(activity, account.person, channel="account", actor=account, now=NOW)
    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    row.refresh_from_db()
    return row


@pytest.fixture
def course(manager, make_admin):  # noqa: F811
    """Un curs amb preu de reforç (3000), una teoria i una pràctica de l'instructor `own`, una
    pràctica d'un altre instructor i dos alumnes confirmats."""
    own, other = make_admin("instructor"), make_admin("instructor")
    entry = an_entry(manager, reinforcement_price_cents=3000, level="Nivell inventat B1")
    activity = an_open_course(manager, entry, title="Curs inventat d'avaluació")
    theory = sessions.add_session(
        activity,
        by=manager,
        kind=Session.Kind.THEORY,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 10),
        instructors=[own.person],
    )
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
    student, mate = confirmed(activity), confirmed(activity, first="Company")
    states.advance_by_clock(now=at(2027, 6, 14, 12))  # tancada a inscripcions i en curs
    activity.refresh_from_db()
    return type(
        "Course",
        (),
        {
            "activity": activity,
            "entry": entry,
            "theory": theory,
            "practice": practice,
            "sea": sea,
            "own": own,
            "other": other,
            "student": student,
            "mate": mate,
        },
    )


def two_classes(teacher):
    return [
        {
            "kind": Session.Kind.POOL,
            "starts_at": at(2027, 6, 21, 18),
            "ends_at": at(2027, 6, 21, 20),
            "location": "Piscina inventada",
            "instructors": [teacher.person],
        },
        {
            "kind": Session.Kind.SEA,
            "starts_at": at(2027, 6, 23, 9),
            "ends_at": at(2027, 6, 23, 11),
            "instructors": [teacher.person],
        },
    ]


# --- T-M02-17: avaluar una pràctica (HU-M02-12) --------------------------------------------------


def test_the_instructor_assesses_each_student_of_the_own_practice(course):
    own = course.own

    mark = assessment.assess(
        course.practice,
        course.student,
        result=R.NEEDS_REINFORCEMENT,
        notes="  Li costa la flotabilitat (dada inventada).  ",
        by=own,
        today=DAY,
    )

    assert (mark.result, mark.notes) == (
        R.NEEDS_REINFORCEMENT,
        "Li costa la flotabilitat (dada inventada).",
    )
    assert mark.recorded_by == own
    rows = assessment.sheet(course.practice, viewer=own)
    assert [(r.name, r.result) for r in rows] == [
        ("Alumna Prova", R.NEEDS_REINFORCEMENT),
        ("Company Prova", None),
    ]
    # Corregir-la deixa el valor anterior al registre; repetir-la, no.
    assessment.assess(course.practice, course.student, result=R.ACHIEVED, by=own, today=DAY)
    assessment.assess(course.practice, course.student, result=R.ACHIEVED, by=own, today=DAY)
    entries = AuditEntry.objects.filter(action=assessment.ASSESSED).order_by("id")
    assert [(e.old_value, e.new_value) for e in entries] == [
        (None, "needs_reinforcement"),
        ("needs_reinforcement", "achieved"),
    ]
    assert PracticeAssessment.objects.count() == 1


def test_only_practice_sessions_of_the_own_scope_are_assessed(course, manager):
    own = course.own
    with pytest.raises(ValidationError, match="pràctiques"):
        assessment.assess(course.theory, course.student, result=R.ACHIEVED, by=own, today=DAY)
    with pytest.raises(Http404):  # la pràctica d'un altre instructor (CA-M02-16)
        assessment.assess(course.sea, course.student, result=R.ACHIEVED, by=own, today=LATER)
    with pytest.raises(Http404):
        assessment.sheet(course.sea, viewer=own)
    with pytest.raises(Http404):  # el responsable gestiona, però no avalua (RN-RP-04)
        assessment.assess(course.practice, course.student, result=R.ACHIEVED, by=manager, today=DAY)
    with pytest.raises(ValidationError, match="Encara no"):
        assessment.assess(
            course.practice,
            course.student,
            result=R.ACHIEVED,
            by=own,
            today=DAY - datetime.timedelta(1),
        )
    with pytest.raises(ValidationError):
        assessment.assess(course.practice, course.student, result="excel·lent", by=own, today=DAY)
    with pytest.raises(ValidationError, match="500"):
        assessment.assess(
            course.practice, course.student, result=R.ACHIEVED, notes="x" * 501, by=own, today=DAY
        )
    assert not PracticeAssessment.objects.exists()
    assert AuditEntry.objects.filter(action=permissions.OUT_OF_SCOPE).count() == 2
    assert list(assessment.practice_sessions(own)) == [course.practice]


def test_nobody_assesses_or_passes_the_own_enrolment(course, manager):
    """Conflicte d'interès (M02-4): un instructor que és alumne del curs no s'avalua ni es posa
    apte a si mateix. Es rebutja i queda al registre."""
    own = course.own
    Enrolment.objects.filter(pk=course.mate.pk).update(person=own.person)
    course.mate.refresh_from_db()

    with pytest.raises(ValidationError, match="pròpia"):
        assessment.assess(course.practice, course.mate, result=R.ACHIEVED, by=own, today=DAY)
    with pytest.raises(ValidationError, match="pròpia"):
        certificates.record_outcome(course.mate, result="pass", by=own)
    with pytest.raises(ValidationError, match="pròpia"):
        reinforcement.propose(course.mate, by=own, classes=1, reason=REASON)

    entries = AuditEntry.objects.filter(action=assessment.OWN_REJECTED)
    assert [e.details["what"] for e in entries.order_by("id")] == [
        "assessment",
        "outcome",
        "reinforcement",
    ]
    assert not PracticeAssessment.objects.exists() and not CourseOutcome.objects.exists()


def test_my_progress_shows_only_the_own_practices(course):
    own = course.own
    assessment.assess(
        course.practice,
        course.student,
        result=R.NOT_ACHIEVED,
        notes="Nota inventada",
        by=own,
        today=DAY,
    )
    assessment.assess(
        course.practice, course.mate, result=R.ACHIEVED, notes="D'un altre", by=own, today=DAY
    )

    mine = assessment.progress(course.student)

    assert [(row["session"], row["result"], row["notes"]) for row in mine] == [
        (course.practice, R.NOT_ACHIEVED, "Nota inventada"),
        (course.sea, None, ""),
    ]
    assert "D'un altre" not in str(mine)


# --- T-M02-18: classes de reforç (CA-M02-18) -----------------------------------------------------


def test_ca_m02_18_two_reinforcement_classes_only_for_that_student(course, manager):
    own = course.own
    group_before = list(
        Session.objects.filter(activity=course.activity).values_list("pk", "starts_at", "ends_at")
    )
    OutgoingEmail.objects.all().delete()

    proposal = reinforcement.propose(course.student, by=own, classes=2, reason=REASON)
    assert (proposal.status, proposal.classes, proposal.proposed_by) == ("proposed", 2, own)
    with pytest.raises(ValidationError, match="ja té una proposta"):
        reinforcement.propose(course.student, by=own, classes=1, reason=REASON)
    with pytest.raises(ValidationError, match="2 classes"):
        reinforcement.confirm(proposal, by=manager, sessions_data=two_classes(own)[:1])

    done = reinforcement.confirm(proposal, by=manager, sessions_data=two_classes(own))

    extra = Session.objects.filter(reinforcement_for=course.student)
    assert extra.count() == 2 and all(
        s.is_practice and s.activity == course.activity for s in extra
    )
    assert (
        list(
            Session.objects.filter(activity=course.activity, reinforcement_for=None).values_list(
                "pk", "starts_at", "ends_at"
            )
        )
        == group_before
    )  # l'horari del grup no canvia
    assert (done.status, done.price_cents, done.decided_by) == ("confirmed", 3000, manager)
    charge = done.charge
    assert (charge.kind, charge.amount_cents, charge.status) == ("enrolment", 3000, "pending")
    assert (charge.activity, charge.department) == (course.activity, course.activity.department)
    assert charge.person == course.student.person and "Reforç" in charge.concept
    mail = OutgoingEmail.objects.get(template=notifications.REINFORCEMENT)
    assert "30,00" in mail.body_text and "21/06/2027" in mail.body_text
    # Només per a aquell alumne: el company no les té, ni al progrés ni a l'horari.
    assert set(assessment.own_sessions(course.student)) - set(
        assessment.own_sessions(course.mate)
    ) == set(extra)
    assert [r.enrolment_id for r in assessment.sheet(extra[0], viewer=own)] == [course.student.pk]
    with pytest.raises(Http404):
        assessment.assess(
            extra[0], course.mate, result=R.ACHIEVED, by=own, today=datetime.date(2027, 6, 21)
        )
    # El càrrec de reforç pagat no toca la inscripció (ja confirmada) ni en crea cap de nova.
    pay(charge)
    assert waitlist.activity_charges.on_charge_paid({"charge_id": charge.pk}) is None
    assert list(reinforcement.unpaid_charges(course.activity)) == []


def test_reinforcement_needs_a_price_on_the_catalogue_and_zero_means_no_charge(course, manager):
    own = course.own
    TrainingCatalogueEntry.objects.filter(pk=course.entry.pk).update(reinforcement_price_cents=None)
    proposal = reinforcement.propose(course.student, by=own, classes=1, reason=REASON)
    with pytest.raises(ValidationError, match="preu de reforç"):
        reinforcement.confirm(proposal, by=manager, sessions_data=two_classes(own)[:1])
    assert not Session.objects.filter(reinforcement_for=course.student).exists()

    TrainingCatalogueEntry.objects.filter(pk=course.entry.pk).update(reinforcement_price_cents=0)
    done = reinforcement.confirm(proposal, by=manager, sessions_data=two_classes(own)[:1])
    assert done.status == "confirmed" and done.charge is None and done.price_cents == 0


def test_a_proposal_can_be_rejected_with_a_reason(course, manager):
    proposal = reinforcement.propose(course.student, by=course.own, classes=1, reason=REASON)
    with pytest.raises(ValidationError, match="motiu"):
        reinforcement.reject(proposal, by=manager, reason=" ")
    done = reinforcement.reject(proposal, by=manager, reason=REASON)
    assert (done.status, done.decision_reason, done.decided_by) == ("rejected", REASON, manager)
    with pytest.raises(ValidationError, match="resolta"):
        reinforcement.confirm(proposal, by=manager, sessions_data=two_classes(course.own)[:1])
    assert not Charge.objects.filter(concept__startswith="Reforç").exists()
    # Un cop resolta, se'n pot proposar una altra.
    assert reinforcement.propose(course.student, by=course.own, classes=1, reason=REASON)


def test_who_proposes_and_who_decides_reinforcement(course, manager, make_admin):  # noqa: F811
    with pytest.raises(Http404):  # un instructor que no fa classe en aquest curs
        reinforcement.propose(course.student, by=make_admin("instructor"), classes=1, reason=REASON)
    with pytest.raises(Http404):  # el responsable no proposa (AC10b és de qui fa classe)
        reinforcement.propose(course.student, by=manager, classes=1, reason=REASON)
    for classes, reason in ((0, REASON), (11, REASON), (1, " "), (True, REASON)):
        with pytest.raises(ValidationError):
            reinforcement.propose(course.student, by=course.own, classes=classes, reason=reason)
    proposal = reinforcement.propose(course.student, by=course.other, classes=1, reason=REASON)
    for role in ("instructor", "treasurer", "secretary", "board"):
        with pytest.raises(Http404):
            reinforcement.confirm(
                proposal, by=make_admin(role), sessions_data=two_classes(course.own)[:1]
            )
        with pytest.raises(Http404):
            reinforcement.reject(proposal, by=make_admin(role), reason=REASON)
    for role in ("president", "administrator"):
        assert permissions.can(make_admin(role), permissions.REINFORCEMENT_DECIDE)
    assert list(reinforcement.open_proposals()) == [proposal]


def test_rn_m02_14_a_course_can_be_done_with_a_student_in_reinforcement(course, manager):
    proposal = reinforcement.propose(course.student, by=course.own, classes=1, reason=REASON)
    assert states.last_day(course.activity) == datetime.date(2027, 6, 15)

    states.mark_done(course.activity, by=manager, now=at(2027, 6, 16, 10))
    reinforcement.confirm(proposal, by=manager, sessions_data=two_classes(course.own)[:1])

    course.activity.refresh_from_db()
    assert course.activity.status == Activity.Status.DONE
    assert Session.objects.filter(reinforcement_for=course.student).count() == 1
    # Les classes de reforç no mouen l'últim dia del grup, ni es copien en duplicar (RN-M02-21).
    assert states.last_day(course.activity) == datetime.date(2027, 6, 15)
    copy = duplicate.duplicate(
        course.activity, datetime.date(2028, 6, 14), by=manager, today=datetime.date(2027, 7, 1)
    )
    assert (
        copy.sessions.count() == 3
        and not copy.sessions.filter(reinforcement_for__isnull=False).exists()
    )


def test_reinforcement_is_only_for_courses(manager, make_admin):  # noqa: F811
    outing = an_open_outing(manager)
    row = confirmed(outing)
    with pytest.raises(Http404):  # una sortida no té instructors
        reinforcement.propose(row, by=make_admin("instructor"), classes=1, reason=REASON)


# --- T-M02-19: apte, certificat i titulació del club (CA-M02-19 i CA-M02-33) ---------------------


def test_ca_m02_19_no_certificate_without_a_pass_and_a_unique_number_with_it(course, manager):
    own = course.own
    level = catalogue.create_level(by=manager, name="Nivell inventat B1", rank=10)

    with pytest.raises(ValidationError, match="apte"):
        certificates.issue(course.student, by=manager, today=LATER)
    with pytest.raises(ValidationError, match="motiu"):
        certificates.record_outcome(course.student, result="fail", by=own)
    certificates.record_outcome(course.student, result="fail", by=own, reason=REASON)
    with pytest.raises(ValidationError, match="apte"):
        certificates.issue(course.student, by=manager, today=LATER)
    assert certificates.certificate(course.student) is None

    certificates.record_outcome(course.student, result="pass", by=own)
    certificates.record_outcome(course.mate, result="pass", by=own)
    first = certificates.issue(course.student, by=manager, today=LATER)
    second = certificates.issue(course.mate, by=manager, today=LATER)
    again = certificates.issue(course.student, by=manager, today=LATER)  # no en fa un altre

    assert (first.certificate_number, second.certificate_number) == ("C-2027-0001", "C-2027-0002")
    assert again.certificate_number == "C-2027-0001"
    assert first.certificate_issued_by == manager
    data = certificates.certificate(course.student)
    assert data["number"] == "C-2027-0001" and data["name"] == "Alumna Prova"
    assert data["grants"] == level.name and data["issuer"] == "C.R.I.S."
    # Un cop emès, el resultat ja no es canvia.
    with pytest.raises(ValidationError, match="ja s'ha emès"):
        certificates.record_outcome(course.student, result="fail", by=own, reason=REASON)
    assert OutgoingEmail.objects.filter(template=notifications.CERTIFICATE).count() == 2
    with pytest.raises(IntegrityError), transaction.atomic():
        CourseOutcome.objects.filter(pk=second.pk).update(certificate_number="C-2027-0001")


def test_ca_m02_33_the_certificate_creates_the_club_certification(course, manager):
    level = catalogue.create_level(by=manager, name="Nivell inventat B1", rank=10)
    certificates.record_outcome(course.student, result="pass", by=course.own)

    outcome = certificates.issue(course.student, by=manager, today=LATER)

    held = DiverCertification.objects.get(person=course.student.person)
    assert (held.issuer, held.source, held.level) == ("C.R.I.S.", "club_course", level)
    assert held.instructor == course.own.person
    assert held.certificate_number == outcome.certificate_number == "C-2027-0001"
    assert (held.course_outcome, held.issued_on) == (outcome, LATER)
    # Compta en mode de bloqueig (RN-M02-30).
    demanding = an_open_outing(manager, min_level=level, requirements_mode="block")
    assert requirements.check(demanding, course.student.person).allowed


def test_the_level_must_be_chosen_when_the_catalogue_text_matches_none(course, manager):
    certificates.record_outcome(course.student, result="pass", by=course.own)
    with pytest.raises(ValidationError, match="nivell"):
        certificates.issue(course.student, by=manager, today=LATER)
    other = catalogue.create_level(by=manager, name="Un altre nivell inventat", rank=20)
    outcome = certificates.issue(course.student, by=manager, level=other, today=LATER)
    assert DiverCertification.objects.get(course_outcome=outcome).level == other


def test_a_speciality_course_gives_that_speciality(manager, make_admin):  # noqa: F811
    own = make_admin("instructor")
    entry = an_entry(
        manager, kind=TrainingCatalogueEntry.Kind.SPECIALITY, name="Especialitat inventada"
    )
    activity = an_open_course(manager, entry)
    sessions.add_session(
        activity,
        by=manager,
        kind=Session.Kind.SEA,
        starts_at=at(2027, 6, 14, 9),
        ends_at=at(2027, 6, 14, 12),
        is_practice=True,
        instructors=[own.person],
    )
    row = confirmed(activity)
    states.advance_by_clock(now=at(2027, 6, 14, 12))
    certificates.record_outcome(row, result="pass", by=own)

    outcome = certificates.issue(row, by=manager, today=LATER)

    held = DiverCertification.objects.get(course_outcome=outcome)
    assert (held.speciality, held.level) == (entry, None)


def test_who_records_the_outcome_and_who_issues_the_certificate(course, manager, make_admin):  # noqa: F811
    with pytest.raises(Http404):  # el responsable no posa apte (AC12 és de qui fa classe)
        certificates.record_outcome(course.student, result="pass", by=manager)
    with pytest.raises(Http404):
        certificates.record_outcome(course.student, result="pass", by=make_admin("instructor"))
    certificates.record_outcome(course.student, result="pass", by=course.other)
    catalogue.create_level(by=manager, name="Nivell inventat B1", rank=10)
    for role in ("instructor", "treasurer", "secretary", "board"):
        with pytest.raises(Http404):
            certificates.issue(course.student, by=make_admin(role), today=LATER)
    assert certificates.issue(course.student, by=make_admin("president"), today=LATER)
    outing = an_open_outing(manager)
    with pytest.raises(ValidationError, match="cursos"):
        certificates.issue(confirmed(outing), by=manager, today=LATER)


def test_no_field_of_these_models_is_about_health():
    """CA-M02-25."""
    for model in (PracticeAssessment, ReinforcementRequest, CourseOutcome):
        names = {f.name for f in model._meta.get_fields()}
        assert not {n for n in names if "health" in n or "medical" in n or "salut" in n}, model


# --- RGPD (L-M02-07) ------------------------------------------------------------------------------


def test_the_export_and_the_erasure_cover_assessments_reinforcement_and_outcomes(course, manager):
    from apps.activities import privacy
    from apps.core.models import Person

    assessment.assess(
        course.practice,
        course.student,
        result=R.NOT_ACHIEVED,
        notes="Nota inventada",
        by=course.own,
        today=DAY,
    )
    reinforcement.propose(course.student, by=course.own, classes=1, reason=REASON)
    certificates.record_outcome(course.student, result="fail", by=course.own, reason=REASON)
    person = course.student.person

    data = privacy.export_personal_data(person)
    assert data["avaluacions"][0]["observacio"] == "Nota inventada"
    assert data["classes_de_reforc"][0]["motiu"] == REASON
    assert data["resultats_de_cursos"][0]["resultat"] == "No apte"
    assert "Company" not in str(data)

    Person.objects.filter(pk=person.pk).update(status="anonymised", anonymous_ref="anon-prova-9")
    person.refresh_from_db()
    privacy.anonymise(person, by=manager)

    assert PracticeAssessment.objects.get(enrolment=course.student).notes == ""
    assert PracticeAssessment.objects.get(enrolment=course.student).result == R.NOT_ACHIEVED
    assert REASON not in ReinforcementRequest.objects.get().reason
    assert REASON not in CourseOutcome.objects.get().reason
