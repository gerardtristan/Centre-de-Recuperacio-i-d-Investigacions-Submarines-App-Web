"""ENC-180 (b) (decisió 140; RN-M09-06 i RN-M03-25): el marge «si s'omple» (P-1364), els dies de
pràctica d'un curs (P-1366), el més alt entre el demanat i l'assignat (P-1368) i una activitat feta
(P-1369). Cada prova porta l'exemple amb xifres. Només dades inventades."""

import datetime

import pytest
from django.db.models import Sum
from django.utils import timezone

from apps.activities.models import Activity, Enrolment, Session
from apps.activities.tests.helpers import a_course, a_place
from apps.activities.tests.test_attendance import a_session, enrolled, opened
from apps.core import business_settings
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.dashboard import panels
from apps.equipment import assignments, costs, handover, inventory, need_changes
from apps.equipment.models import (
    ActivityTypicalEquipment,
    EquipmentAssignment,
    EquipmentNeed,
    PlaceUsualCentre,
)
from apps.margins import alerts, calc, reports
from apps.margins import services as margins
from apps.margins.models import LowMarginAlert, NoEnrolmentsAlert
from apps.margins.tests.test_real_margin import spend

from .test_assignments import JUNE, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_cost_previst_enc149 import (  # noqa: F401 (fixtures)
    activity,
    centre,
    club_jacket,
    found,
    line,
    says,
    three,
    usage,
)

pytestmark = pytest.mark.django_db
S = Activity.Status


def day(number):
    return JUNE + datetime.timedelta(days=number)


# --- P-1364: sense ningú inscrit, el marge si s'omple ---------------------------------------------


def test_nobody_enrolled_the_margin_if_it_fills_up(activity, make_admin):  # noqa: F811
    """10 places a 45,00 € de soci (el de no soci, 60,00 €, no compta) = 450,00 €; material 320,00 €
    → 130,00 €. Amb una embarcació prevista de 100,00 € → 30,00 €."""
    margin = margins.activity_margin(activity)
    assert (margin.income_enrolments_cents, margin.margin_cents) == (45000, 45000 - 32000)
    assert (margin.breakdown["places_if_full"], margin.participants) == (10, 0)
    assert margin.per_participant_cents is None
    spend(make_admin("treasurer"), "Embarcació", 10000, activity)
    assert margins.activity_margin(activity).margin_cents == 3000


def test_with_one_live_enrolment_it_is_no_longer_hypothetical(activity):  # noqa: F811
    for status in ("waitlisted", "offered", "expired"):
        enrolled(activity, status, status)
    assert margins.activity_margin(activity).income_enrolments_cents == 45000  # encara ningú
    enrolled(activity, "Pendent", Enrolment.Status.PENDING_PAYMENT)
    margin = margins.activity_margin(activity)
    assert (margin.income_enrolments_cents, margin.breakdown["places_if_full"]) == (4500, 0)


def test_the_material_of_nobody_is_not_a_cost_when_enrolment_closes(activity, make_admin):  # noqa: F811
    """P-1354 B: els 320,00 € de material són «si s'omple»; si no ve ningú, no es gasten. Una
    despesa o un cost previst, sí."""
    assert margins.activity_margin(activity).breakdown["material"].total_cents == 32000
    assert margins.cost_with_nobody(activity) == 0
    alerts.on_registration_closed(None, activity=activity)
    assert not NoEnrolmentsAlert.objects.exists()
    spend(make_admin("treasurer"), "Embarcació", 10000, activity)
    assert margins.cost_with_nobody(activity) == 10000
    alerts.on_registration_closed(None, activity=activity)
    assert NoEnrolmentsAlert.objects.get().cost_cents == 10000


@pytest.mark.parametrize("status", [S.DONE, S.CANCELLED])
def test_a_finished_or_cancelled_activity_never_fills_up(activity, status):  # noqa: F811
    margin = margins.activity_margin(opened(activity, status))
    assert (margin.income_enrolments_cents, margin.margin_cents) == (0, 0)
    assert margin.breakdown["places_if_full"] == 0


