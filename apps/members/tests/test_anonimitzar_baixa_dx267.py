"""Les dades del perfil d'un exsoci, bloquejades N anys després de la baixa i després anonimitzades
(T-DX-267; P-941, opció A; decisió 120). Va darrere de l'interruptor
`members.left_profile_anonymise_enabled`, apagat: RGPD i irreversible (D2), no s'encén a producció.
La tasca crida el servei d'esborrat que ja hi ha (`privacy.anonymise_person`) amb les mateixes
condicions (`erasure.blockers`). Només dades inventades.
"""

from datetime import date, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import Account
from apps.core import audit, business_settings, charges
from apps.core.models import AuditEntry, Charge, ErasureRequest, LockedIdentity, Person, Setting
from apps.members import privacy, tasks
from apps.members import settings as values
from apps.members.models import Member

from .test_member_requests import (
    account_for,
    change_request,
    make_admin,  # noqa: F401 (fixture)
    make_member,
)

pytestmark = pytest.mark.django_db

TODAY = date(2026, 12, 16)
# Amb el termini inicial de 3 anys, el 16/12/2023 és l'últim dia bloquejat.
OVER = date(2023, 12, 15)  # 3 anys i 1 dia
EXACT = date(2023, 12, 16)  # 3 anys justos: encara bloquejat
UNDER = date(2023, 12, 17)  # 1 dia menys de 3 anys


def switch(on=True):
    Setting.objects.filter(key=values.LEFT_PROFILE_ANONYMISE_ENABLED).update(initial_value=on)


def left(first, left_on, status="left"):
    member = make_member(first, status=status, left_on=left_on)
    account_for(member)
    return member


def run():
    return privacy.anonymise_left_profiles(today=TODAY)


def is_anonymised(member):
    member.person.refresh_from_db()
    return member.person.status == Person.Status.ANONYMISED


def test_the_settings_start_at_3_years_and_switched_off():
    assert values.left_profile_lock_years() == 3
    assert values.left_profile_anonymise_enabled() is False


def test_switched_off_nobody_is_anonymised_and_it_says_so():
    member = left("Aina", date(2015, 1, 1))
    assert run() == {"enabled": False, "anonymised": 0, "skipped": 0}
    assert not is_anonymised(member)
    assert not AuditEntry.objects.filter(action=privacy.LEFT_PROFILE_ANONYMISED).exists()


def test_switched_on_a_member_left_n_years_and_a_day_ago_is_anonymised():
    switch()
    member = left("Bru", OVER)
    account = member.person.accounts.get()
    charge = charges.create_charge(
        member.person, kind=Charge.Kind.FEE, amount_cents=3500, concept="Quota de prova",
        origin="members", by=audit.system("proves"),
    )  # fmt: skip
    charges.record_payment(
        charge, method="transfer", origin="reconciliation", by=audit.system("proves")
    )

    assert run() == {"enabled": True, "anonymised": 1, "skipped": 0}

    assert is_anonymised(member)
    assert member.person.first_name == member.person.anonymous_ref
    assert member.person.contact_email == "" and member.person.last_name == ""
    account.refresh_from_db()
    assert account.status == Account.Status.DISABLED
    # El registre econòmic es queda, i la identitat que hi surt queda bloquejada (xifrada).
    charge.refresh_from_db()
    assert charge.person_id == member.person_id and charge.status == Charge.Status.PAID
    assert LockedIdentity.objects.filter(person=member.person).exists()
    entry = AuditEntry.objects.get(action=privacy.LEFT_PROFILE_ANONYMISED)
    assert entry.actor_kind == AuditEntry.ActorKind.SYSTEM
    assert entry.actor_origin == privacy.LEFT_PROFILE_ORIGIN
    assert entry.target_id == str(member.person_id)
    assert entry.details == {"reference": member.person.anonymous_ref, "lock_years": 3}
    assert AuditEntry.objects.filter(action=audit.Action.ACCOUNT_DISABLED_BY_ERASURE).exists()


