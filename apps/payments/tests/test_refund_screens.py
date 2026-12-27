# ruff: noqa: F811
"""Pantalles de devolucions del tresorer (ENC-002; T-M05b-13, T-M02-15 i T-M06-12; decisió 095).
Un criteri d'acceptació per prova. Proveïdor fals, sense xarxa. Només dades inventades."""

from datetime import timedelta
from uuid import uuid4

import pyotp
import pytest
from django.contrib.auth import SESSION_KEY
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import TotpDevice
from apps.accounts.totp import secret_of
from apps.activities import cancellation
from apps.activities.models import RefundProposal
from apps.activities.tests.helpers import BEFORE_DEADLINE, an_open_outing
from apps.activities.tests.test_cancellation import enrol, pay
from apps.core import audit
from apps.core.models import Charge, Department, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.models import Licence, LicenceRefundProposal
from apps.licences.services import cancel as cancel_licence
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.payments import refund_views
from apps.payments.models import Receipt, RefundRequest
from apps.payments.providers import base, fake
from apps.payments.tests.test_processing import transit  # noqa: F401 (fixture)
from apps.treasury.models import Movement
from apps.treasury.tests.test_record_income import paid, record
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
MANAGEMENT_ROLES = [code for code in R.values if code not in ("member", "visitor", "guest")]
LIST = reverse("administration:payments_refunds")
SYSTEM = audit.system("proves-enc-002")
REASON = "Activitat anul·lada pel club (prova)"


def general():
    return Department.objects.get(name=Department.GENERAL)


@pytest.fixture(autouse=True)
def provider():
    fake.reset()
    yield
    fake.reset()


@pytest.fixture
def treasurer(make_admin):
    return make_admin(R.TREASURER)


@pytest.fixture
def card(make_person, transit):
    """Una inscripció de 120,00 € pagada amb targeta, amb l'ingrés a la 04."""
    payment = paid(make_person("Pau", "Serra"), amount=12_000)
    record(payment)
    return payment


def refund_url(payment):
    return reverse("administration:payments_refund", kwargs={"payment_id": payment.pk})


def fresh_code(client, steps=0):
    """Un codi TOTP vàlid del compte del client, com si encara no n'hagués fet servir cap."""
    device = TotpDevice.objects.get(account=client.session[SESSION_KEY])
    TotpDevice.objects.filter(pk=device.pk).update(last_used_step=None)
    return pyotp.TOTP(secret_of(device)).at(timezone.now() + timedelta(seconds=30 * steps))


def post_refund(client, payment, amount, key=None):
    """El pas de confirmar del formulari (ENC-002b): l'únic que torna diners."""
    data = {"amount": amount, "reason": REASON, "key": str(key or uuid4()), "confirma": "1"}
    return client.post(refund_url(payment), {**data, "code": fresh_code(client)})


def decision_url(kind, obj):
    return reverse("administration:payments_refund_decision", kwargs={"kind": kind, "pk": obj.pk})


@pytest.fixture
def enrolment_proposal(make_admin):
    """Inscripció pagada amb el proveïdor fals i cancel·lada pel participant (CA-M02-14)."""
    row, account = enrol(an_open_outing(make_admin(R.COURSES_MANAGER)))
    pay(row, account)
    return cancellation.cancel_enrolment(row, by=account, reason=REASON, now=BEFORE_DEADLINE)


@pytest.fixture
def licence_proposal(make_licence, make_person, transit, make_admin):
    """Llicència pagada amb targeta (ingrés a la 04) i cancel·lada (CA-M06-13)."""
    payment = paid(make_person("Marta", "Soler"), kind="licence", department=general())
    record(payment)
    licence = make_licence(
        person=payment.charge.person, status=Licence.Status.PAID, charge=payment.charge
    )
    cancel_licence(licence, "Es dona de baixa (prova)", actor=make_admin(R.SECRETARY))
    return LicenceRefundProposal.objects.get(licence=licence)


# --- (1) Només el tresorer (B5) ------------------------------------------------------------------


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_1_only_b5_opens_the_list_and_the_refund(make_admin, card, role):
    client = client_for(make_admin(role))
    expected = 200 if role in (R.TREASURER, R.ADMINISTRATOR) else 404  # RN-RP-23
    assert client.get(LIST).status_code == expected
    assert client.get(refund_url(card)).status_code == expected


