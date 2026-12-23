"""ENC-011: les llicències del 06 a l'exportació i a l'esborrat RGPD (M06-8, M06-12; L-M06-06;
decisions 028 i 058, punt 7). Soci, no soci i convidat. Només dades inventades."""

import datetime
import json

import pytest
from django.core.serializers.json import DjangoJSONEncoder

from apps.activities.tests.helpers import a_member, a_personal_account
from apps.core import audit, business_settings, charges, erasure, events
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Event, LegalText, LockedIdentity, Payment, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences import guests, prices, services
from apps.licences.filing import mark_active, mark_filed
from apps.licences.models import Licence, LicenceRefundProposal
from apps.licences.services import cancel, declare_existing, request
from apps.treasury import services as treasury

D = datetime.date
TODAY = D(2027, 3, 15)
SYSTEM = audit.system("proves-enc-011")
NUMBER = "FED-PROVA-0001"
REASON = "Motiu personal (inventat)"
NEUTRAL = "Esborrat RGPD de la persona."


@pytest.fixture
def options(monkeypatch):
    values = {services.NON_MEMBERS_ENABLED: True}
    real_get = business_settings.get
    monkeypatch.setattr(
        business_settings, "get", lambda key, at=None: values.get(key, real_get(key, at))
    )


@pytest.fixture
def priced(annual, price_setter):
    prices.add_price(
        annual, federation_cost_cents=9000, non_member_surcharge_cents=2000,
        valid_from=D(2027, 1, 1), note="Tarifa inventada", actor=price_setter,
    )  # fmt: skip
    return annual


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(Role.Code.SECRETARY)


