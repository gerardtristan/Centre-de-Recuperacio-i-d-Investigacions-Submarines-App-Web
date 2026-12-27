# ruff: noqa: F811
"""P-1293 = B (decisió 135; ENC-122): el nom d'un soci porta a la seva fitxa també a remeses,
retornats, devolucions, «Reenvia l'enllaç», conciliació i pagament a mà. Amb P4, enllaç; sense, cap
identificador a l'HTML, i on el nom depenia del permís continua sense sortir. Només dades
inventades."""

from uuid import uuid4

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core import guest_links
from apps.core.models import Person, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_cards import make_member
from apps.payments import returns
from apps.payments.models import RefundRequest
from apps.payments.tests.test_guest_payment import SYSTEM
from apps.payments.tests.test_payments_list import fee
from apps.payments.tests.test_remittance_settlement import (  # noqa: F401 (fixtures)
    club,
    sent,
    treasurer,
)
from apps.payments.tests.test_remittances import (  # noqa: F401 (fixtures)
    collection_date,
    new_member,
    signer,
    text,
)
from apps.payments.tests.test_returns import collected  # noqa: F401 (fixture)
from apps.treasury.references import transfer_reference
from apps.treasury.tests.test_reconciliation import lines
from apps.treasury.tests.test_record_income import paid
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(treasurer):
    return client_for(treasurer)


def path(name, *args):
    return reverse(f"administration:{name}", args=args)


def without_p4():
    RolePermission.objects.filter(
        role__code=Role.Code.TREASURER, permission_code="members.list"
    ).delete()


def check(ask, member, *, name_without_p4):
    """Amb P4, el nom és un enllaç a la fitxa; sense, text (o res) i cap enllaç."""
    detail, name = path("member_detail", member.pk), str(member.person)
    page = main_of(ask().content.decode())
    assert f'<a href="{detail}">{name}</a>' in page
    without_p4()
    page = main_of(ask().content.decode())
    assert detail not in page and (name in page) == name_without_p4


def test_a_remittance_and_its_excluded_fees(client, sent, treasurer):
    member = sent.items.first().mandate.member
    url = path("payments_remittance", sent.pk)
    excluded = new_member(3, mandate=False).member
    form = {"period": "2027-01", "collection_date": collection_date().isoformat()}
    preview = main_of(client.post(path("payments_remittances"), form).content.decode())
    assert f'<a href="{path("member_detail", excluded.pk)}">{excluded.person}</a>' in preview
    check(lambda: client.get(url), member, name_without_p4=True)
    Person.objects.filter(pk=member.person_id).update(status="anonymised", anonymous_ref="A-0042")
    page = main_of(client.get(url).content.decode())
    assert "A-0042" in page and str(member.person) not in page


def test_the_returns(client, collected, treasurer):
    returns.register_return(collected[0], "AM04", by=treasurer)
    member = collected[0].mandate.member
    check(lambda: client.get(path("payments_returns")), member, name_without_p4=False)
    assert f"{member.member_number:04d}" in client.get(path("payments_returns")).content.decode()


@pytest.fixture
def pending_refund(treasurer):
    member = make_member("Marta", number=427)
    payment = paid(member.person, amount=9000)
    return member, RefundRequest.objects.create(
        key=uuid4(), payment=payment, amount_cents=9000, reason="Prova", channel="bank",
        requested_by=treasurer,
    )  # fmt: skip


@pytest.mark.parametrize("screen", ["list", "decision", "payment"])
def test_the_refunds(client, pending_refund, screen):
    member, refund = pending_refund
    url = {
        "list": path("payments_refunds"),
        "decision": path("payments_refund_decision", "pendent", refund.pk),
        "payment": path("payments_refund", refund.payment_id),
    }[screen]
    check(lambda: client.get(url), member, name_without_p4=False)


def test_resend_the_link(client, settings):
    settings.PUBLIC_SITE_URL = "https://proves.example.org"
    member = make_member("Marta", number=427)
    Person.objects.filter(pk=member.person_id).update(contact_email="marta@example.org")
    member.person.refresh_from_db()
    guest_links.create(member.person, fee(member.person), by=SYSTEM)
    check(lambda: client.get(path("payments_resend")), member, name_without_p4=False)


def test_the_manual_payment(client):
    member = make_member("Marta", number=427)
    url = path("treasury_manual_payment", fee(member.person).pk)
    check(lambda: client.get(url), member, name_without_p4=True)


def test_the_reconciliation(client, treasurer):
    member = make_member("Marta", number=427)
    lines(treasurer, (9000, f"TRANSF {transfer_reference(fee(member.person))}"))
    check(lambda: client.get(path("treasury_reconciliation")), member, name_without_p4=True)


def test_the_same_queries_with_more_names(client, treasurer, collected):
    """L'enllaç no fa cap consulta de persones ni de socis per fila."""

    def count(url):
        with CaptureQueriesContext(connection) as captured:
            assert client.get(url).status_code == 200
        names = ('FROM "core_person"', 'FROM "members_member"')
        return sum(name in query["sql"] for query in captured for name in names)

    returned = path("payments_returns")
    returns.register_return(collected[0], "AM04", by=treasurer)
    few = count(returned)
    returns.register_return(collected[1], "AM04", by=treasurer)
    assert count(returned) == few
