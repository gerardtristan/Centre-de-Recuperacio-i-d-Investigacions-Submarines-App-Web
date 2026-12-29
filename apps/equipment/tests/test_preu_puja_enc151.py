"""ENC-151 (b): un preu que puja després d'inscriure's, i l'accepta el participant (decisió 134;
RN-M03-11): el servei. Els càrrecs, encesos només dins de la prova. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.activities import guests
from apps.activities.models import Activity
from apps.activities.tests.test_attendance import enrolled
from apps.activities.tests.test_convidats_menors_enc025 import GUARDIAN
from apps.activities.tests.test_enrolment import _committed_manager
from apps.activities.tests.test_reforc_cancellat_enc097 import account_of, pay
from apps.core import charges
from apps.core.models import AccountRole, AuditEntry, Charge, Notice, OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, costs, handover, price_rises, prices, rental_charges
from apps.equipment.models import DiveCentre, EquipmentAssignment
from apps.margins import services as margins
from apps.payments import checkout
from conftest import CommittedDataTestCase, run_together

from .test_assignments import (  # noqa: F401 (fixtures)
    keeper,
    kind,
    manager,
    outing,
    rented_jacket,
)
from .test_costos_preus_enc151 import (  # noqa: F401 (fixtures)
    WHY,
    activity,
    centre,
    key,
    logged,
    rent,
    save,
    treasurer,
)
from .test_rental_charges import switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
MINE = reverse("activities:mine")
PLANNED = "planned"


@pytest.fixture
def ana(activity, centre, treasurer, switch_on):  # noqa: F811
    """Lloga un jaquet a 12,00 €, amb compte i correu."""
    row = rent(activity, centre, treasurer, "Ana")
    row.enrolment.person.contact_email = "ana@example.org"
    row.enrolment.person.save()
    return row


def state(row):
    row.refresh_from_db()
    charge = Charge.objects.filter(pk=row.charge_id).first()
    return (
        row.participant_price_cents, row.proposed_price_cents, row.status,
        charge and (charge.amount_cents, charge.status),
    )  # fmt: skip


ASKED = (1200, 1500, PLANNED, (1200, "pending"))
AS_BEFORE = (1200, None, PLANNED, (1200, "pending"))
ACCEPTED = (1500, None, PLANNED, (1500, "pending"))


def raise_to(row, by, price="15"):
    done, screen = save(row.activity, by, row, price=price)
    assert done, (screen.error, [line.errors for line in screen.lines])
    return screen


def without_account(activity, centre, by, *, birth_date=None):  # noqa: F811
    """Un convidat amb correu i sense compte; amb menys de 14 anys, amb representant."""
    who = enrolled(activity, "Convidada")
    who.person.birth_date = birth_date or who.person.birth_date
    who.person.contact_email = "" if birth_date else "convidada@example.org"
    who.person.save()
    if birth_date:
        guests.record_guardian(who, GUARDIAN, by=by)
    return assignments.assign_rented(who, kind("Jaquet"), centre, by=by)


def say(row, answer="accepta", cents=1500):
    """El que se li diu a la persona; qui la crida ja ha comprovat que és seu."""
    try:
        return price_rises.answer(row, accept=answer == "accepta", cents=cents, by=account(row))
    except ValidationError as error:
        return " ".join(error.messages)


def account(row):
    return row.enrolment.person.accounts.get()


# --- Criteri 6: sense acceptació, el càrrec no puja ---


def test_criterion_6_until_accepted_the_old_price_stands(ana, treasurer):  # noqa: F811
    OutgoingEmail.objects.all().delete()
    margin = margins.activity_margin(ana.activity).margin_cents
    screen = raise_to(ana, treasurer)
    assert screen.asked == 1 and state(ana) == ASKED
    assert margins.activity_margin(ana.activity).margin_cents == margin
    assert logged()[-1] == (str(ana.pk), "proposed_price_cents", None, 1500, WHY)
    # Un sol avís i un sol correu, amb l'abans i l'ara.
    email = OutgoingEmail.objects.get()
    assert email.template == price_rises.TEMPLATE and MINE in email.body_text
    text = email.body_text.replace("\xa0", " ")
    assert "Jaquet: abans 12,00 €, ara 15,00 €" in text
    assert Notice.objects.filter(url=MINE).count() == 1
    # Desar el mateix preu una altra vegada no torna a preguntar.
    assert "No has canviat cap import" in save(ana.activity, treasurer, ana, price="15")[1].error
    assert OutgoingEmail.objects.count() == 1
    # Un canvi del cost, tampoc.
    assert save(ana.activity, treasurer, ana, cost="9")[0] == 1
    assert OutgoingEmail.objects.count() == 1 and state(ana) == ASKED


def test_accepting_raises_the_charge_once(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    (card,) = price_rises.cards(price_rises.waiting(), lambda row: "/adreça/")
    assert (card["abans_centims"], card["ara_centims"]) == (1200, 1500)
    assert card["accio_url"] == "/adreça/?preu=1500"
    assert "Preu acceptat: 15,00" in say(ana)
    assert state(ana) == ACCEPTED
    entries = AuditEntry.objects.count()
    say(ana)  # dues vegades
    assert "ja no espera" in say(ana, "no_llogo")  # ja l'ha acceptat: no es pot desdir per aquí
    assert state(ana) == ACCEPTED and AuditEntry.objects.count() == entries
    assert AuditEntry.objects.filter(action=costs.MONEY_CHANGED).latest(
        "pk"
    ).actor_account == account_of(ana.charge)
    assert not price_rises.waiting().exists()


def test_choosing_not_to_rent_removes_it_and_voids_the_charge(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    for _again in range(2):
        say(ana, "no_llogo")
        assert state(ana) == (1200, 1500, "cancelled", (1200, "cancelled"))
    say(ana)  # i ja no es pot acceptar
    assert state(ana)[2:] == ("cancelled", (1200, "cancelled"))
    # Compta com a «Ja no el vol»: el tren de material no l'hi torna a posar.
    assert (ana.enrolment_id, ana.equipment_type_id) in handover.refused(ana.activity)


def test_the_answer_is_for_the_price_that_was_seen(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    raise_to(ana, treasurer, "16")
    for answer in ("accepta", "no_llogo"):
        assert "El preu ha tornat a canviar" in say(ana, answer, cents=1500)
        assert state(ana) == (1200, 1600, PLANNED, (1200, "pending"))
    say(ana, cents=1600)
    assert state(ana)[0] == 1600


def test_a_price_that_falls_applies_by_itself(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    sent = OutgoingEmail.objects.count()
    raise_to(ana, treasurer, "12")  # es desfà la pujada
    assert state(ana) == AS_BEFORE
    raise_to(ana, treasurer)
    raise_to(ana, treasurer, "11")
    assert state(ana) == (1100, None, PLANNED, (1100, "pending"))
    assert OutgoingEmail.objects.count() == sent + 1  # només el de la segona pujada


# --- Criteri 5 i pagaments: el que es paga és el preu d'abans ---


def test_criterion_5_paying_the_old_price_settles_it(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    pay(ana.charge)
    assert "ja no espera" in say(ana)
    assert state(ana) == (1200, 1500, PLANNED, (1200, "paid"))
    (line,) = prices.screen(ana.activity, by=treasurer).lines
    assert line.price == 1200 and line.lock and not line.note


def test_a_payment_under_way_wins(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    checkout.start_payment(ana.charge, checkout.CARD, account_of(ana.charge))
    assert "pagament en curs" in say(ana)
    assert state(ana) == ASKED


# --- A qui no se li pot pujar ---


def test_no_rise_when_it_was_already_handed_over(ana, treasurer, centre):  # noqa: F811
    other = rent(ana.activity, centre, treasurer, "Biel")
    handover.deliver(ana, by=treasurer)
    done, screen = save(ana.activity, treasurer, ana, price="15")
    assert done == 0 and "ja el té: el preu no pot pujar" in screen.lines[0].errors["price"]
    assert state(other) == AS_BEFORE  # sencer o gens
    # Si es lliura mentre espera, dir que no deixa el preu d'abans.
    group = key(other)
    assert save(ana.activity, treasurer, other, group=group, price="15")[0] == 1
    handover.deliver(other, by=treasurer)
    say(other, "no_llogo")
    assert state(other) == (1200, None, "delivered", (1200, "pending"))


def test_no_rise_without_a_way_to_answer(activity, centre, treasurer, switch_on):  # noqa: F811
    row = without_account(activity, centre, treasurer)
    row.enrolment.person.contact_email = ""
    row.enrolment.person.save()
    done, screen = save(activity, treasurer, row, price="15")
    assert done == 0 and "no té com respondre" in screen.lines[0].errors["price"]
    assert state(row) == AS_BEFORE


def test_a_row_without_a_charge_is_charged_only_if_accepted(
    activity, centre, treasurer, monkeypatch  # noqa: F811
):  # fmt: skip
    """Assignada amb els càrrecs apagats: no en paga res fins que accepta el preu (P-1395)."""
    row = rent(activity, centre, treasurer, "Ana")
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)
    raise_to(row, treasurer)
    assert state(row) == (1200, 1500, PLANNED, None)
    assert price_rises.paid_now(row) == 0
    say(row)
    assert state(row) == ACCEPTED


# --- Apagat, tancada, i la base de dades ---


def test_with_the_charges_off_nobody_is_asked(ana, treasurer, monkeypatch):  # noqa: F811
    raise_to(ana, treasurer)
    monkeypatch.setattr(rental_charges, "enabled", lambda: False)
    assert not price_rises.waiting().exists() and "ja no espera" in say(ana)
    assert state(ana) == ASKED
    (line,) = prices.screen(ana.activity, by=treasurer).lines
    assert line.price == 1200  # el que val


@pytest.mark.parametrize("status", [Activity.Status.CLOSED, Activity.Status.CANCELLED])
def test_a_closed_activity_waits_for_nothing(ana, treasurer, status):  # noqa: F811
    raise_to(ana, treasurer)
    Activity.objects.filter(pk=ana.activity_id).update(
        status=status, cancellation_reason="Vent (inventat)."
    )
    say(ana)
    assert state(ana) == ASKED and not price_rises.waiting().exists()


def test_the_database_refuses_a_proposal_that_does_not_rise(ana):  # noqa: F811
    from django.db import IntegrityError, transaction

    with pytest.raises(IntegrityError), transaction.atomic():
        EquipmentAssignment.objects.filter(pk=ana.pk).update(proposed_price_cents=1200)


def test_the_screen_shows_what_is_waiting(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    (line,) = prices.screen(ana.activity, by=treasurer).lines
    assert line.price == 1500 and "Encara han d'acceptar aquest preu: 1 de 1" in line.note


# --- Revisió independent ---


def undone(charge, by):
    """Un pagament a mà que després es desfà: el càrrec torna a «pendent» i el pagament hi queda."""
    payment = charges.record_manual_payment(charge, reason="Efectiu (inventat)", by=by)
    charges.revert_manual_payment(payment, "Era d'una altra persona (inventat)", by=by)


def test_a_payment_that_was_undone_does_not_block_the_others(
    activity, centre, treasurer, ana  # noqa: F811
):  # fmt: skip
    other = rent(activity, centre, treasurer, "Biel")
    undone(ana.charge, treasurer)
    (line,) = prices.screen(activity, by=treasurer).lines
    assert "1 de 2 no es canvien (amb un pagament desfet): ho porta el tresorer" in line.note
    assert save(activity, treasurer, ana, price="11")[0] == 1
    assert state(ana) == AS_BEFORE and state(other)[0] == 1100


def test_a_payment_undone_with_the_question_open_closes_it(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    undone(ana.charge, treasurer)
    assert not price_rises.waiting().exists()
    assert "ja no espera cap resposta" in say(ana)
    assert state(ana) == ASKED


def test_once_the_activity_starts_a_no_keeps_the_old_price(ana, treasurer):  # noqa: F811
    """Potser ja l'ha fet servir, encara que ningú no l'hagi marcat com a lliurat."""
    raise_to(ana, treasurer)
    today = timezone.localdate()
    Activity.objects.filter(pk=ana.activity_id).update(starts_on=today, ends_on=today)
    assert "l'activitat ja ha començat, val el preu d'abans" in say(ana, "no_llogo")
    assert state(ana) == AS_BEFORE


class TestTwoAtOnce(CommittedDataTestCase):
    def test_accepting_twice_at_once_raises_the_charge_once(self):
        by = _committed_manager()
        for code in ("treasurer", "equipment_manager"):
            AccountRole.objects.create(admin_account=by, role=Role.objects.get(code=code))
        trip = outing(by)
        place = DiveCentre.objects.create(name="Centre X")
        rented_jacket(place, by)
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(rental_charges, "enabled", lambda: True)
            row = rent(trip, place, by, "Ana")
            raise_to(row, by)
            said = run_together([lambda: say(row), lambda: say(row)])
        assert all("Preu acceptat" in text for text in said)
        assert state(row) == ACCEPTED
        changes = AuditEntry.objects.filter(action=charges.AMOUNT_CHANGED)
        assert changes.count() == 1
