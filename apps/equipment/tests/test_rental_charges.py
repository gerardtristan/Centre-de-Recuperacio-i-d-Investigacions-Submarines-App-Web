"""T-M03-11 i la part de càrrecs de la T-M03-16: el càrrec del lloguer al participant, darrere de
l'interruptor apagat (RN-M03-11 [A validar]; CA-M03-13, 14 i 19). Només dades inventades."""

import pytest

from apps.activities import cancellation
from apps.activities import closing as activities_closing
from apps.activities.models import Activity
from apps.activities.tests.test_attendance import enrolled, opened
from apps.core.models import Charge
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, closing, handover, rental_charges
from apps.equipment.models import CentreRate, DiveCentre

from .test_assignments import JUNE, keeper, kind, manager, outing  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
UNPAID = "Hi ha 1 càrrec de lloguer sense pagar."


@pytest.fixture
def centre(keeper):  # noqa: F811
    centre = DiveCentre.objects.create(name="Centre inventat")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=kind("Jaquet"), cost_cents=2500,
        member_price_cents=3000, valid_from=JUNE, created_by=keeper,
    )  # fmt: skip
    return centre


@pytest.fixture
def switch_on(monkeypatch):
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)


def rent(activity, centre, keeper, name="Alumna"):  # noqa: F811
    return assignments.assign_rented(enrolled(activity, name), kind("Jaquet"), centre, by=keeper)


def test_switched_off_by_default_no_charge(manager, keeper, centre):  # noqa: F811
    assert rental_charges.enabled() is False
    activity = outing(manager)
    row = rent(activity, centre, keeper)
    assert row.charge is None and not Charge.objects.exists()
    assert UNPAID not in activities_closing.closing_blockers(activity)


def test_ca_m03_13_a_rental_charges_the_participant_price(manager, keeper, centre, switch_on):  # noqa: F811
    activity = outing(manager)
    row = rent(activity, centre, keeper)
    charge = row.charge
    assert (charge.amount_cents, charge.kind, charge.status) == (3000, "enrolment", "pending")
    assert (charge.person, charge.department) == (row.enrolment.person, activity.department)
    # Propi o del club: cap càrrec.
    own = assignments.assign_own(enrolled(activity, "B"), kind("Aletes"), by=keeper)
    assert own.charge is None and Charge.objects.count() == 1


def test_ca_m03_19_an_unpaid_rental_charge_blocks_closing(manager, keeper, centre, switch_on):  # noqa: F811
    activity = outing(manager)
    row = handover.deliver(rent(activity, centre, keeper), by=keeper)
    handover.give_back(row, by=keeper)
    assert UNPAID in closing.pending_reasons(activity)
    Charge.objects.filter(pk=row.charge_id).update(status=Charge.Status.PAID)
    assert UNPAID not in closing.pending_reasons(activity)


def test_ca_m03_14_cancelling_voids_a_pending_charge(manager, keeper, centre, switch_on):  # noqa: F811
    activity = opened(outing(manager), Activity.Status.OPEN)
    row = rent(activity, centre, keeper)
    cancellation.cancel_enrolment(row.enrolment, by=manager, reason="No pot venir (inventat).")
    row.refresh_from_db()
    assert (row.status, row.charge.status) == ("cancelled", "cancelled")
    other = rent(activity, centre, keeper, "B")
    handover.cancel(other, by=keeper, reason="Ja no el necessita (inventat).")
    other.charge.refresh_from_db()
    assert other.charge.status == "cancelled"


def test_a_paid_rental_charge_is_not_voided(manager, keeper, centre, switch_on):  # noqa: F811
    activity = outing(manager)
    row = rent(activity, centre, keeper)
    Charge.objects.filter(pk=row.charge_id).update(status=Charge.Status.PAID)
    handover.cancel(row, by=keeper, reason="Canvi de pla (inventat).")
    row.charge.refresh_from_db()
    assert row.charge.status == "paid"  # la devolució és P-531


def _with_email(enrolment, address, channel="account"):
    enrolment.person.contact_email = address
    enrolment.person.save(update_fields=["contact_email"])
    enrolment.channel = channel
    enrolment.save(update_fields=["channel"])
    return enrolment


def test_the_participant_gets_the_notice_of_the_rental_charge(manager, keeper, centre, switch_on):  # noqa: F811
    from django.urls import reverse

    from apps.accounts.models import Account
    from apps.core.models import OutgoingEmail

    activity = outing(manager)
    enrolment = _with_email(enrolled(activity, "Alumna"), "alumna.inventada@example.org")
    account = Account.objects.create_personal(enrolment.person, "alumna.inventada@example.org")
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    row = assignments.assign_rented(enrolment, kind("Jaquet"), centre, by=keeper)
    email = OutgoingEmail.objects.get(template=rental_charges.NOTICE_TEMPLATE)
    assert email.to_address == "alumna.inventada@example.org" and email.person == enrolment.person
    assert "30,00" in email.body_text and "Jaquet" in email.body_text
    assert reverse("payments:charge", args=[row.charge_id]) in email.body_text


