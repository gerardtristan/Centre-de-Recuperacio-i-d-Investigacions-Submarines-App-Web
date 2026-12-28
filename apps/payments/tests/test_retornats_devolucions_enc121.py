# ruff: noqa: F811
"""ENC-121 (a) (decisió 134, lot A): «Retornats» i «Devolucions» amb el servei comú de llistats:
cerca, dates i ordre; el que ja hi havia, igual. Només dades inventades."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.activities.models import RefundProposal
from apps.core.models import Charge, Person, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences.models import LicenceRefundProposal
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.members.models import Member
from apps.payments import returns
from apps.payments.models import DirectDebitItem, RefundRequest
from apps.payments.tests.test_processing import transit  # noqa: F401 (fixture)
from apps.payments.tests.test_refund_screens import (  # noqa: F401 (fixtures)
    enrolment_proposal,
    licence_proposal,
)
from apps.payments.tests.test_remittance_settlement import (  # noqa: F401 (fixtures)
    club,
    sent,
    treasurer,
)
from apps.payments.tests.test_remittances import signer, text  # noqa: F401 (fixtures)
from apps.payments.tests.test_returns import collected  # noqa: F401 (fixture)
from apps.treasury.models import Movement
from apps.treasury.references import transfer_reference
from apps.treasury.tests.test_record_income import paid
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
RETURNS = reverse("administration:payments_returns")
REFUNDS = reverse("administration:payments_refunds")


@pytest.fixture
def client(treasurer):
    return client_for(treasurer)


def without(code):
    RolePermission.objects.filter(role__code=Role.Code.TREASURER, permission_code=code).delete()


# --- Retornats -----------------------------------------------------------------------------------


@pytest.fixture
def returned(collected, treasurer):
    """Dos rebuts retornats, el segon més tard."""
    for item, code, day in zip(collected, ("AM04", "MS03"), (10, 20), strict=False):
        returns.register_return(item, "AM04", by=treasurer)
        DirectDebitItem.objects.filter(pk=item.pk).update(
            return_reason_code=code, returned_on=date(2026, 12, day)
        )
    return [item.pk for item in collected[:2]]


def listed(response):
    assert response.status_code == 200
    return [item.pk for item, _can_retry in response.context["pending"]]


def test_1_returns_by_receipt_reason_member_and_amount(client, returned):
    first = DirectDebitItem.objects.select_related("mandate__member__person").get(pk=returned[0])
    member = first.mandate.member
    Person.objects.filter(pk=member.person_id).update(last_name="Güell Inventat")
    Member.objects.filter(pk=member.pk).update(member_number=9753)  # cap rebut no el porta a dins
    cents = f"{first.amount_cents // 100},{first.amount_cents % 100:02d}"
    for wanted in (first.end_to_end_id.lower(), "am04", "9753", "guell"):
        assert listed(client.post(RETURNS, {"ordre": "", "q": wanted})) == [first.pk], wanted
    assert first.pk in listed(client.post(RETURNS, {"ordre": "", "q": cents}))
    without("members.list")  # sense P4, el nom no troba res; el número, sí
    assert listed(client.post(RETURNS, {"ordre": "", "q": "guell"})) == []


def test_1_returns_by_date_and_order(client, returned):
    first, second = returned
    assert listed(client.get(RETURNS)) == [second, first]  # el més recent, primer
    assert listed(client.get(RETURNS, {"ordre": "data"})) == [first, second]
    day = {"des_de": "2026-12-10", "fins_a": "2026-12-10"}
    response = client.get(RETURNS, day)
    assert listed(response) == [first]
    assert "<b>2</b>" in response.content.decode()  # el comptador, sempre del total


def test_enc_132_the_retry_costs_the_same_with_more_rows(client, returned):
    """Sense mandat actiu o sense intents, no; les consultes no creixen amb les files."""
    first, second = returned

    def ask():
        with CaptureQueriesContext(connection) as queries:
            pending = client.get(RETURNS).context["pending"]
        return {item.pk: again for item, again in pending}, len(queries)

    DirectDebitItem.objects.filter(pk=first).update(status="collected")
    shown, one = ask()
    assert shown == {second: True}
    DirectDebitItem.objects.filter(pk=first).update(status="returned")
    shown, two = ask()
    assert shown == {first: True, second: True} and two == one
    mandate = DirectDebitItem.objects.get(pk=first).mandate
    type(mandate).objects.filter(pk=mandate.pk).update(
        status="revoked", revoked_at=timezone.now(), revoked_reason="Prova"
    )
    DirectDebitItem.objects.filter(pk=second).update(attempt_number=returns.max_attempts())
    assert ask()[0] == {first: False, second: False}


def test_the_search_never_registers_a_return(client, collected):
    """El POST de la barra només llegeix, també amb els camps de «Registra el retorn»."""
    form = {"end_to_end_id": collected[0].end_to_end_id, "reason_code": "AM04"}
    assert client.post(RETURNS, {**form, "ordre": "", "q": "cap"}).status_code == 200
    assert not Movement.objects.filter(kind="return").exists()


def test_the_bar_goes_to_the_list_from_the_file_screen(client, returned):
    page = client.post(reverse("administration:payments_returns_file")).content.decode()
    assert f'id="llistat-form" action="{RETURNS}"' in page


# --- Devolucions ---------------------------------------------------------------------------------


def a_refund(payment, by):
    return RefundRequest.objects.create(
        key=uuid4(), payment=payment, amount_cents=payment.amount_cents, reason="Prova",
        channel="bank", requested_by=by,
    )  # fmt: skip


@pytest.fixture
def waiting(enrolment_proposal, licence_proposal, make_person, treasurer):
    """Una fila de cada tipus, menys un càrrec per anul·lar, amb dates diferents."""
    payment = paid(make_person("Pau", "Serra"), amount=123_450)
    Charge.objects.filter(pk=payment.charge_id).update(concept="Curs inventat")
    pending = a_refund(payment, treasurer)
    rows = {
        "inscripcio": (RefundProposal, enrolment_proposal),
        "llicencia": (LicenceRefundProposal, licence_proposal),
        "pendent": (RefundRequest, pending),
    }
    for day, (model, row) in enumerate(rows.values(), start=10):
        at = datetime(2026, 11, day, 23, 30, tzinfo=UTC)  # a Barcelona, l'endemà
        model.objects.filter(pk=row.pk).update(created_at=at)
    return pending


def kinds(response):
    assert response.status_code == 200
    return [row["kind"] for row in response.context["rows"]]


def test_1_refunds_by_charge_amount_reference_and_payer(client, waiting):
    reference = transfer_reference(waiting.payment.charge)
    for wanted, expected in {
        "inventat curs": ["pendent"],
        "1.234,50": ["pendent"],
        reference.replace("-", " "): ["pendent"],
        "soler": ["llicencia"],
        "cap": [],
    }.items():
        assert kinds(client.post(REFUNDS, {"q": wanted})) == expected, wanted
    without("treasury.view")
    assert kinds(client.post(REFUNDS, {"q": reference})) == []
    without("members.list")
    response = client.post(REFUNDS, {"q": "soler"})
    assert kinds(response) == [] and "Soler" not in response.content.decode()


def test_1_refunds_by_date_kind_and_order(client, waiting):
    everything = ["pendent", "llicencia", "inscripcio"]
    assert kinds(client.get(REFUNDS)) == everything  # de la més recent a la més antiga
    assert kinds(client.get(REFUNDS, {"ordre": "data"})) == everything[::-1]
    assert kinds(client.get(REFUNDS, {"ordre": "-import"}))[0] == "pendent"
    assert kinds(client.get(REFUNDS, {"des_de": "2026-11-12", "fins_a": "2026-11-12"})) == [
        "llicencia"
    ]
    assert kinds(client.get(REFUNDS, {"tipus": "inscripcio"})) == ["inscripcio"]
    response = client.get(REFUNDS, {"tipus": "carrec"})
    assert "Cap devolució amb aquests filtres." in response.content.decode()


@pytest.mark.parametrize("order", ["data", "import"])
def test_1_two_refunds_with_the_same_key_never_tie(
    client, licence_proposal, make_person, treasurer, order
):
    """La mateixa clau en dues taules: un empat perdria una fila entre dues pàgines."""
    cents, at = licence_proposal.amount_cents, licence_proposal.created_at
    payment = paid(make_person("Pau", "Serra"), amount=cents)
    RefundRequest.objects.create(
        pk=licence_proposal.pk, key=uuid4(), payment=payment, amount_cents=cents, reason="Prova",
        channel="bank", requested_by=treasurer,
    )  # fmt: skip
    RefundRequest.objects.update(created_at=at)
    found = kinds(client.get(REFUNDS, {"ordre": order}))
    assert len(found) == 2 and kinds(client.get(REFUNDS, {"ordre": f"-{order}"})) == found[::-1]


def test_the_refunds_make_the_same_queries_with_more_rows(client, waiting, make_person):
    with CaptureQueriesContext(connection) as few:
        client.get(REFUNDS)
    for number in range(5):
        a_refund(paid(make_person("Pau", f"Serra {number}"), amount=1000), waiting.requested_by)
    with CaptureQueriesContext(connection) as many:
        assert len(kinds(client.get(REFUNDS))) == 8
    assert len(many) == len(few)
