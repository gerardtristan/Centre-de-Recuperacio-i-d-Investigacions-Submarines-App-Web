# ruff: noqa: F811
"""Decisió 096: cada devolució torna a demanar el codi TOTP, comprovat abans de cridar el
proveïdor o de registrar res. I ningú no resol una devolució d'un càrrec seu ni l'anul·la (P-1274).
Els quatre camins que tornen diners: un pagament, una proposta d'inscripció, una de llicència i una
devolució pendent. Proveïdor fals, sense xarxa. Només dades inventades."""

import html
from uuid import uuid4

import pytest
from django.utils import timezone

from apps.accounts.models import TotpDevice
from apps.accounts.security import ACCOUNT_MAX_FAILURES, TOO_MANY_ATTEMPTS, WRONG_CODE
from apps.accounts.totp import verify_code
from apps.activities import cancellation
from apps.activities.models import RefundProposal
from apps.core.models import AuditEntry, Charge, Payment
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences import services as licences
from apps.licences.models import LicenceRefundProposal
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.payments import refunds
from apps.payments.models import RefundRequest
from apps.payments.providers import base, fake
from apps.payments.tests.test_processing import transit  # noqa: F401 (fixture)
from apps.payments.tests.test_refund_screens import (  # noqa: F401 (fixtures)
    REASON,
    card,
    decision_url,
    enrolment_proposal,
    fresh_code,
    licence_proposal,
    provider,
    refund_url,
    treasurer,
)
from apps.treasury.models import Movement
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
WAYS = ("pagament", "inscripcio", "llicencia", "pendent")
OWN = "Ningú no pot tornar"


@pytest.fixture
def pending(card, make_admin, monkeypatch):
    """Una devolució que es va quedar pendent perquè el proveïdor va fallar."""

    def broken(*args, **kwargs):
        raise base.ProviderError("prova")

    with monkeypatch.context() as patch:
        patch.setattr(fake.FakeProvider, "refund", broken)
        with pytest.raises(base.ProviderError):
            refunds.refund(card, 2000, reason=REASON, key=uuid4(), by=make_admin("treasurer"))
    return RefundRequest.objects.get()


@pytest.fixture(params=WAYS)
def way(request):
    """(adreça, dades sense el codi, el càrrec) de cada camí que torna diners."""
    decide = {"accio": "fes", "reason": REASON}
    if request.param == "pagament":
        payment = request.getfixturevalue("card")
        data = {"amount": "40,00", "reason": REASON, "key": str(uuid4()), "confirma": "1"}
        return refund_url(payment), data, payment.charge
    if request.param == "inscripcio":
        proposal = request.getfixturevalue("enrolment_proposal")
        return decision_url("inscripcio", proposal), decide, proposal.charge
    if request.param == "llicencia":
        proposal = request.getfixturevalue("licence_proposal")
        return decision_url("llicencia", proposal), decide, proposal.licence.charge
    stuck = request.getfixturevalue("pending")
    return decision_url("pendent", stuck), decide, stuck.payment.charge


@pytest.fixture
def calls(monkeypatch):
    """Les crides de devolució que arriben al proveïdor."""
    made, original = [], fake.FakeProvider.refund

    def spy(self, *args, **kwargs):
        made.append(args)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(fake.FakeProvider, "refund", spy)
    return made


def state():
    """Tot el que una devolució podria canviar."""
    models = (Charge, Payment, Movement, RefundRequest, RefundProposal, LicenceRefundProposal)
    return [list(model.objects.order_by("pk").values()) for model in models]


def errors_of(response):
    return response.context["form"].errors


def test_the_right_code_makes_the_refund(way, treasurer, calls):
    url, data, _charge = way
    client = client_for(treasurer)
    assert client.post(url, {**data, "code": fresh_code(client)}).status_code == 302
    assert RefundRequest.objects.get().status == RefundRequest.Status.DONE
    assert len(calls) == 1
    assert Movement.objects.filter(kind=Movement.Kind.REFUND).count() == 1


@pytest.mark.parametrize("bad", ["incorrecte", "buit", "absent", "caducat", "reutilitzat"])
def test_without_a_good_code_nothing_happens(way, treasurer, calls, bad):
    url, data, _charge = way
    client = client_for(treasurer)
    good = fresh_code(client)
    code = {
        "incorrecte": "111111" if good != "111111" else "222222",
        "buit": "",
        "absent": None,
        "caducat": fresh_code(client, steps=-3),
        "reutilitzat": good,
    }[bad]
    if bad == "reutilitzat":  # ja l'ha fet servir, per exemple per entrar
        assert verify_code(TotpDevice.objects.get(account=treasurer), good)
    before = state()

    response = client.post(url, data if code is None else {**data, "code": code})

    assert response.status_code == 200
    assert state() == before and calls == []
    expected = "Aquest camp és obligatori." if bad in ("buit", "absent") else str(WRONG_CODE)
    assert errors_of(response) == {"code": [expected]}
    page = main_of(response.content.decode())
    assert 'aria-invalid="true"' in page and 'name="code"' in page
    assert not code or f'value="{code}"' not in page  # el codi no es torna a mostrar


def test_a_code_serves_for_one_refund_only(treasurer, card, calls):
    client = client_for(treasurer)
    data = {"amount": "10,00", "reason": REASON, "confirma": "1", "code": fresh_code(client)}
    assert client.post(refund_url(card), {**data, "key": str(uuid4())}).status_code == 302
    again = client.post(refund_url(card), {**data, "key": str(uuid4())})
    assert errors_of(again) == {"code": [str(WRONG_CODE)]}
    assert RefundRequest.objects.count() == len(calls) == 1