def test_1_the_button_on_the_payments_list_is_only_for_b5(make_admin, enrolment_proposal):
    # L'inscripció pagada té un intent pagat; la proposta no canvia el càrrec (continua «pagat»).
    url = reverse("administration:payments_list")
    treasurer_page = main_of(client_for(make_admin(R.TREASURER)).get(url).content.decode())
    admin = make_admin(R.ADMINISTRATOR, without=["payments.refund"])
    admin_page = main_of(client_for(admin).get(url).content.decode())
    assert "Torna els diners" in treasurer_page
    assert "Torna els diners" not in admin_page  # B6 sense B5


# --- (2) i (3) Un moviment nou, mai més del cobrat -----------------------------------------------


def test_2_a_partial_refund_is_a_new_movement_and_the_income_does_not_change(treasurer, card):
    income = Movement.objects.get(payment=card, kind=Movement.Kind.INCOME)
    before = set(Movement.objects.values_list("pk", "amount_cents"))

    client = client_for(treasurer)
    response = post_refund(client, card, "40,00")

    assert response.status_code == 302
    new = set(Movement.objects.values_list("pk", "amount_cents")) - before
    assert len(new) == 1 and Movement.objects.get(pk=new.pop()[0]).kind == Movement.Kind.REFUND
    assert Movement.objects.get(pk=income.pk).amount_cents == income.amount_cents == 12_000
    assert Charge.objects.get(pk=card.charge_id).status == Charge.Status.PAID  # parcial
    page = main_of(client.get(refund_url(card)).content.decode())
    assert "Devolució feta: 40,00" in page and "80,00" in page  # queda per tornar
    assert ">Torna als pagaments</a>" in page and ">Torna</a>" not in page  # ENC-038


def test_3_no_more_than_what_was_paid(treasurer, card):
    response = post_refund(client_for(treasurer), card, "120,01")
    assert response.status_code == 200
    assert (
        "La suma de les devolucions passaria de l&#x27;import cobrat." in response.content.decode()
    )
    assert not RefundRequest.objects.exists()
    assert not Movement.objects.filter(kind=Movement.Kind.REFUND).exists()


def test_3_once_all_is_refunded_there_is_no_form(treasurer, card):
    post_refund(client_for(treasurer), card, "120,00")
    page = main_of(client_for(treasurer).get(refund_url(card)).content.decode())
    assert "ja no queda res per tornar" in page and 'name="amount"' not in page
    assert Charge.objects.get(pk=card.charge_id).status == Charge.Status.CANCELLED


# --- (4) Tornar a enviar el formulari no fa una segona devolució ---------------------------------


def test_4_resubmitting_the_same_form_refunds_once(treasurer, card):
    key = uuid4()
    client = client_for(treasurer)
    assert post_refund(client, card, "30,00", key).status_code == 302
    assert post_refund(client, card, "30,00", key).status_code == 302
    assert RefundRequest.objects.get().amount_cents == 3000
    assert Movement.objects.filter(kind=Movement.Kind.REFUND).count() == 1


def test_4_a_proposal_done_twice_refunds_once(treasurer, enrolment_proposal):
    client = client_for(treasurer)
    url = decision_url("inscripcio", enrolment_proposal)
    data = {"accio": "fes", "reason": REASON, "code": fresh_code(client)}
    assert client.post(url, data).status_code == 302
    assert client.post(url, data).status_code == 302  # doble clic (096): el mateix resultat
    assert client.get(url).status_code == 404  # ja no oberta
    assert RefundRequest.objects.count() == 1


# --- (5) De cap a cap: inscripció pagada → cancel·lada → proposta → devolució → rebut anul·lat ----


