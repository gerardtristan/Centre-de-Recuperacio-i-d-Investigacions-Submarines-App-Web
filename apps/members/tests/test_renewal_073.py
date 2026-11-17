"""Avís previ i pas a simpatitzant en renovar (T-M01-43; 073, 079 i 085; RN-M01-73, RN-M01-93;
CA-M01-69 i CA-M01-70). Dates passades: el canvi de tipus no admet una data efectiva futura.
Només dades inventades."""

from datetime import date, datetime

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.core import audit
from apps.core.models import AuditEntry, Charge, OutgoingEmail
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import cards, fees
from apps.members import member_requests as mr
from apps.members.models import AnnualFee, MemberCard, MemberRequest, MembershipType
from apps.members.services import TYPE_CHANGED

from .test_downgrade_073 import downgrade_request, pay_annual_fee
from .test_member_requests import leave_request, make_member

RS = MemberRequest.Status
PAID = timezone.make_aware(datetime(2025, 3, 10, 12))  # renovació: 10/03/2026
RENEWAL = date(2026, 3, 10)


def full_member(first="Pere", **fields):
    member = make_member(first, type_code="full", **fields)
    pay_annual_fee(member, PAID)
    return member


def notices():
    return OutgoingEmail.objects.filter(template=fees.RENEWAL_NOTICE_TEMPLATE)


def price(code):
    return MembershipType.objects.get(code=code).annual_fee_cents


# --- CA-M01-70: avís un mes abans, una sola vegada i abans de la quota ----------------------


@pytest.mark.django_db
class TestNotice:
    def test_sent_the_same_day_of_the_previous_month_once(self):
        member = full_member()
        assert fees.send_renewal_notices(date(2026, 2, 9)) == 0
        assert fees.send_renewal_notices(date(2026, 2, 10)) == 1
        (email,) = notices()
        assert email.to_address == member.person.contact_email
        assert "10/03/2026" in email.body_text
        assert "Canvi de tipus" in email.body_text
        # La tasca torna a córrer (el mateix dia i l'endemà): cap avís més.
        assert fees.send_renewal_notices(date(2026, 2, 10)) == 0
        assert fees.send_renewal_notices(date(2026, 2, 11)) == 0
        assert notices().count() == 1

    def test_a_missed_day_is_recovered_before_the_fee_is_generated(self):
        full_member()
        assert fees.send_renewal_notices(date(2026, 2, 20)) == 1

    def test_comes_before_the_renewal_fee_and_never_after_it(self):
        member = full_member()
        assert fees.generate_due_fees(date(2026, 2, 10)) == []  # l'avís arriba abans
        fees.generate_due_fees(date(2026, 2, 23))  # quota generada sense avís
        assert AnnualFee.objects.filter(member=member).count() == 2
        assert fees.send_renewal_notices(date(2026, 2, 24)) == 0

    def test_accepted_downgrade_is_mentioned(self):
        member = full_member()
        downgrade_request(member, status=RS.APPROVED)
        fees.send_renewal_notices(date(2026, 2, 10))
        assert "passaràs a simpatitzant" in notices().get().body_text

    @pytest.mark.parametrize("case", ["supporter", "unpaid", "pending_leave", "scheduled_leave"])
    def test_who_does_not_receive_it_rn_m01_93(self, case):
        member = full_member()
        if case == "supporter":
            member.type = MembershipType.objects.get(code="supporter")
            member.save(update_fields=["type"])
        elif case == "unpaid":
            member.status = "unpaid"
            member.save(update_fields=["status"])
        elif case == "pending_leave":
            leave_request(member)
        else:
            leave = leave_request(member)
            MemberRequest.objects.filter(pk=leave.pk).update(
                status=RS.APPROVED, effective_on=date(2026, 6, 1)
            )
        assert fees.send_renewal_notices(date(2026, 2, 10)) == 0

    def test_end_of_month_and_configurable_months(self):
        assert fees.months_before(date(2026, 3, 31), 1) == date(2026, 2, 28)
        assert fees.months_before(date(2026, 1, 15), 1) == date(2025, 12, 15)
        full_member()
        with override_settings(MEMBER_RENEWAL_NOTICE_MONTHS=2):
            assert fees.send_renewal_notices(date(2026, 1, 10)) == 1


