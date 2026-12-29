"""ENC-151 (b): «Costos i preus» del material d'una activitat, tots alhora o un a un (decisió 134;
RN-M03-10 i 11). Els càrrecs, encesos només dins de la prova. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError

from apps.activities import services
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_personal_account
from apps.activities.tests.test_attendance import enrolled
from apps.activities.tests.test_reforc_cancellat_enc097 import account_of, pay
from apps.core.models import AuditEntry, Charge, OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, costs, handover, prices
from apps.equipment.models import CentreRate, DiveCentre, UsagePrice, UsageRate
from apps.margins import calc
from apps.margins import services as margins
from apps.margins.tests.test_real_margin import spend
from apps.payments import checkout

from .test_assignments import JUNE, jacket, keeper, kind, manager, outing  # noqa: F401 (fixtures)
from .test_rental_charges import switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
WHY = "Acord amb el centre (inventat)."
R = Role.Code


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(R.TREASURER)


@pytest.fixture
def activity(manager):  # noqa: F811
    return outing(manager)  # dos dies


@pytest.fixture
def centre(keeper):  # noqa: F811
    centre = DiveCentre.objects.create(name="Centre X")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=kind("Jaquet"), cost_cents=1000,
        member_price_cents=1200, non_member_price_cents=1500, valid_from=JUNE, created_by=keeper,
    )  # fmt: skip
    return centre


def rent(activity, centre, by, name, price_kind="member"):
    who = enrolled(activity, name)
    Enrolment.objects.filter(pk=who.pk).update(price_kind=price_kind)
    who.refresh_from_db()
    a_personal_account(who.person)
    return assignments.assign_rented(who, kind("Jaquet"), centre, by=by)


def lend(activity, by, name="Ona"):
    UsageRate.objects.get_or_create(
        equipment_type=kind("Jaquet"), valid_from=JUNE, defaults={"cost_per_day_cents": 200}
    )
    return assignments.assign_club(enrolled(activity, name), jacket(by), by=by)


@pytest.fixture
def three(activity, centre, keeper):  # noqa: F811
    return [rent(activity, centre, keeper, name) for name in ("Ana", "Biel", "Carla")]


def key(row):
    kind_ = row.enrolment.price_kind
    return f"{row.origin}-{row.equipment_type_id}-{row.centre_id or 0}-{kind_}"


def save(activity, by, row=None, *, group="", confirmed="", token=None, reason=WHY, **typed):
    """`cost` i `price`, tal com s'escriuen, a la fila de `row`."""
    name = (str(row.pk) if group else key(row)) if row else ""
    data = {f"{'preu' if k == 'price' else k}_{name}": v for k, v in typed.items()}
    token = token or prices.screen(activity, by=by, group=group).token
    return prices.save(
        activity, {**data, "motiu": reason}, by=by, group=group, token=token, confirmed=confirmed
    )


def amounts(*rows):
    for row in rows:
        row.refresh_from_db()
    return [(row.cost_cents, row.participant_price_cents) for row in rows]


def logged():
    rows = AuditEntry.objects.filter(action=costs.MONEY_CHANGED).order_by("pk")
    return list(rows.values_list("target_id", "field", "old_value", "new_value", "reason"))


# --- Criteri 4: tots alhora, sencer o gens, amb el valor d'abans ---


def test_criterion_4_all_at_once_with_the_old_value_of_each_line(activity, three, treasurer):
    done, _screen = save(activity, treasurer, three[0], cost="9,50", price="11,01")
    assert done == 3 and amounts(*three) == [(950, 1101)] * 3
    assert logged() == [
        entry
        for row in three
        for entry in (
            (str(row.pk), "cost_cents", 1000, 950, WHY),
            (str(row.pk), "participant_price_cents", 1200, 1101, WHY),
        )
    ]
    assert not Charge.objects.exists() and not OutgoingEmail.objects.exists()  # apagat


def test_criterion_4_if_one_fails_nothing_is_saved(activity, three, treasurer, monkeypatch):
    real, seen = prices._set, []

    def breaks(row, *args, **kwargs):
        real(row, *args, **kwargs)
        seen.append(row)
        if len(seen) == 2:
            raise ValidationError("inventat")

    monkeypatch.setattr(prices, "_set", breaks)
    with pytest.raises(ValidationError):
        save(activity, treasurer, three[0], cost="9,50")
    assert amounts(*three) == [(1000, 1200)] * 3 and not logged()


def test_criterion_4_only_what_was_shown_is_changed(activity, centre, three, treasurer, keeper):  # noqa: F811
    token = prices.screen(activity, by=treasurer).token
    rent(activity, centre, keeper, "Dani")  # mentrestant
    done, screen = save(activity, treasurer, three[0], token=token, cost="9,50")
    assert (done, screen.error) == (0, str(prices.CHANGED))
    assert amounts(*three) == [(1000, 1200)] * 3 and not logged()
    # Una línia que no val atura les altres.
    club = lend(activity, keeper)
    data = {f"cost_{key(three[0])}": "9,50", f"cost_{key(club)}": "nou", "motiu": WHY}
    token = prices.screen(activity, by=treasurer).token
    done, screen = prices.save(activity, data, by=treasurer, token=token)
    assert done == 0 and [bool(line.errors) for line in screen.lines] == [True, False]
    assert amounts(*three, club) == [(1000, 1200)] * 3 + [(400, 0)]