def test_no_income_is_made_up(activity):  # noqa: F811
    """Sense preu, cap ingrés i el cost hi és igualment. Un tipus sense inscripció no s'omple mai,
    encara que tingui places desades d'abans."""
    kind_of = activity.outing_type
    kind_of.has_price = False
    kind_of.save()
    free = Activity.objects.get(pk=activity.pk)
    margin = margins.activity_margin(free)
    assert (margin.income_enrolments_cents, margin.margin_cents) == (0, -32000)
    kind_of.has_price, kind_of.has_enrolment = True, False
    kind_of.save()
    closed = Activity.objects.get(pk=activity.pk)
    margin = margins.activity_margin(closed)
    assert (margin.margin_cents, margin.breakdown["places_if_full"]) == (0, 0)


def test_without_required_material_the_income_still_counts(activity):  # noqa: F811
    ActivityTypicalEquipment.objects.filter(activity=activity).delete()
    margin = margins.activity_margin(activity)
    assert (margin.margin_cents, margin.breakdown["places_if_full"]) == (45000, 10)
    assert margin.breakdown["material"].places == 0  # no diu res d'un material que no hi ha


def test_no_total_adds_up_what_is_only_a_guess(activity):  # noqa: F811
    """Els informes i el tauler sumen marges congelats: una activitat oberta i buida no hi és. El
    marge real tampoc no en sap res."""
    assert margins.activity_margin(activity).margin_cents == 13000
    real = margins.activity_margin(activity, calc.REAL)
    assert (real.income_enrolments_cents, real.margin_cents) == (0, 0)
    assert "places_if_full" not in real.breakdown  # el que es congela, com sempre
    report = reports.department_report(activity.department, JUNE, day(30))
    assert (dict(report.activity_margins_cents), report.total_cents) == ({}, 0)
    assert panels.panel("economic", JUNE, day(30))["activity_margin"].value == 0


def test_the_low_margin_alert_says_it_is_only_if_it_fills_up(activity, make_admin):  # noqa: F811
    """13000 previstos: amb el llindar a 0 no s'avisa. Amb 140,00 € més de costos, −10,00 € encara
    que s'ompli: s'avisa, i es diu."""
    treasurer = make_admin("treasurer")
    assert business_settings.get(alerts.THRESHOLD) == 0
    assert not alerts.check_forecast(activity)
    spend(treasurer, "Embarcació", 14000, activity)
    assert alerts.check_forecast(activity)
    assert LowMarginAlert.objects.get().margin_cents == -1000
    texts = [notice.text for notice in alerts.notices.for_account(treasurer)]
    assert len(texts) == 1 and "és de -10,00\xa0€ si s'omple i el llindar" in texts[0]


# --- Cursos ---------------------------------------------------------------------------------------


@pytest.fixture
def course(manager):  # noqa: F811
    """Un curs de deu dies de calendari, encara sense cap sessió. Obligatori, un jaquet que costa
    5,00 € d'ús per dia; i un alumne que el necessita."""
    course = opened(a_course(manager, starts_on=JUNE, ends_on=day(9)), S.OPEN)
    ActivityTypicalEquipment.objects.filter(activity=course).delete()
    line(course, "Jaquet")
    usage("Jaquet", 500)
    course.student = enrolled(course)
    says(course.student, Jaquet="need")
    return course


@pytest.fixture
def practices(course, manager):  # noqa: F811
    """Tres pràctiques en dies diferents: el jaquet demanat per a tot el curs són 15,00 €."""
    rows = [a_session(manager, course, day(n)) for n in (1, 3, 5)]
    Session.objects.filter(activity=course).update(is_practice=True)
    return rows


def lend(course, session, keeper, name="Jaquet"):  # noqa: F811
    item = inventory.create_item(equipment_type=kind(name), by=keeper, size="M")
    return assignments.assign_club(course.student, item, by=keeper, session=session)


# P-1366


def test_only_the_days_with_a_practice_count(course, manager):  # noqa: F811
    """Sense cap pràctica, els 10 dies del calendari (50,00 €). Amb pràctiques el dia 1 (dues) i el
    dia 3, són 2 dies: 10,00 €."""
    a_session(manager, course, day(0))  # teoria: no és una pràctica
    assert (costs.days_of_use(course), found(course)) == (10, (5000, 0))
    twice = [a_session(manager, course, day(1)), a_session(manager, course, day(1))]
    others = [a_session(manager, course, day(n)) for n in (3, 5, 6)]
    Session.objects.filter(pk__in=[s.pk for s in twice + others]).update(is_practice=True)
    Session.objects.filter(pk=others[1].pk).update(cancelled=True, cancellation_reason="Vent")
    Session.objects.filter(pk=others[2].pk).update(reinforcement_for=course.student)
    assert (costs.days_of_use(course), found(course)) == (2, (1000, 0))
    Session.objects.update(cancelled=True, cancellation_reason="Vent")
    assert found(course) == (5000, 0)  # cap pràctica viva: els del calendari