def test_5_enrolment_proposal_done_cancels_the_charge_and_the_receipt(
    treasurer, enrolment_proposal
):
    client = client_for(treasurer)
    listed = main_of(client.get(LIST).content.decode())
    assert "1 proposta de devolució" in listed and "Inscripció" in listed

    response = client.post(
        decision_url("inscripcio", enrolment_proposal),
        {"accio": "fes", "reason": REASON, "code": fresh_code(client)},
    )

    assert response.status_code == 302
    enrolment_proposal.refresh_from_db()
    assert enrolment_proposal.status == RefundProposal.Status.DONE
    assert enrolment_proposal.refund.status == RefundRequest.Status.DONE
    assert Charge.objects.get(pk=enrolment_proposal.charge_id).status == Charge.Status.CANCELLED
    receipt = Receipt.objects.get(attempt__charge=enrolment_proposal.charge)
    assert receipt.cancellation.note == f"Devolució: {REASON}"
    assert "No hi ha cap devolució per fer." in main_of(client.get(LIST).content.decode())


def test_a_proposal_is_discarded_with_a_reason_and_nothing_is_refunded(treasurer, licence_proposal):
    client = client_for(treasurer)
    url = decision_url("llicencia", licence_proposal)
    assert "1 proposta de devolució" in main_of(client.get(LIST).content.decode())

    empty = client.post(url, {"accio": "descarta", "reason": " "})
    assert empty.status_code == 200 and "Cal un motiu." in empty.content.decode()
    assert client.post(url, {"accio": "descarta", "reason": "Fora de termini"}).status_code == 302

    licence_proposal.refresh_from_db()
    assert licence_proposal.status == LicenceRefundProposal.Status.REJECTED
    assert not RefundRequest.objects.exists()


def test_a_pending_refund_is_retried_or_discarded(treasurer, card, monkeypatch):
    def broken(*args, **kwargs):
        raise base.ProviderError("prova")

    monkeypatch.setattr(fake.FakeProvider, "refund", broken)
    client = client_for(treasurer)
    failed = post_refund(client, card, "20,00")
    assert "queda pendent" in failed.content.decode()
    first = RefundRequest.objects.get(status=RefundRequest.Status.PENDING)
    assert "1 devolució pendent" in main_of(client.get(LIST).content.decode())
    monkeypatch.undo()

    retry = {"accio": "fes", "code": fresh_code(client)}
    assert client.post(decision_url("pendent", first), retry).status_code == 302
    first.refresh_from_db()
    assert first.status == RefundRequest.Status.DONE

    monkeypatch.setattr(fake.FakeProvider, "refund", broken)
    post_refund(client, card, "10,00")
    second = RefundRequest.objects.get(status=RefundRequest.Status.PENDING)
    url = decision_url("pendent", second)
    assert (
        client.post(url, {"accio": "descarta", "reason": "No consta al proveïdor"}).status_code
        == 302
    )
    second.refresh_from_db()
    assert second.status == RefundRequest.Status.DISCARDED
    assert Movement.objects.filter(kind=Movement.Kind.REFUND).count() == 1


def test_an_unknown_kind_is_not_found(treasurer, card):
    url = reverse("administration:payments_refund_decision", kwargs={"kind": "altre", "pk": 1})
    assert client_for(treasurer).get(url).status_code == 404


# --- ENC-029: el comptador de la cua de feina de l'Inici ------------------------------------------


def rows_listed(client):
    return sum(len(rows) for _caption, rows in client.get(LIST).context["tables"])


def test_the_waiting_count_is_the_rows_of_the_list(
    treasurer, card, enrolment_proposal, licence_proposal, make_admin, monkeypatch
):
    def broken(*args, **kwargs):
        raise base.ProviderError("prova")

    client = client_for(treasurer)
    monkeypatch.setattr(fake.FakeProvider, "refund", broken)
    post_refund(client, card, "20,00")  # una devolució pendent
    monkeypatch.undo()
    assert refund_views.waiting_count(treasurer) == rows_listed(client) == 3
    admin = make_admin(R.ADMINISTRATOR, without=["payments.refund"])
    assert refund_views.waiting_count(admin) == 0  # B6 sense B5
    # Resoltes: ja no compten.
    for kind, obj in (
        ("inscripcio", RefundProposal.objects.get()),
        ("llicencia", licence_proposal),
        ("pendent", RefundRequest.objects.get()),
    ):
        data = {"accio": "descarta", "reason": "Motiu inventat"}
        assert client.post(decision_url(kind, obj), data).status_code == 302
    assert refund_views.waiting_count(treasurer) == rows_listed(client) == 0