def test_members_and_non_members_are_not_mixed(activity, centre, three, treasurer, keeper):  # noqa: F811
    other = rent(activity, centre, keeper, "Convidada", "non_member")
    assert save(activity, treasurer, three[0], price="11")[0] == 3
    assert amounts(three[0], other) == [(1000, 1100), (1000, 1500)]


def test_one_by_one_and_a_mixed_line_left_blank_changes_nothing(activity, three, treasurer):
    group = key(three[0])
    assert save(activity, treasurer, three[1], group=group, cost="8")[0] == 1
    assert amounts(*three) == [(1000, 1200), (800, 1200), (1000, 1200)]
    (line,) = prices.screen(activity, by=treasurer).lines
    assert (line.cost, line.price) == (None, 1200) and "en blanc, no canvia" in line.note
    assert save(activity, treasurer, three[0], cost="", price="11")[0] == 3
    assert amounts(*three) == [(1000, 1100), (800, 1100), (1000, 1100)]


# --- El motiu i l'avís si s'hi perd ---------------------------------------------------------------


def test_the_reason_is_needed_only_when_it_is_not_the_usual_amount(activity, three, treasurer):
    done, screen = save(activity, treasurer, three[0], cost="9", reason=" ")
    assert done == 0 and "Cal el motiu" in screen.reason_error and not logged()
    assert save(activity, treasurer, three[0], cost="9")[0] == 3
    assert save(activity, treasurer, three[0], cost="10", reason="")[0] == 3  # el de la tarifa
    assert amounts(*three) == [(1000, 1200)] * 3
    assert (
        "200 caràcters"
        in save(activity, treasurer, three[0], cost="9", reason="a" * 201)[1].reason_error
    )


def test_a_price_below_the_cost_is_said_before_saving(activity, three, treasurer):
    done, screen = save(activity, treasurer, three[0], price="9,99")
    assert done == 0 and screen.confirm and amounts(three[0]) == [(1000, 1200)]
    # Confirmar-ne un no en confirma un altre.
    done, other = save(activity, treasurer, three[0], price="5", confirmed=screen.confirm)
    assert done == 0 and other.confirm != screen.confirm
    assert save(activity, treasurer, three[0], price="9,99", confirmed=screen.confirm)[0] == 3
    assert amounts(three[0]) == [(1000, 999)]


@pytest.mark.parametrize("typed", ["", "-1", "1,234", "dotze"])
def test_wrong_amounts_are_refused(activity, three, treasurer, typed):
    done, screen = save(activity, treasurer, three[0], cost=typed)
    assert done == 0 and screen.lines[0].errors["cost"] and screen.lines[0].raw["cost"][0] == typed


def test_nothing_changed(activity, three, treasurer):
    done, screen = save(activity, treasurer, three[0], cost="10,00", price="12,00")
    assert done == 0 and "No has canviat cap import" in screen.error


# --- Criteri 5: el que ja és pagat, pel tresorer ---


def test_criterion_5_a_paid_charge_is_not_changed_in_bulk(activity, three, treasurer, switch_on):  # noqa: F811
    rows = [assignments.assign_rented(r.enrolment, r.equipment_type, r.centre, by=treasurer)
            for r in three]  # fmt: skip
    three[0].__class__.objects.filter(pk__in=[r.pk for r in three]).update(status="cancelled")
    pay(rows[0].charge)
    (line,) = prices.screen(activity, by=treasurer).lines
    assert "1 de 3 no es canvien (ja pagat): ho porta el tresorer." in line.note
    assert save(activity, treasurer, rows[1], cost="9", price="11")[0] == 2
    assert amounts(*rows) == [(1000, 1200), (900, 1100), (900, 1100)]
    assert [Charge.objects.get(pk=row.charge_id).amount_cents for row in rows] == [1200, 1100, 1100]
    # Un a un, tampoc; i si tots són pagats, la fila surt bloquejada.
    assert save(activity, treasurer, rows[0], group=key(rows[0]), cost="9")[0] == 0
    assert amounts(rows[0]) == [(1000, 1200)]
    for row in rows[1:]:
        pay(Charge.objects.get(pk=row.charge_id))
    (line,) = prices.screen(activity, by=treasurer).lines
    assert "ho porta el tresorer" in line.lock and line.free == []


def test_a_payment_under_way_is_not_touched(activity, centre, treasurer, switch_on):  # noqa: F811
    row = rent(activity, centre, treasurer, "Ana")
    checkout.start_payment(row.charge, checkout.CARD, account_of(row.charge))
    done, _screen = save(activity, treasurer, row, price="11")
    assert done == 0 and amounts(row) == [(1000, 1200)]