@pytest.mark.parametrize("left_on", [EXACT, UNDER])
def test_still_within_the_term_is_untouched(left_on):
    switch()
    member = left("Carla", left_on)
    assert run()["anonymised"] == 0
    assert not is_anonymised(member)


@pytest.mark.parametrize("status", ["active", "pending", "unpaid"])
def test_a_member_who_is_not_left_is_untouched(status):
    """Un soci readmès torna a «pendent»: encara que la data de baixa antiga hi fos, no es toca."""
    switch()
    member = left("Dani", OVER, status=status)
    assert run()["anonymised"] == 0
    assert not is_anonymised(member)


def test_a_left_member_without_a_leave_date_is_untouched():
    switch()
    member = left("Edu", None)
    assert run()["anonymised"] == 0
    assert not is_anonymised(member)


def test_a_pending_request_readmission_or_other_keeps_it():
    switch()
    member = left("Fina", OVER)
    change_request(member)
    assert run()["anonymised"] == 0
    assert not is_anonymised(member)


def test_a_pending_erasure_request_is_left_to_whoever_handles_it():
    switch()
    member = left("Gal", OVER)
    ErasureRequest.objects.create(
        person=member.person,
        requested_by=member.person.accounts.get(),
        channel=ErasureRequest.Channel.WEB,
    )
    assert run()["anonymised"] == 0
    assert not is_anonymised(member)


def test_the_existing_service_conditions_apply_an_open_charge_keeps_it():
    """`erasure.blockers`: amb un càrrec pendent, l'esborrat no s'executa (CA-19.7)."""
    switch()
    member = left("Helena", OVER)
    charges.create_charge(
        member.person, kind=Charge.Kind.FEE, amount_cents=3500, concept="Quota de prova",
        origin="members", by=audit.system("proves"),
    )  # fmt: skip
    assert run() == {"enabled": True, "anonymised": 0, "skipped": 1}
    assert not is_anonymised(member)


def test_it_is_idempotent_an_anonymised_one_is_not_touched_again():
    switch()
    member = left("Iu", OVER)
    assert run()["anonymised"] == 1
    entries = AuditEntry.objects.count()
    assert run() == {"enabled": True, "anonymised": 0, "skipped": 0}
    assert AuditEntry.objects.count() == entries
    assert Member.objects.get(pk=member.pk).status == Member.Status.LEFT


def test_the_term_is_read_from_the_setting(make_admin):  # noqa: F811
    switch()
    member = left("Joana", timezone.localdate() - timedelta(days=3 * 365 + 180))
    business_settings.change(values.LEFT_PROFILE_LOCK_YEARS, 4, make_admin("administrator"))
    assert run()["anonymised"] == 0
    business_settings.change(values.LEFT_PROFILE_LOCK_YEARS, 3, make_admin("administrator"))
    assert run()["anonymised"] == 1
    assert is_anonymised(member)


@pytest.mark.parametrize("years", [0, 1, 2, 7])
def test_the_term_is_between_3_and_6_years_p_1002(make_admin, years):  # noqa: F811
    with pytest.raises(ValidationError):
        business_settings.change(values.LEFT_PROFILE_LOCK_YEARS, years, make_admin("administrator"))
    assert values.left_profile_lock_years() == 3


@pytest.mark.parametrize("years", [3, 6])
def test_3_and_6_years_are_accepted_p_1002(make_admin, years):  # noqa: F811
    business_settings.change(values.LEFT_PROFILE_LOCK_YEARS, years, make_admin("administrator"))
    assert values.left_profile_lock_years() == years


def test_the_daily_task_calls_the_service():
    switch()
    member = left("Lluc", date(2015, 1, 1))
    assert tasks.anonymise_left_profiles.name == "members.anonymise_left_profiles"
    assert tasks.anonymise_left_profiles.queue == tasks.daily_fees.queue
    tasks.anonymise_left_profiles.func(timestamp=0)
    assert is_anonymised(member)