def test_a_guest_gets_the_guest_link_of_the_rental_charge(manager, keeper, centre, switch_on):  # noqa: F811
    from apps.core.models import GuestLink, OutgoingEmail

    activity = outing(manager)
    enrolment = _with_email(enrolled(activity, "Convidada"), "convidada@example.org", "guest")
    row = assignments.assign_rented(enrolment, kind("Jaquet"), centre, by=keeper)
    assert GuestLink.objects.get().charge_id == row.charge_id
    assert not OutgoingEmail.objects.filter(template=rental_charges.NOTICE_TEMPLATE).exists()
    assert OutgoingEmail.objects.get().to_address == "convidada@example.org"


def test_switched_off_nobody_gets_a_notice(manager, keeper, centre):  # noqa: F811
    from apps.core.models import OutgoingEmail

    activity = outing(manager)
    enrolment = _with_email(enrolled(activity, "Alumna"), "alumna.inventada@example.org")
    assignments.assign_rented(enrolment, kind("Jaquet"), centre, by=keeper)
    assert not OutgoingEmail.objects.exists()


def test_without_an_active_account_the_guest_link(manager, keeper, centre, switch_on):  # noqa: F811
    """Revisió de la #596: un no soci inscrit al taulell (canal DESK) no pot obrir la pantalla de
    pagament amb sessió."""
    from apps.core.models import GuestLink, OutgoingEmail

    activity = outing(manager)
    enrolment = _with_email(enrolled(activity, "Taulell"), "taulell@example.org", "desk")
    row = assignments.assign_rented(enrolment, kind("Jaquet"), centre, by=keeper)
    assert GuestLink.objects.get().charge_id == row.charge_id
    assert not OutgoingEmail.objects.filter(template=rental_charges.NOTICE_TEMPLATE).exists()


def test_the_link_of_a_child_under_14_goes_to_the_guardian(manager, keeper, centre, switch_on):  # noqa: F811
    """ENC-025: el convidat menor de 14 anys no té correu propi; els seus van al representant."""
    from apps.activities import guests
    from apps.activities.tests.test_convidats_menors_enc025 import CHILD, GUARDIAN, TO
    from apps.core.models import GuestLink, OutgoingEmail

    child = enrolled(outing(manager), "Infant")
    child.person.birth_date = CHILD
    child.person.save(update_fields=["birth_date"])
    guests.record_guardian(child, GUARDIAN, by=manager)
    row = assignments.assign_rented(child, kind("Jaquet"), centre, by=keeper)
    assert GuestLink.objects.get(charge=row.charge).person == child.person
    assert OutgoingEmail.objects.latest("pk").to_address == TO


def test_a_child_without_a_guardian_gets_no_notice(manager, keeper, centre, switch_on):  # noqa: F811
    """El correu del menor no val: sense representant no surt res i el lloguer es desa igual."""
    from apps.activities.tests.test_convidats_menors_enc025 import CHILD
    from apps.core.models import OutgoingEmail

    child = _with_email(enrolled(outing(manager), "Infant"), "infant@example.org", "desk")
    child.person.birth_date = CHILD
    child.person.save(update_fields=["birth_date"])
    row = assignments.assign_rented(child, kind("Jaquet"), centre, by=keeper)
    assert row.charge.status == "pending" and not OutgoingEmail.objects.exists()


def test_the_notice_goes_out_with_the_edited_text(
    manager, keeper, centre, switch_on, make_admin  # noqa: F811
):  # fmt: skip
    from django.core.exceptions import ValidationError

    from apps.accounts.models import Account
    from apps.core import business_settings
    from apps.core.models import OutgoingEmail, Role

    key = "texts-equipment.avis-carrec-lloguer"
    admin = make_admin(Role.Code.ADMINISTRATOR)
    with pytest.raises(ValidationError):  # sense l'import, no es desa
        business_settings.change(key, "{activitat}\n\n{material}: {enllac}", admin)
    business_settings.change(
        key, "Lloguer per a {activitat}\n\n{material}: {import}. Paga'l a {enllac}", admin
    )
    activity = outing(manager)
    enrolment = _with_email(enrolled(activity, "Alumna"), "alumna.inventada@example.org")
    account = Account.objects.create_personal(enrolment.person, "alumna.inventada@example.org")
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    assignments.assign_rented(enrolment, kind("Jaquet"), centre, by=keeper)
    email = OutgoingEmail.objects.get(template=rental_charges.NOTICE_TEMPLATE)
    assert email.subject == f"Lloguer per a {activity.title}"
    assert email.body_text.startswith("Jaquet: 30,00 €. Paga'l a http")