@pytest.mark.parametrize("status", [Activity.Status.CLOSED, Activity.Status.CANCELLED])
def test_a_closed_activity_does_not_change(activity, three, treasurer, status):
    token = prices.screen(activity, by=treasurer).token
    Activity.objects.filter(pk=activity.pk).update(
        status=status, cancellation_reason="Vent (inventat)."
    )
    done, screen = save(activity, treasurer, three[0], token=token, cost="9")
    assert (done, screen.error) == (0, str(prices.CLOSED)) and amounts(three[0]) == [(1000, 1200)]


# --- El càrrec, amb l'interruptor encès -----------------------------------------------------------


def test_a_lower_price_lowers_the_charge_and_zero_cancels_it(
    activity, centre, treasurer, switch_on  # noqa: F811
):  # fmt: skip
    row = rent(activity, centre, treasurer, "Ana")
    charge = row.charge
    assert save(activity, treasurer, row, price="11,05")[0] == 1
    charge.refresh_from_db()
    assert (charge.amount_cents, charge.status, amounts(row)) == (1105, "pending", [(1000, 1105)])
    done, screen = save(activity, treasurer, row, price="0")
    assert save(activity, treasurer, row, price="0", confirmed=screen.confirm)[0] == 1
    charge.refresh_from_db()
    row.refresh_from_db()
    assert (charge.status, row.charge, row.participant_price_cents) == ("cancelled", None, 0)


def test_with_the_charges_on_a_price_does_not_rise(activity, centre, treasurer, switch_on):  # noqa: F811
    row = rent(activity, centre, treasurer, "Ana")
    done, screen = save(activity, treasurer, row, price="13")
    assert done == 0 and screen.lines[0].errors["price"] == str(prices.RISES)
    row.charge.refresh_from_db()
    assert (row.charge.amount_cents, amounts(row)) == (1200, [(1000, 1200)])


def test_the_club_price_is_unknown_with_the_charges_off(activity, keeper, treasurer):  # noqa: F811
    UsagePrice.objects.create(
        equipment_type=kind("Jaquet"), member_price_cents=771, non_member_price_cents=993,
        valid_from=JUNE,
    )  # fmt: skip
    row = lend(activity, keeper)
    (line,) = prices.screen(activity, by=treasurer).lines
    assert (line.cost, line.price, line.price_lock) == (400, None, True)
    assert save(activity, treasurer, row, cost="3", price="99")[0] == 1  # forçant la petició
    assert amounts(row) == [(300, 0)]


# --- RN-M03-10: el marge, al cèntim ---------------------------------------------------------------


def test_the_new_cost_replaces_the_estimated_one_in_both_margins(
    activity, three, treasurer, keeper  # noqa: F811
):  # fmt: skip
    club = lend(activity, keeper)
    for row in (*three, club):
        handover.deliver(row, by=keeper)
    before, real = margins.activity_margin(activity), margins.activity_margin(activity, calc.REAL)
    assert before.breakdown["rental"]["cents"] == real.breakdown["rental"]["cents"] == 3000
    assert before.material_cost_cents == real.material_cost_cents == 400
    assert save(activity, treasurer, three[0], cost="9,37")[0] == 3
    assert save(activity, treasurer, club, cost="1,11")[0] == 1
    after, now = margins.activity_margin(activity), margins.activity_margin(activity, calc.REAL)
    assert after.breakdown["rental"]["cents"] == now.breakdown["rental"]["cents"] == 3 * 937
    assert after.material_cost_cents == now.material_cost_cents == 111
    gained = 3 * (1000 - 937) + (400 - 111)
    assert after.margin_cents - before.margin_cents == gained == 478
    assert now.margin_cents - real.margin_cents == gained
    # Amb la factura del centre, l'estimat deixa de comptar: canviar-lo no mou el marge.
    spend(treasurer, "Lloguer", 2950, activity)
    invoiced = margins.activity_margin(activity)
    assert invoiced.breakdown["rental"]["cents"] == 2950
    assert save(activity, treasurer, three[0], cost="5")[0] == 3
    assert margins.activity_margin(activity).margin_cents == invoiced.margin_cents


def test_a_zero_written_by_hand_is_not_a_missing_cost(activity, keeper, treasurer):  # noqa: F811
    row = lend(activity, keeper)
    assert save(activity, treasurer, row, cost="0")[0] == 1
    forecast = costs.forecast_material_cost(activity)
    assert (forecast.club_cents, forecast.missing, forecast.unpriced) == (0, (), ())


@pytest.mark.parametrize(("typed", "after"), [("1", 100), ("4", 600)])
def test_new_dates_keep_a_cost_written_by_hand(
    activity, keeper, manager, treasurer, typed, after  # noqa: F811
):  # fmt: skip
    """El que es torna al predeterminat (4,00 €) segueix els dies; el que no, es queda i ho diu."""
    row = lend(activity, keeper)
    assert save(activity, treasurer, row, cost="1")[0] == 1
    if typed != "1":
        assert save(activity, treasurer, row, cost=typed)[0] == 1
    services.update_activity(
        activity, by=manager, ends_on=activity.ends_on + datetime.timedelta(days=1)
    )
    assert amounts(row) == [(after, 0)]
    notices = " ".join(activity.date_notices)
    assert ("Cal revisar el cost de 1 peça del club" in notices) is (typed == "1")
