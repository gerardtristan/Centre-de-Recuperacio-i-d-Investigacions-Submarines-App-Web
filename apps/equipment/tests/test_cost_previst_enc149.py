"""ENC-149 (decisions 134 i 138; RN-M09-06): el cost de material previst d'una activitat surt sol de
la llista, del que cadascú diu que necessita i del que té assignat, i el marge previst el fa servir.
Les xifres són les de l'exemple de M09-7 del pla. Només dades inventades."""

import pytest
from django.db import connection
from django.template.loader import render_to_string
from django.test.utils import CaptureQueriesContext

from apps.activities.models import Activity, Enrolment
from apps.activities.tests.test_attendance import enrolled, opened
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, costs, handover, inventory
from apps.equipment.models import (
    ActivityTypicalEquipment,
    CentreRate,
    DiveCentre,
    EquipmentAssignment,
    EquipmentNeed,
    EquipmentType,
    PlaceUsualCentre,
    UsageRate,
)
from apps.margins import calc
from apps.margins import services as margins
from apps.margins.tests.test_real_margin import spend

from .test_assignments import JUNE, keeper, kind, manager, outing  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S = Enrolment.Status


def usage(name, cents):
    return UsageRate.objects.create(
        equipment_type=kind(name), cost_per_day_cents=cents, valid_from=JUNE
    )


def line(activity, name, quantity=1, *, required=True):
    return ActivityTypicalEquipment.objects.create(
        activity=activity, equipment_type=kind(name), quantity_per_participant=quantity,
        is_required=required,
    )  # fmt: skip


def says(who, **needs):
    """`Jaquet="need"` o `Jaquet="own"`."""
    for name, answer in needs.items():
        EquipmentNeed.objects.create(
            enrolment=who, equipment_type=kind(name), brings_own=answer == "own"
        )


def found(activity):
    got = costs.forecast_material_cost(activity)
    return got.club_cents, got.rental_cents


@pytest.fixture
def centre(keeper):  # noqa: F811
    centre = DiveCentre.objects.create(name="Centre inventat")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=kind("Jaquet"), cost_cents=2500,
        member_price_cents=3000, valid_from=JUNE, created_by=keeper,
    )  # fmt: skip
    return centre


@pytest.fixture
def activity(manager, keeper, centre):  # noqa: F811
    """10 places, un dia. Obligatoris, un jaquet (tarifa del centre, 25,00 €) i dues ampolles (3,50
    € d'ús); opcional, una llanterna (1,00 € d'ús)."""
    activity = outing(manager, days=1)
    Activity.objects.filter(pk=activity.pk).update(max_places=10)
    activity.refresh_from_db()
    ActivityTypicalEquipment.objects.filter(activity=activity).delete()
    PlaceUsualCentre.objects.create(place=activity.place, centre=centre, changed_by=keeper)
    line(activity, "Jaquet")
    line(activity, "Ampolla", 2)
    line(activity, "Llanterna", required=False)
    for name, cents in (("Jaquet", 500), ("Ampolla", 350), ("Llanterna", 100)):
        usage(name, cents)
    return activity


@pytest.fixture
def three(activity):
    """A ho necessita tot; B porta el seu; C necessita el jaquet i vol una llanterna."""
    a, b, c = (enrolled(activity, name) for name in "ABC")
    says(a, Jaquet="need", Ampolla="need")
    says(b, Jaquet="own", Ampolla="own")
    says(c, Jaquet="need", Ampolla="own", Llanterna="need")
    return a, b, c


def club_jacket(who, keeper):  # noqa: F811
    item = inventory.create_item(equipment_type=kind("Jaquet"), by=keeper, size="M")
    return assignments.assign_club(who, item, by=keeper)


# --- L'exemple del pla (criteri 1) ----------------------------------------------------------------


def test_nobody_enrolled_the_required_lines_for_every_place(activity):
    got = costs.forecast_material_cost(activity)
    assert (got.club_cents, got.rental_cents, got.total_cents) == (7000, 25000, 32000)
    assert (got.places, got.unanswered, got.missing) == (10, 0, ())
    margin = margins.activity_margin(activity)  # P-1364: si s'omple, a 45,00 € per plaça
    assert (margin.income_enrolments_cents, margin.margin_cents) == (45000, 13000)


def test_what_each_one_needs(activity, three):
    got = costs.forecast_material_cost(activity)
    assert (got.club_cents, got.rental_cents) == (800, 5000)  # A: 2500 + 700; C: 2500 + 100
    assert (got.places, got.unanswered) == (0, 0)
    margin = margins.activity_margin(activity)
    assert margin.material_cost_cents == 800
    assert margin.breakdown["rental"] == {"source": "estimated", "cents": 5000}
    assert margin.margin_cents == 3 * 4500 - 5800 == 7700