@pytest.fixture
def administrator(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def pay(licence):
    payment = charges.record_payment(
        licence.charge, method=Payment.Method.CARD, origin="provider", by=SYSTEM
    )
    treasury.record_income(payment, origin="provider", by=SYSTEM)
    events.deliver(Event.objects.get(payload__charge=licence.charge_id).pk)
    licence.refresh_from_db()
    return payment


def section(person):
    return core_privacy.export_person(person)["llicencies"]


def test_the_export_has_own_licences_and_requests_and_nobody_elses(options, priced, secretary):
    member = a_member()
    licence = request(member.person, priced, actor=member, today=TODAY)
    pay(licence)
    mark_active(licence, NUMBER, actor=secretary, today=TODAY)
    other = a_personal_account()
    request(other.person, priced, actor=other, today=TODAY)

    (row,) = section(member.person)["llicencies"]
    assert (row["tipus"], row["estat"], row["origen"], row["preu_centims"]) == (
        priced.name, "Vigent", "Del club", 9000,
    )  # fmt: skip
    assert (row["numero_federatiu"], row["inici"]) == (NUMBER, TODAY)
    (requested,) = section(other.person)["llicencies"]
    assert (requested["estat"], requested["preu_centims"]) == ("Sol·licitada", 11000)
    assert NUMBER not in json.dumps(section(other.person), cls=DjangoJSONEncoder)


def test_l_m06_06_member_licence_is_anonymised_and_its_charge_and_payment_are_kept(
    options, priced, secretary, administrator
):
    member = a_member()
    licence = request(member.person, priced, actor=member, today=TODAY)
    payment = pay(licence)
    mark_active(licence, NUMBER, actor=secretary, today=TODAY)

    person = core_privacy.anonymise_person(member.person, by=administrator)
    licence.refresh_from_db()
    payment.refresh_from_db()
    assert (licence.person_id, licence.status, licence.federation_number) == (
        person.pk, "active", "",
    )  # fmt: skip
    assert (licence.charge.status, licence.charge.person_id) == ("paid", person.pk)
    assert payment.charge_id == licence.charge_id and not hasattr(payment, "cancellation")
    assert LockedIdentity.objects.filter(person=person).exists()  # bloquejat, no esborrat


def test_non_member_reasons_and_declared_number_are_neutral_and_the_proposal_kept(
    options, priced, secretary, administrator
):
    account = a_personal_account()
    licence = request(account.person, priced, actor=account, today=TODAY)
    pay(licence)
    cancel(licence, REASON, actor=secretary)
    declared = declare_existing(
        account.person, priced, federation_number=NUMBER, expires_on=D(2027, 12, 31),
        actor=account, today=TODAY,
    )  # fmt: skip
    assert REASON in {n["text"] for n in core_privacy.admin_notes(account.person)}
    other = a_personal_account()
    theirs = request(other.person, priced, actor=other, today=TODAY)
    cancel(theirs, REASON, actor=secretary)

    person = core_privacy.anonymise_person(account.person, by=administrator)
    licence.refresh_from_db()
    declared.refresh_from_db()
    theirs.refresh_from_db()
    assert (licence.status, licence.cancellation_reason) == ("cancelled", NEUTRAL)
    assert declared.federation_number == ""
    proposal = LicenceRefundProposal.objects.get(licence=licence)
    assert (proposal.status, proposal.amount_cents, proposal.reason) == ("proposed", 11000, NEUTRAL)
    assert licence.charge.status == "paid"
    entry = AuditEntry.objects.get(action=services.ACTION_CANCELLED, target_id=str(licence.pk))
    assert entry.reason == person.anonymous_ref
    assert theirs.cancellation_reason == REASON  # la d'una altra persona no es toca


def test_guest_licence_is_exported_and_anonymised(options, priced, administrator):
    if not LegalText.objects.filter(kind="privacy").exists():
        LegalText.objects.create(kind="privacy", version=1, content="Política inventada.")
    data = {
        "first_name": "Mar", "last_name": "Convidada", "contact_email": "mar@example.org",
        "birth_date": D(1990, 5, 1), "accept_privacy": True,
    }  # fmt: skip
    licence = guests.request_as_guest(priced, data, today=TODAY)
    (row,) = section(licence.person)["llicencies"]
    assert (row["estat"], row["preu_centims"]) == ("Sol·licitada", 11000)
    pay(licence)

    person = core_privacy.anonymise_person(licence.person, by=administrator)
    licence.refresh_from_db()
    assert (licence.person_id, licence.status) == (person.pk, Licence.Status.PAID)
    assert person.first_name == person.anonymous_ref
    assert licence.charge.status == "paid"
    assert LockedIdentity.objects.filter(person=person).exists()


def test_enc063_the_cancellation_reason_leaves_the_log_of_the_charge(
    options, priced, secretary, administrator
):
    """P-1138 B (decisió 131): cancel·lar una llicència sense pagar copia el motiu al càrrec."""
    member = a_member()
    licence = request(member.person, priced, actor=member, today=TODAY)
    cancel(licence, REASON, actor=secretary)

    person = core_privacy.anonymise_person(member.person, by=administrator)
    entry = AuditEntry.objects.get(
        action="charges.status_changed", target_id=str(licence.charge_id)
    )
    assert (entry.new_value, entry.reason) == ("cancelled", person.anonymous_ref)
    assert not AuditEntry.objects.filter(reason=REASON).exists()


# --- P-1041 A (decisió 131): una llicència que la federació encara no ha emès --------------------


def test_p1041_a_paid_or_filed_licence_holds_the_erasure_until_it_is_issued(
    options, priced, secretary, administrator
):
    member = a_member()
    person = member.person
    licence = request(person, priced, actor=member, today=TODAY)
    pay(licence)
    pending, _created = erasure.request_erasure(person, by=member)
    (why,) = erasure.blockers(person)  # pagada: el càrrec ja no l'atura
    assert "la federació encara no ha emès" in why
    with pytest.raises(erasure.ErasureNotAllowed):
        erasure.approve(pending, by=administrator)
    pending.refresh_from_db()
    assert pending.status == "pending"

    mark_filed(licence, actor=secretary, today=TODAY)
    assert erasure.blockers(person) == [why]
    assert erasure.blockers(a_member("Una altra").person) == []

    mark_active(licence, NUMBER, actor=secretary, today=TODAY)
    assert erasure.blockers(person) == []
    erasure.approve(pending, by=administrator)
    licence.refresh_from_db()
    assert (pending.status, licence.federation_number) == ("executed", "")


def test_p1041_cancelling_the_licence_also_releases_the_erasure(options, priced, secretary):
    member = a_member()
    licence = request(member.person, priced, actor=member, today=TODAY)
    pay(licence)
    assert len(erasure.blockers(member.person)) == 1
    cancel(licence, REASON, actor=secretary)
    assert erasure.blockers(member.person) == []
