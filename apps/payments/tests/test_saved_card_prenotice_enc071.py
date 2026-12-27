"""ENC-071 (P-302 B, decisió 131; RN-M05b-20): uns dies abans de cobrar la quota amb la targeta
guardada, un correu diu l'import, el dia i els quatre darrers dígits. Sense l'avís enviat, no es
cobra. Proveïdor fals; només dades inventades."""

# ruff: noqa: F811

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core import business_settings, mail
from apps.core.models import AuditEntry, Charge, OutgoingEmail
from apps.members.models import Member
from apps.members.tests.test_cards import pay
from apps.payments import checkout
from apps.payments.models import PaymentAttempt, SavedCardNotice, SavedCardPreNotice
from apps.payments.providers import fake
from apps.payments.tests.test_preferences import card
from apps.payments.tests.test_saved_card_charge import (  # noqa: F401 (fixtures)
    account,
    announce,
    due,
    fee,
    member,
    saved,
)

pytestmark = pytest.mark.django_db
TODAY = timezone.localdate
DAYS = timedelta


@pytest.fixture(autouse=True)
def switched_on(settings):
    settings.PUBLIC_SITE_URL = "https://socis.example.org"
    settings.SAVED_CARD_AUTO_CHARGE_ENABLED = True
    fake.reset()
    yield
    fake.reset()


def emails():
    return OutgoingEmail.objects.filter(template=checkout.PRENOTICE_TEMPLATE)


def on_day(monkeypatch, day):
    monkeypatch.setattr(checkout.timezone, "localdate", lambda *args: day)


def test_p_302_the_member_is_told_first_and_charged_on_the_day_it_says(saved, fee, monkeypatch):
    day = TODAY() + DAYS(5)  # l'ajust, 5 dies
    due(fee, day)
    assert checkout.send_saved_card_prenotices() == 1
    assert checkout.send_saved_card_prenotices() == 0  # un sol avís

    email = emails().get()
    assert email.to_address == "anna.prova@example.org"
    for part in (f"{day:%d/%m/%Y}", "90,00\xa0€", f"acabada en {saved.last4}", fee.charge.concept):
        assert part in email.body_text
    assert saved.provider_card_id not in email.body_text
    assert "/socis/pagaments/metode/" in email.body_text
    entry = AuditEntry.objects.get(action=checkout.PRENOTICE_QUEUED)
    assert entry.details == {"charge_on": day.isoformat(), "card": saved.pk}

    on_day(monkeypatch, day)
    assert checkout.charge_due_saved_cards() == 0  # encara és a la cua: no s'ha avisat ningú
    monkeypatch.undo()
    mail.deliver(email.pk)
    on_day(monkeypatch, day - DAYS(1))
    assert checkout.charge_due_saved_cards() == 0
    on_day(monkeypatch, day)
    assert checkout.charge_due_saved_cards() == 1
    assert PaymentAttempt.objects.get().amount_cents == fee.charge.amount_cents


def test_without_a_notice_nothing_is_charged_nor_said(saved, fee):
    assert checkout.charge_due_saved_cards() == 0
    with pytest.raises(checkout.NotAnnounced):  # tampoc si es crida el servei directament
        checkout.charge_saved_card(fee.charge, saved)
    assert not PaymentAttempt.objects.exists() and not fake._orders
    assert not SavedCardNotice.objects.exists() and not OutgoingEmail.objects.exists()


@pytest.mark.parametrize(
    "notice",
    [
        lambda: {"status": "failed", "charge_on": TODAY()},
        lambda: {"status": "deferred", "charge_on": TODAY()},
        lambda: {"sent_at": timezone.now(), "charge_on": TODAY()},  # ha sortit tard
        lambda: {"charge_on": TODAY() + DAYS(1)},
        lambda: {"amount_cents": 1},
    ],
    ids=["failed", "deferred", "late", "another-day", "another-amount"],
)
def test_a_notice_of_something_else_does_not_count(saved, fee, notice):
    announce(fee.charge, saved, **notice())
    with pytest.raises(checkout.NotAnnounced):
        checkout.charge_saved_card(fee.charge, saved)
    assert not PaymentAttempt.objects.exists()