def test_from_needed_to_assigned_it_is_counted_once(activity, three, keeper):  # noqa: F811
    """Criteri 2: el jaquet de l'A passa de demanat (25,00 €) a assignat del club (5,00 €)."""
    row = club_jacket(three[0], keeper)
    assert found(activity) == (1300, 2500)
    handover.give_back(handover.deliver(row, by=keeper), by=keeper)
    assert found(activity) == (1300, 2500)  # lliurat o retornat, costa el mateix


def test_the_invoice_of_the_centre_replaces_every_estimated_rental(
    activity, three, keeper, make_admin  # noqa: F811
):  # fmt: skip
    """RN-M03-10: tampoc no compta el lloguer només demanat."""
    club_jacket(three[0], keeper)
    spend(make_admin("treasurer"), "Lloguer", 4800, activity)
    margin = margins.activity_margin(activity)
    assert margin.breakdown["rental"] == {
        "source": "invoiced", "cents": 4800, "deviation_cents": 2300,
    }  # fmt: skip
    assert (margin.material_cost_cents, margin.margin_cents) == (1300, 13500 - 1300 - 4800)


# --- Una sola font per a cada unitat --------------------------------------------------------------


def test_an_optional_line_counts_only_for_who_wants_it(activity):
    """Criteri 3."""
    who = enrolled(activity)
    says(who, Jaquet="own", Ampolla="own")
    got = costs.forecast_material_cost(activity)
    assert (got.total_cents, got.unanswered) == (0, 0)  # no dir res d'un opcional no és una falta
    says(who, Llanterna="need")
    assert found(activity) == (100, 0)


def test_a_required_line_without_answer_counts_and_is_said(activity):
    """P-1365, opció per defecte: com si el necessités. No és a la regla del pla."""
    enrolled(activity)
    got = costs.forecast_material_cost(activity)
    assert (got.club_cents, got.rental_cents, got.unanswered) == (700, 2500, 1)


def test_the_units_not_assigned_yet_still_count(activity, keeper):  # noqa: F811
    """En vol dues: la segona no desapareix quan s'assigna la primera, ni cap no compta dos cops."""
    ActivityTypicalEquipment.objects.filter(equipment_type=kind("Llanterna")).update(
        quantity_per_participant=2
    )
    who, rows = enrolled(activity), []
    says(who, Jaquet="own", Ampolla="own", Llanterna="need")
    assert found(activity) == (200, 0)
    for _i in range(2):
        item = inventory.create_item(equipment_type=kind("Llanterna"), by=keeper)
        rows.append(assignments.assign_club(who, item, by=keeper))
        assert found(activity) == (200, 0)
    handover.mark_not_used(rows[0], by=keeper)
    assert found(activity) == (100, 0)


def test_what_is_assigned_wins_over_what_was_said(activity, keeper, centre):  # noqa: F811
    a, b = enrolled(activity, "A"), enrolled(activity, "B")
    says(a, Jaquet="need", Ampolla="own")
    says(b, Jaquet="own", Ampolla="own")
    own = assignments.assign_own(a, kind("Jaquet"), by=keeper)
    assert found(activity) == (0, 0)  # al final porta el seu
    assignments.assign_rented(b, kind("Jaquet"), centre, by=keeper)
    assert found(activity) == (0, 2500)  # va dir que el portava, i se li lloga
    EquipmentAssignment.objects.filter(pk=own.pk).update(status="cancelled")
    assert found(activity) == (0, 5000)  # cancel·lada: torna a caldre'n un


def test_not_used_costs_nothing_and_is_not_asked_again(activity, keeper):  # noqa: F811
    who = enrolled(activity)
    says(who, Jaquet="need", Ampolla="own")
    handover.mark_not_used(club_jacket(who, keeper), by=keeper)
    assert found(activity) == (0, 0)


def test_only_live_enrolments_count(activity):
    for status in (S.WAITLISTED, S.OFFERED, S.EXPIRED):
        says(enrolled(activity, status, status), Jaquet="need", Ampolla="need")
    assert costs.forecast_material_cost(activity).places == 10  # encara ningú
    says(enrolled(activity, "Pendent", S.PENDING_PAYMENT), Jaquet="need", Ampolla="own")
    assert found(activity) == (0, 2500)


def test_who_left_after_using_it_still_costs(activity, keeper):  # noqa: F811
    """La peça lliurada ja s'ha gastat, encara que la inscripció ja no sigui viva; com al real."""
    gone = enrolled(activity, "Marxa")
    handover.deliver(club_jacket(gone, keeper), by=keeper)
    Enrolment.objects.filter(pk=gone.pk).update(
        status=S.CANCELLED, cancelled_reason="Marxa (inventat)"
    )
    says(enrolled(activity, "Queda"), Jaquet="own", Ampolla="own")
    assert found(activity) == (500, 0)


