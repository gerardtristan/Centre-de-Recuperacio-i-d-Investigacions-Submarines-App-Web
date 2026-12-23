"""ENC-061 (L-M05a-05): la baixa d'un soci revoca el mandat amb el motiu «baixa», quan té efecte i a
la mateixa transacció. Una quota pendent continua devent-se, però ja no entra a cap remesa. ENC-071
(P-1224): la targeta guardada s'esborra igual. Només dades inventades."""

import datetime

import pytest
from django.db import transaction

from apps.core import charges
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Charge, OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import member_requests, services
from apps.members.models import Member, MemberRequest
from apps.payments import attempts, cards, mandates, preferences, remittances
from apps.payments.models import CardSetup, FeePaymentPreference, SavedCard, SepaMandate
from apps.payments.providers import base, fake
from apps.payments.tests.test_mandate_revoked_after_remittance import (  # noqa: F401 (fixtures)
    NOTICE,
    built,
    club,
    send,
    treasurer,
)
from apps.payments.tests.test_preferences import card, prefer
from apps.payments.tests.test_remittances import (  # noqa: F401 (fixtures)
    collection_date,
    iban,
    new_member,
    signer,
    text,
)

pytestmark = pytest.mark.django_db
S = SepaMandate.Status
REVOKED = "payments.mandate.revoked"


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(Role.Code.SECRETARY)


@pytest.fixture
def fee(signer, text):  # noqa: F811
    """Un soci actiu amb la domiciliació, el mandat actiu i una quota que venç avui."""
    return new_member(1, signer=signer, text=text)


def leave(member, by, effective_on=None):
    request = member_requests.request_leave(member, by=by, reason="Canvi de ciutat (inventat).")
    return member_requests.approve_leave(
        request, by=by, effective_on=effective_on or services.local_today()
    )


def proposal():
    selection = remittances.preview(collection_date())
    return [f.pk for f, _m in selection.included], {str(why) for _f, why in selection.excluded}


def test_l_m05a_05_leaving_revokes_the_mandate_and_the_fee_leaves_the_proposal(fee, secretary):
    assert proposal() == ([fee.pk], set())
    leave(fee.member, secretary)

    mandate = SepaMandate.objects.get()
    assert (mandate.status, mandate.revoked_reason) == (S.REVOKED, "baixa")
    assert mandate.revoked_by == secretary and mandate.revoked_at is not None
    entry = AuditEntry.objects.get(action=REVOKED)
    assert (entry.actor_account, entry.reason) == (secretary, "baixa")
    assert entry.details == {"reference": mandate.reference}
    assert FeePaymentPreference.objects.get().method == "pay_each_time"

    # La quota es continua devent i es pot pagar d'una altra manera, però no amb una remesa.
    assert proposal() == ([], {"Sense mandat actiu"})
    fee.charge.refresh_from_db()
    assert fee.charge.status == Charge.Status.PENDING
    assert attempts.create_attempt(fee.charge, "card").pk
    # «Has revocat el mandat…» no seria veritat: només rep el correu de la baixa.
    assert set(OutgoingEmail.objects.values_list("template", flat=True)) == {"baixa-efectiva"}


def test_a_scheduled_leave_revokes_it_that_day_and_keeps_who_approved_it(
    fee, secretary, monkeypatch
):
    day = services.local_today() + datetime.timedelta(days=3)
    leave(fee.member, secretary, effective_on=day)
    assert SepaMandate.objects.get().status == S.ACTIVE

    monkeypatch.setattr(services.timezone, "localdate", lambda *args: day)
    assert len(member_requests.apply_due_leaves(day)) == 1
    mandate = SepaMandate.objects.get()
    assert (mandate.status, mandate.revoked_by) == (S.REVOKED, secretary)
    assert AuditEntry.objects.get(action=REVOKED).actor_account == secretary


def test_rn_m05a_09_a_receipt_at_the_bank_is_left_alone_and_the_treasurer_is_told(
    built,  # noqa: F811
    treasurer,  # noqa: F811
    secretary,
):
    remittance, member = built
    send(remittance, treasurer)
    leave(member, secretary)
    assert OutgoingEmail.objects.filter(template=NOTICE).count() == 1
    remittance.refresh_from_db()
    assert remittance.status == "sent_to_bank"
    assert set(remittance.items.values_list("status", flat=True)) == {"included"}