def test_the_notice_of_another_card_does_not_count(saved, fee, member):
    old = card(member, provider_card_id="c-vella", status="removed")
    announce(fee.charge, old)
    with pytest.raises(checkout.NotAnnounced):
        checkout.charge_saved_card(fee.charge, saved)
    announce(fee.charge, saved)
    assert checkout.charge_saved_card(fee.charge, saved).status == "in_progress"


def test_another_amount_is_announced_again(saved, fee):
    assert checkout.send_saved_card_prenotices() == 1
    Charge.objects.filter(pk=fee.charge.pk).update(amount_cents=4500)
    assert checkout.send_saved_card_prenotices() == 1
    assert "45,00\xa0€" in emails().latest("pk").body_text
    # Venç avui: el dia que diu deixa els 5 dies d'antelació.
    assert {n.charge_on for n in SavedCardPreNotice.objects.all()} == {TODAY() + DAYS(5)}


@pytest.mark.parametrize("notice", [{"status": "failed"}, {"sent_at": "late"}])
def test_a_notice_that_did_not_arrive_in_time_is_sent_again(saved, fee, notice):
    if notice.get("sent_at"):
        notice = {"sent_at": timezone.now()}
    announce(fee.charge, saved, charge_on=TODAY(), **notice)
    assert checkout.send_saved_card_prenotices() == 1


def test_a_fee_that_would_leave_the_window_is_not_announced(saved, fee):
    due(fee, TODAY() - DAYS(3))  # el dia seria el vuitè després del venciment
    assert checkout.send_saved_card_prenotices() == 0
    due(fee, TODAY() - DAYS(business_settings.get(checkout.WINDOW) - 5))
    assert checkout.send_saved_card_prenotices() == 1


def _expired_by_then(ctx):
    ctx["saved"].expiry_month, ctx["saved"].expiry_year = 1, 2026
    ctx["saved"].save()


@pytest.mark.parametrize(
    "why",
    [
        lambda ctx: setattr(ctx["settings"], "SAVED_CARD_AUTO_CHARGE_ENABLED", False),
        lambda ctx: setattr(ctx["settings"], "PAYMENTS_ENVIRONMENT", "live"),
        lambda ctx: pay(ctx["fee"]),
        lambda ctx: due(ctx["fee"], TODAY() + DAYS(6)),  # demà
        lambda ctx: Member.objects.filter(pk=ctx["member"].pk).update(status="pending"),
        lambda ctx: checkout.start_payment(ctx["fee"].charge, "card", ctx["account"]),
        _expired_by_then,
    ],
    ids=["off", "level-1", "paid", "too-early", "pending-member", "paying-now", "expired"],
)
def test_nothing_that_will_not_be_charged_is_announced(saved, fee, member, account, settings, why):
    settings.PAYMENTS_LIVE_CHARGES_ALLOWED = False
    why({"saved": saved, "fee": fee, "member": member, "account": account, "settings": settings})
    assert checkout.send_saved_card_prenotices() == 0
    assert not emails().exists() and not SavedCardPreNotice.objects.exists()


def test_a_member_without_an_address_is_not_charged(saved, fee, monkeypatch):
    monkeypatch.setattr(checkout.recipients, "email_for", lambda person: "")
    assert checkout.send_saved_card_prenotices() == 0
    assert checkout.charge_due_saved_cards() == 0
    # Passada la finestra, «a revisar», com qualsevol quota que la targeta no cobra.
    due(fee, TODAY() - DAYS(8))
    checkout.charge_due_saved_cards()
    assert SavedCardNotice.objects.get().case == checkout.ARREARS