def test_the_day_is_the_local_one(course, manager):  # noqa: F811
    """Les 23.30 i les 0.30 d'aquí són el mateix dia en UTC, i són dos dies de material."""
    late = timezone.make_aware(datetime.datetime.combine(day(1), datetime.time(23, 30)))
    for start in (late, late + datetime.timedelta(hours=1)):
        session = a_session(manager, course, day(1))
        Session.objects.filter(pk=session.pk).update(
            starts_at=start, ends_at=start + datetime.timedelta(minutes=20), is_practice=True
        )
    assert costs.days_of_use(course) == 2


def test_the_empty_course_also_counts_the_practice_days(course, practices):
    """12 places × 3 dies × 5,00 € = 180,00 €."""
    Enrolment.objects.filter(pk=course.student.pk).update(status="expired")
    places = course.max_places
    assert found(course) == (places * 1500, 0)
    margin = margins.activity_margin(course)
    assert margin.margin_cents == places * (course.price_member_cents - 1500)


def test_an_outing_and_a_real_assignment_keep_their_days(course, practices, keeper, manager):  # noqa: F811
    """RN-M03-08 no canvia: la peça assignada per a tot el curs surt els 10 dies."""
    assert costs.days_of_use(outing(manager, days=2)) == 2
    whole = lend(course, None, keeper)
    assert whole.cost_cents == 5000
    assert lend(course, practices[0], keeper).cost_cents == 500


# P-1368


def test_the_highest_of_what_was_asked_and_what_is_assigned(course, practices, keeper):  # noqa: F811
    """Demanat, 15,00 €. S'assigna una sessió (5,00 €) i una altra (10,00 €): continua en 15,00 €.
    Amb un segon jaquet a les mateixes dues sessions, 20,00 € assignats: ara mana l'assignat."""
    assert found(course) == (1500, 0)
    for session in practices[:2]:
        lend(course, session, keeper)
        assert found(course) == (1500, 0)
    for session in practices[:2]:
        lend(course, session, keeper)
    assert found(course) == (2000, 0)


def test_what_was_not_asked_counts_as_assigned(course, practices, keeper):  # noqa: F811
    """Va dir que el portava, i se li'n deixa un per a una sessió: 5,00 €."""
    EquipmentNeed.objects.update(brings_own=True)
    assert found(course) == (0, 0)
    lend(course, practices[0], keeper)
    assert found(course) == (500, 0)


def test_not_used_or_cancelled_the_rest_is_still_needed(course, practices, keeper):  # noqa: F811
    first = lend(course, practices[0], keeper)
    handover.mark_not_used(first, by=keeper)
    assert found(course) == (1500, 0)
    second = lend(course, practices[1], keeper)
    EquipmentAssignment.objects.filter(pk=second.pk).update(status="cancelled")
    assert found(course) == (1500, 0)


def test_who_brings_their_own_needs_none(course, practices, keeper):  # noqa: F811
    """En una sessió porta el seu: zero. Si en una altra se li'n deixa un, només aquell."""
    assignments.assign_own(course.student, kind("Jaquet"), by=keeper, session=practices[0])
    assert found(course) == (0, 0)
    lend(course, practices[1], keeper)
    assert found(course) == (500, 0)


def test_assigned_for_the_whole_course_is_as_in_an_outing(course, practices, keeper):  # noqa: F811
    """Dos jaquets per persona, 30,00 € demanats. Un, assignat per a tot el curs (10 dies, 50,00 €),
    treu la seva unitat; l'altra, demanada (15,00 €) o assignada per a una sessió (5,00 €), compta
    pel més alt. En total, 65,00 €."""
    ActivityTypicalEquipment.objects.filter(activity=course).update(quantity_per_participant=2)
    assert found(course) == (3000, 0)
    lend(course, None, keeper)
    assert found(course) == (5000 + 1500, 0)
    lend(course, practices[0], keeper)
    assert found(course) == (5000 + 1500, 0)
    lend(course, None, keeper)  # la segona unitat, també per a tot el curs
    assert found(course) == (5000 + 5000 + 500, 0)