def test_too_many_wrong_codes_lock_the_account(way, treasurer, calls):
    """V-01: el mateix límit de l'entrada. Bloquejat, ni el codi bo no serveix."""
    url, data, _charge = way
    before, client = state(), client_for(treasurer)
    for _ in range(ACCOUNT_MAX_FAILURES):
        response = client.post(url, {**data, "code": "abc"})
    assert errors_of(response) == {"__all__": [str(TOO_MANY_ATTEMPTS)]}
    treasurer.refresh_from_db()
    assert treasurer.is_locked(timezone.now())
    client = client_for(treasurer)
    client.post(url, {**data, "code": fresh_code(client)})
    assert state() == before and calls == []


def test_a_wrong_code_keeps_the_summary_and_a_good_one_finishes_it(treasurer, card):
    client, key = client_for(treasurer), str(uuid4())
    data = {"amount": "40,00", "reason": REASON, "key": key}
    first = main_of(client.post(refund_url(card), data).content.decode())
    assert 'name="code"' in first and "Aquest camp és obligatori." not in first
    data["confirma"] = "1"
    page = main_of(client.post(refund_url(card), {**data, "code": "000"}).content.decode())
    assert "Confirma la devolució" in page and f'value="{key}"' in page and REASON in page
    assert client.post(refund_url(card), {**data, "code": fresh_code(client)}).status_code == 302


def test_a_missing_reason_does_not_spend_the_code(treasurer, licence_proposal):
    client = client_for(treasurer)
    url, code = decision_url("llicencia", licence_proposal), fresh_code(client)
    response = client.post(url, {"accio": "fes", "reason": " ", "code": code})
    assert list(errors_of(response)) == ["reason"]
    done = client.post(url, {"accio": "fes", "reason": REASON, "code": code})
    assert done.status_code == 302


def test_what_gives_no_money_back_asks_for_no_code(treasurer, licence_proposal, pending):
    client = client_for(treasurer)
    for kind, obj in (("llicencia", licence_proposal), ("pendent", pending)):
        data = {"accio": "descarta", "reason": REASON}
        assert client.post(decision_url(kind, obj), data).status_code == 302


# --- P-1274: ningú no resol una devolució d'un càrrec seu -----------------------------------------


def rejected(charge, by) -> int:
    entries = AuditEntry.objects.filter(action="payments.own_charge_rejected")
    return entries.filter(actor_account=by, target_id=str(charge.pk)).count()


def test_the_screen_refuses_your_own_charge_and_does_not_spend_the_code(way, make_admin, calls):
    url, data, charge = way
    own = make_admin("treasurer", person=charge.person)
    client, before = client_for(own), state()
    response = client.post(url, {**data, "code": fresh_code(client)})
    assert response.status_code == 200
    assert OWN in main_of(html.unescape(response.content.decode()))
    assert state() == before and calls == []
    assert rejected(charge, own) == 1
    assert TotpDevice.objects.get(account=own).last_used_step is None


def service_call(name, request):
    """(la crida del servei, el càrrec) de cada camí, també els que no tornen diners."""
    if name in ("refund", "void"):
        payment = request.getfixturevalue("card")
        if name == "void":
            call = lambda by: refunds.void_charge(payment.charge, reason=REASON, by=by)  # noqa: E731
        else:
            key = uuid4()
            call = lambda by: refunds.refund(payment, 100, reason=REASON, key=key, by=by)  # noqa: E731
        return call, payment.charge
    if name in ("retry", "discard"):
        stuck = request.getfixturevalue("pending")
        payment = stuck.payment
        if name == "discard":
            call = lambda by: refunds.discard(stuck, reason=REASON, by=by)  # noqa: E731
        else:
            call = lambda by: refunds.refund(  # noqa: E731
                payment, 2000, reason=REASON, key=stuck.key, by=by
            )
        return call, payment.charge
    yes = name.endswith("yes")
    if name.startswith("activity"):
        proposal = request.getfixturevalue("enrolment_proposal")
        call = lambda by: cancellation.decide_refund(  # noqa: E731
            proposal, approve=yes, note=REASON, by=by
        )
        return call, proposal.charge
    proposal = request.getfixturevalue("licence_proposal")
    charge = proposal.licence.charge
    if name == "proposal":
        call = lambda by: refunds.refund_proposal(proposal, charge, reason=REASON, by=by)  # noqa: E731
    else:
        call = lambda by: licences.decide_refund(  # noqa: E731
            proposal, approve=yes, note=REASON, actor=by
        )
    return call, charge


@pytest.mark.parametrize(
    "name",
    ["refund", "void", "retry", "discard", "proposal", "activity-yes", "activity-no",
     "licence-yes", "licence-no"],
)  # fmt: skip
def test_each_service_refuses_your_own_charge_and_records_it(name, request, make_admin, calls):
    call, charge = service_call(name, request)
    own, other = make_admin("treasurer", person=charge.person), make_admin("treasurer")
    before = state()
    with pytest.raises(refunds.RefundRejected, match=OWN):
        call(own)
    assert state() == before and calls == []
    assert rejected(charge, own) == 1
    if name != "void":  # el d'una altra persona, com sempre (aquest és pagat: no s'anul·la)
        call(other)
        assert state() != before and rejected(charge, other) == 0