# --- CA-M01-69: en renovar, quota i tipus de simpatitzant -----------------------------------


@pytest.mark.django_db
class TestRenewal:
    def accepted(self):
        member = full_member()
        cards.issue_card(member, by=audit.system("proves"))
        change = downgrade_request(member, status=RS.APPROVED)
        return member, change

    def test_renewal_fee_is_priced_with_the_requested_type(self):
        member, change = self.accepted()
        (fee,) = fees.generate_due_fees(date(2026, 2, 23))
        assert fee.charge.amount_cents == price("supporter") != price("full")
        assert fee.due_on == RENEWAL
        change.refresh_from_db()
        assert change.renewal_fee == fee
        member.refresh_from_db()
        assert member.type.code == "full"  # fins a la renovació, res no canvia

    def test_type_changes_on_the_renewal_day_with_history_audit_and_new_card(self):
        member, change = self.accepted()
        old_card = cards.active_card(member)
        fees.generate_due_fees(date(2026, 2, 23))
        assert mr.apply_due_downgrades(date(2026, 3, 9)) == []
        assert mr.apply_due_downgrades(RENEWAL) == [change]
        member.refresh_from_db()
        assert member.type.code == "supporter"
        history = member.status_changes.get(to_type__code="supporter")
        assert (history.from_type.code, history.effective_on) == ("full", RENEWAL)
        assert AuditEntry.objects.filter(action=TYPE_CHANGED, target_id=str(member.pk)).exists()
        change.refresh_from_db()
        assert change.effective_on == RENEWAL and mr.accepted_downgrade(member) is None
        old_card.refresh_from_db()
        assert old_card.revoked_at is not None
        assert MemberCard.objects.filter(member=member, revoked_at__isnull=True).count() == 1
        # La quota del període anterior no es toca: cap devolució ni anul·lació.
        previous = AnnualFee.objects.get(member=member, period=2025)
        assert previous.charge.status == Charge.Status.PAID
        # Idempotent: tornar-la a córrer no fa res més.
        assert mr.apply_due_downgrades(date(2026, 3, 11)) == []
        assert member.status_changes.filter(to_type__code="supporter").count() == 1

    def test_without_a_downgrade_the_renewal_keeps_the_full_price(self):
        member = full_member()
        (fee,) = fees.generate_due_fees(date(2026, 2, 23))
        assert fee.charge.amount_cents == price("full")
        assert mr.apply_due_downgrades(RENEWAL) == []
        member.refresh_from_db()
        assert member.type.code == "full"

    def test_accepted_after_the_fee_is_generated_regenerates_it_085_t5(self, make_admin):  # noqa: F811
        member = full_member()
        (old,) = fees.generate_due_fees(date(2026, 2, 23))
        change = downgrade_request(member)
        mr.approve_type_change(change, by=make_admin("secretary"))
        old.charge.refresh_from_db()
        assert old.charge.status == Charge.Status.CANCELLED
        change.refresh_from_db()
        new = change.renewal_fee
        assert (new.charge.amount_cents, new.due_on, new.period) == (
            price("supporter"),
            old.due_on,
            old.period,
        )
        assert new.charge.status == Charge.Status.PENDING

    def test_fee_already_in_payment_is_not_regenerated(self, make_admin):  # noqa: F811
        from apps.payments import attempts

        member = full_member()
        (old,) = fees.generate_due_fees(date(2026, 2, 23))
        attempts.create_attempt(old.charge, "card")
        change = downgrade_request(member)
        mr.approve_type_change(change, by=make_admin("secretary"))
        old.charge.refresh_from_db()
        assert old.charge.status == Charge.Status.PENDING
        change.refresh_from_db()
        assert change.renewal_fee is None
        assert AuditEntry.objects.filter(action=mr.RENEWAL_FEE_IN_PROCESS).exists()