@pytest.fixture
def rented(course, centre, manager, keeper):  # noqa: F811
    """El mateix curs, on el jaquet és del centre: 25,00 €."""
    place = a_place(manager, prices=None)
    PlaceUsualCentre.objects.create(place=place, centre=centre, changed_by=keeper)
    Activity.objects.filter(pk=course.pk).update(place=place)
    course.refresh_from_db()
    return course


def test_the_invoice_takes_out_the_rental_and_keeps_the_club_piece(
    rented, practices, keeper, make_admin  # noqa: F811
):  # fmt: skip
    """RN-M03-10. Demanat, 25,00 € de lloguer; assignat, un jaquet del club (5,00 €). Són 25,00 €:
    els 5,00 € del club i 20,00 € de lloguer. Amb la factura (30,00 €), els 5,00 € i la factura."""
    student = rented.student
    lend(rented, practices[0], keeper)
    assert found(rented) == (500, 2000)
    spend(make_admin("treasurer"), "Lloguer", 3000, rented)
    margin = margins.activity_margin(rented)
    assert (margin.material_cost_cents, margin.breakdown["rental"]["cents"]) == (500, 3000)
    assert margin.margin_cents == student.price_cents - 500 - 3000


def test_a_rented_session_is_not_paid_twice_with_the_invoice(
    course, practices, keeper, centre, make_admin  # noqa: F811
):  # fmt: skip
    """Demanat, 15,00 € del club; assignat, un lloguer de 10,00 €. Són 15,00 €: 10,00 € de lloguer
    i els 5,00 € que falten, del club. Amb la factura del centre, el lloguer hi és un sol cop."""
    row = assignments.assign_rented(
        course.student, kind("Jaquet"), centre, by=keeper, session=practices[0]
    )
    EquipmentAssignment.objects.filter(pk=row.pk).update(cost_cents=1000)
    assert found(course) == (500, 1000)
    spend(make_admin("treasurer"), "Lloguer", 1100, course)
    margin = margins.activity_margin(course)
    assert (margin.material_cost_cents, margin.breakdown["rental"]["cents"]) == (500, 1100)


def test_who_left_only_leaves_what_was_assigned(course, practices, keeper):  # noqa: F811
    lend(course, practices[0], keeper)
    Enrolment.objects.filter(pk=course.student.pk).update(
        status="cancelled", cancelled_reason="Marxa (inventat)"
    )
    says(enrolled(course, "Queda"), Jaquet="own")
    assert found(course) == (500, 0)


# P-1369


def test_once_done_only_what_was_assigned_counts(activity, three, keeper):  # noqa: F811
    """Abans, 38,00 € (exemple del pla: 13,00 € del club i 25,00 € de lloguer). Un cop feta, només
    el jaquet assignat a l'A: 5,00 €. I ningú no «falta per respondre»."""
    club_jacket(three[0], keeper)
    enrolled(activity, "Sense resposta")
    assert costs.forecast_material_cost(activity).unanswered == 1
    got = costs.forecast_material_cost(opened(activity, S.DONE))
    assert (got.club_cents, got.rental_cents) == (500, 0)
    assert (got.unanswered, got.missing) == (0, ())
    income = activity.enrolments.aggregate(cents=Sum("price_cents"))["cents"]
    assert margins.activity_margin(activity).margin_cents == income - 500


def test_a_done_course_counts_its_sessions_and_nothing_else(course, practices, keeper):  # noqa: F811
    lend(course, practices[0], keeper)
    assert found(opened(course, S.IN_PROGRESS)) == (1500, 0)
    assert found(opened(course, S.DONE)) == (500, 0)


# --- P-1358: qui ja en té prou --------------------------------------------------------------------


def test_who_needs_nothing_else_costs_only_what_they_have(activity, keeper):  # noqa: F811
    """En calen dos jaquets i en té un del club (5,00 €): el que falta, 25,00 € al centre. Si algú
    marca «No li cal res més», queden els 5,00 €."""
    ActivityTypicalEquipment.objects.filter(
        activity=activity, equipment_type=kind("Jaquet")
    ).update(quantity_per_participant=2)
    who = enrolled(activity, "Ana")
    says(who, Jaquet="need", Ampolla="own")
    club_jacket(who, keeper)
    assert found(activity) == (500, 2500)
    need_changes.mark_enough(who, kind("Jaquet"), True, by=keeper)
    assert found(activity) == (500, 0)