def test_if_the_mandate_cannot_be_revoked_there_is_no_leave(fee, secretary, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError

    monkeypatch.setattr(mandates, "_revoke", fail)
    with pytest.raises(RuntimeError):
        leave(fee.member, secretary)
    assert Member.objects.get(pk=fee.member_id).status == Member.Status.ACTIVE
    assert SepaMandate.objects.get().status == S.ACTIVE


def test_leaving_without_a_mandate_changes_nothing_here(secretary):
    leave(new_member(2, mandate=False).member, secretary)
    assert not FeePaymentPreference.objects.exists()
    assert not AuditEntry.objects.filter(action=REVOKED).exists()


def test_l_m05a_06_the_erasure_still_blocks_it_without_revoking_it_first(fee, make_admin):  # noqa: F811
    admin = make_admin(Role.Code.ADMINISTRATOR)
    charges.cancel(fee.charge, "Prova inventada", by=admin)
    core_privacy.anonymise_person(fee.member.person, by=admin)
    mandate = SepaMandate.objects.get()
    assert (mandate.status, mandate.revoked_at) == (S.BLOCKED, None)
    assert not AuditEntry.objects.filter(action=REVOKED).exists()


def test_a_readmitted_member_signs_a_new_mandate_and_the_old_one_does_not_return(
    fee,
    secretary,
    signer,  # noqa: F811
    text,  # noqa: F811
):
    leave(fee.member, secretary)
    member = Member.objects.get(pk=fee.member_id)
    join = MemberRequest.objects.create(
        kind=MemberRequest.Kind.JOIN,
        person=member.person,
        requested_type=member.type,
        channel=MemberRequest.Channel.WEB,
    )
    today = services.local_today()
    member = services._readmit(member, join, by=secretary, effective_on=today)
    member = services._change_status(member, Member.Status.ACTIVE, by=secretary, effective_on=today)
    assert preferences.active_mandate(member) is None

    new = mandates.create_mandate(
        member, iban=iban(1), holder_name="Titular Prova", holder_is_member=True,
        legal_text=text, account=signer, creditor_identifier="ES00ZZZ00000000", evidence={},
    )  # fmt: skip
    old = SepaMandate.objects.exclude(pk=new.pk).get()
    assert (new.reference[-3:], old.status, old.revoked_reason) == ("M02", S.REVOKED, "baixa")


# --- P-1224 A (decisió 131): la targeta guardada, com el mandat ---


@pytest.fixture
def carded(signer, settings):  # noqa: F811
    settings.PUBLIC_SITE_URL = "https://socis.example.org"
    member = new_member(3, mandate=False).member
    saved = card(member, provider_card_id="ref-opaca-inventada")
    prefer(member, signer, "saved_card", saved_card=saved)
    return member


def removed():
    return AuditEntry.objects.get(action=cards.REMOVED)


def test_p_1224_leaving_removes_the_saved_card(carded, secretary):
    leave(carded, secretary)
    assert SavedCard.objects.get().status == "removed"
    assert (removed().actor_account, removed().reason) == (secretary, "baixa")
    assert "ref-opaca-inventada" not in str((removed().details, removed().target_id))
    assert FeePaymentPreference.objects.get().method == "pay_each_time"
    assert set(OutgoingEmail.objects.values_list("template", flat=True)) == {"baixa-efectiva"}


def test_a_scheduled_leave_removes_it_that_day(carded, secretary, monkeypatch):
    day = services.local_today() + datetime.timedelta(days=3)
    leave(carded, secretary, effective_on=day)
    assert SavedCard.objects.get().status == "active"
    monkeypatch.setattr(services.timezone, "localdate", lambda *args: day)
    member_requests.apply_due_leaves(day)
    assert SavedCard.objects.get().status == "removed"
    assert removed().actor_account == secretary


def test_a_card_still_being_saved_is_not_kept_after_leaving(carded, secretary, signer):  # noqa: F811
    cards.start_setup(carded, signer)
    setup = CardSetup.objects.get()
    leave(carded, secretary)
    # El banc la confirma després de la baixa: no se'n guarda cap i queda «a revisar».
    fake.FakeProvider().notification(setup.provider_order_id, base.PAID)
    state = fake.FakeProvider().get_order(setup.provider_order_id)
    with transaction.atomic():
        assert "ja tancada" in cards.settle_setup(setup, state)
    assert list(SavedCard.objects.values_list("status", flat=True)) == ["removed"]


def test_the_erasure_of_an_active_member_removes_it_too(carded, make_admin):  # noqa: F811
    admin = make_admin(Role.Code.ADMINISTRATOR)
    charges.cancel(Charge.objects.get(), "Prova inventada", by=admin)
    core_privacy.anonymise_person(carded.person, by=admin)
    assert SavedCard.objects.get().status == "removed"
    assert removed().actor_account == admin
