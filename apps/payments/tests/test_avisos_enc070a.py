# ruff: noqa: F811
"""ENC-070a (decisió 131). P-251 C: en tornar del tot una quota, la tresoreria rep un avís per
decidir què passa amb el soci; ni el soci ni el carnet canvien sols (decisió 040). P-1087 A: en
anul·lar un pagament registrat a mà, la inscripció o la llicència no canvien soles i qui les porta
rep l'avís, a la safata i per correu. Proveïdor fals. Només dades inventades."""

from uuid import uuid4

import pytest
from django.urls import reverse

from apps.activities.tests.test_charge_paid import enrolment
from apps.core import charges, events
from apps.core.models import AuditEntry, Charge, Event, Notice, OutgoingEmail, Payment, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences.models import Licence
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.members import cards
from apps.members.models import Member
from apps.payments import manual_corrections, refunds
from apps.treasury import services as treasury
from apps.treasury.models import Movement
from apps.treasury.tests.test_manual_payment import cash, fee, record, treasurer  # noqa: F401

pytestmark = pytest.mark.django_db
REASON = "Registrat al càrrec equivocat (motiu inventat)"
TITLE = "El pagament s'ha anul·lat i el càrrec torna a estar pendent"


@pytest.fixture
def switch_on():
    Setting.objects.filter(key=manual_corrections.SWITCH).update(initial_value=True)


def with_mail(account, address):
    account.notification_email = address
    account.save(update_fields=["notification_email"])
    return account


def refund(fee, amount, by):
    payment = Payment.objects.get(charge=fee.charge_id)
    refunds.refund(payment, amount, reason="Baixa del curs (prova)", key=uuid4(), by=by)


def test_p_251_c_a_total_refund_of_a_fee_warns_the_treasury_and_changes_nothing(
    fee, treasurer, cash
):
    record(fee, treasurer, cash)
    with_mail(treasurer, "tresoreria@example.org")
    member = Member.objects.get(pk=fee.member_id)
    card = cards.active_card(member)
    amount = fee.charge.amount_cents

    refund(fee, 100, treasurer)  # parcial: cap avís, la quota continua pagada
    assert not Notice.objects.exists()
    refund(fee, amount - 100, treasurer)

    [notice] = Notice.objects.all()
    assert notice.account == treasurer
    assert notice.title == "Quota tornada del tot: soci número 1954"
    [mail] = OutgoingEmail.objects.filter(template="avis-quota-tresorer")
    assert mail.to_address == "tresoreria@example.org"
    assert "El soci i el carnet no canvien sols" in mail.body_text
    entry = AuditEntry.objects.get(action="members.fee.treasurer_notified")
    assert entry.details == {"event": "refunded", "recipients": 1}
    # Cap nom a l'avís ni al correu.
    for text in (notice.title, notice.text, mail.subject, mail.body_text):
        assert member.person.first_name not in text and member.person.last_name not in text
    # Decisió 040: ni l'estat del soci ni el carnet no els toca ningú.
    member.refresh_from_db()
    assert member.status == Member.Status.ACTIVE and cards.active_card(member) == card


def test_a_total_refund_that_is_not_a_fee_does_not_warn(make_admin, treasurer, cash):
    row = enrolment(make_admin("courses_manager"))
    treasury.record_manual_payment(row.charge, account=cash, reason=REASON, by=treasurer)
    payment = Payment.objects.get(charge=row.charge_id)
    refunds.refund(payment, 4500, reason="Prova", key=uuid4(), by=treasurer)
    assert not Notice.objects.filter(title__startswith="Quota").exists()


@pytest.mark.usefixtures("switch_on")
def test_p_1087_a_the_enrolment_stays_and_whoever_handles_it_is_told(make_admin, treasurer, cash):
    manager = with_mail(make_admin("courses_manager"), "cursos@example.org")
    instructor = make_admin("instructor")  # sense AC5: cap avís
    row = enrolment(manager)
    treasury.record_manual_payment(row.charge, account=cash, reason=REASON, by=treasurer)
    events.deliver(Event.objects.get(name=events.CHARGE_PAID).pk)
    row.refresh_from_db()
    assert row.status == "confirmed"

    manual_corrections.revert(Payment.objects.get(), reason=REASON, by=treasurer)
    row.refresh_from_db()
    assert row.status == "confirmed"  # no canvia sola
    assert Charge.objects.get(pk=row.charge_id).status == Charge.Status.PENDING
    notice = Notice.objects.get(account=manager)
    assert notice.title == TITLE and row.activity.title in notice.text
    assert notice.url == reverse("administration:activity_participants", args=[row.activity_id])
    assert not Notice.objects.filter(account=instructor).exists()
    [mail] = OutgoingEmail.objects.filter(template="avis-pagament-anullat")
    assert mail.to_address == "cursos@example.org"
    assert "La inscripció no canvia sola" in mail.body_text
    assert f"Càrrec {row.charge_id}: Sortida inventada" in mail.body_text
    for text in (notice.text, mail.body_text):
        assert row.person.first_name not in text and row.person.last_name not in text


@pytest.mark.usefixtures("switch_on")
def test_p_1087_a_the_licence_stays_and_whoever_files_it_is_told(
    make_licence, make_admin, treasurer, cash
):
    secretary = with_mail(make_admin("secretary"), "secretaria@example.org")
    licence = make_licence()
    licence.charge = charges.create_charge(
        licence.person, kind=Charge.Kind.LICENCE, amount_cents=9000, concept="Llicència inventada",
        origin="licences", by=treasurer, department=Movement._meta.get_field("department")
        .related_model.objects.get(name="General"),
    )  # fmt: skip
    licence.status = Licence.Status.PAID
    licence.save()
    treasury.record_manual_payment(licence.charge, account=cash, reason=REASON, by=treasurer)

    manual_corrections.revert(Payment.objects.get(), reason=REASON, by=treasurer)
    licence.refresh_from_db()
    assert licence.status == Licence.Status.PAID  # no canvia sola
    notice = Notice.objects.get(account=secretary)
    assert notice.title == TITLE and notice.url == reverse("administration:licences")
    assert notice.text.startswith(f"Llicència {licence.pk} (")
    [mail] = OutgoingEmail.objects.filter(template="avis-pagament-anullat")
    assert "La llicència no canvia sola" in mail.body_text and "inscripció" not in mail.body_text


@pytest.mark.usefixtures("switch_on")
def test_two_accounts_with_the_same_address_get_one_mail_and_their_own_notice(
    make_admin, treasurer, cash
):
    first = with_mail(make_admin("courses_manager"), "cursos@example.org")
    second = with_mail(make_admin("administrator"), "cursos@example.org")
    row = enrolment(first)
    treasury.record_manual_payment(row.charge, account=cash, reason=REASON, by=treasurer)
    manual_corrections.revert(Payment.objects.get(), reason=REASON, by=treasurer)
    assert Notice.objects.filter(account__in=[first, second], title=TITLE).count() == 2
    assert OutgoingEmail.objects.filter(template="avis-pagament-anullat").count() == 1