@pytest.mark.parametrize("status", ["done", "cancelled"])
def test_nobody_will_come_to_a_finished_activity(activity, status):
    got = costs.forecast_material_cost(opened(activity, status))
    assert (got.total_cents, got.places, got.missing) == (0, 0, ())


def test_without_diving_there_is_no_material(activity):
    says(enrolled(activity), Jaquet="need")
    kind_of = activity.outing_type
    kind_of.is_diving = False
    kind_of.save()
    assert costs.forecast_material_cost(Activity.objects.get(pk=activity.pk)).total_cents == 0


def test_a_need_of_a_line_that_was_removed_still_counts_once(activity):
    says(enrolled(activity), Jaquet="own", Ampolla="need")
    ActivityTypicalEquipment.objects.filter(equipment_type=kind("Ampolla")).delete()
    assert found(activity) == (350, 0)


def test_a_deactivated_type_is_not_asked(activity):
    """P-1085: no es demana a ningú més; qui ja l'havia demanat l'espera, i compta."""
    EquipmentType.objects.filter(name="Ampolla").update(active=False)
    assert found(activity) == (0, 25000)
    says(enrolled(activity), Jaquet="own")
    got = costs.forecast_material_cost(activity)
    assert (got.total_cents, got.unanswered) == (0, 0)
    says(enrolled(activity, "Ja l'havia demanat"), Jaquet="own", Ampolla="need")
    assert found(activity) == (700, 0)


def test_more_days_cost_more_use_but_the_same_rate(activity):
    Activity.objects.filter(pk=activity.pk).update(ends_on=JUNE.replace(day=16))
    activity.refresh_from_db()
    assert found(activity) == (3 * 7000, 25000)


# --- Una tarifa que falta es diu (criteri 5) ------------------------------------------------------


def missing(activity):
    return costs.forecast_material_cost(activity).missing


def test_a_missing_cost_is_named_and_a_cost_of_zero_is_not_missing(activity, three):
    UsageRate.objects.filter(equipment_type=kind("Llanterna")).delete()
    assert missing(activity) == ("Llanterna",)
    CentreRate.objects.all().delete()
    UsageRate.objects.filter(equipment_type=kind("Jaquet")).delete()
    assert missing(activity) == ("Jaquet", "Llanterna")
    usage("Llanterna", 0)
    usage("Jaquet", 0)
    got = costs.forecast_material_cost(activity)
    assert (got.missing, got.total_cents) == ((), 700)  # les ampolles de l'A


def test_an_assigned_piece_without_a_cost_is_named_too(activity, keeper):  # noqa: F811
    """L'assignació hi copia un zero (RN-M03-08), encara que no hi hagi cap cost d'ús posat."""
    UsageRate.objects.filter(equipment_type=kind("Jaquet")).delete()
    who = enrolled(activity)
    says(who, Ampolla="own")
    club_jacket(who, keeper)
    assert missing(activity) == ("Jaquet",)
    usage("Jaquet", 0)
    assert missing(activity) == ()
    # El cost arriba després d'assignar-la: la peça continua valent zero, i es diu.
    UsageRate.objects.filter(equipment_type=kind("Jaquet")).update(cost_per_day_cents=500)
    got = costs.forecast_material_cost(activity)
    assert (got.total_cents, got.missing, got.unpriced) == (0, (), ("Jaquet",))
    html = render_to_string("equipment/_material_previst.html", {"material": got})
    assert "Assignat sense cost: Jaquet." in html and "tornar-lo a assignar" in html


def test_what_nobody_needs_is_not_missing(activity):
    UsageRate.objects.filter(equipment_type=kind("Llanterna")).delete()
    assert missing(activity) == ()  # opcional, i ningú no el vol
    says(enrolled(activity), Jaquet="own", Ampolla="own")
    UsageRate.objects.all().delete()
    assert missing(activity) == ()


# --- El marge real no canvia de càlcul (criteri 4) ------------------------------------------------


def test_the_real_margin_never_uses_the_forecast(activity, three, keeper):  # noqa: F811
    club_jacket(three[0], keeper)
    real = margins.activity_margin(activity, calc.REAL)
    assert (real.material_cost_cents, real.breakdown["rental"]["cents"]) == (0, 0)
    assert "material" not in real.breakdown  # el que es congela, com sempre


# --- Sense consultes per línia ni per participant -------------------------------------------------


def test_the_queries_do_not_grow(activity, three):
    def queries():
        fresh = Activity.objects.get(pk=activity.pk)
        with CaptureQueriesContext(connection) as seen:
            costs.forecast_material_cost(fresh)
        return len(seen)

    before = queries()
    for name in ("Neoprè", "Aletes", "Ploms"):
        line(activity, name)
        usage(name, 100)
    for i in range(5):
        says(enrolled(activity, f"Més {i}"), Jaquet="need", Aletes="need")
    assert queries() == before <= 11
