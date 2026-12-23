"""`demo_year.pay`: un càrrec del conjunt «any» es paga pel camí de l'app, amb cada mètode."""

import datetime

import pytest

from apps.accounts.models import Account
from apps.core import audit, charges, demo_year
from apps.core.models import Charge, Department, Payment, Person
from apps.core.tests.conftest import make_admin  # noqa: F401
from apps.payments.demo_year import pay

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("written", "method", "account_kind"),
    [("targeta", "card", "transit"), ("B", "bizum", "transit"),
     ("transferència", "transfer", "bank"), ("M", "manual", "cash")],
)  # fmt: skip
@pytest.mark.parametrize("with_account", [True, False])
def test_cada_metode_deixa_el_carrec_pagat_amb_la_data_del_fet(
    make_admin,  # noqa: F811
    written,
    method,
    account_kind,
    with_account,  # noqa: F811
):
    year = demo_year.Year(password="x", totp_secret="", today=datetime.date(2026, 12, 22))  # noqa: S106
    year.put("admin", "tresorer-demo", make_admin("treasurer"))
    person = Person.objects.create(
        first_name="Mireia", last_name="Clot", contact_email="mireia@example.org"
    )
    if with_account:
        Account.objects.create(
            person=person, kind="personal", login="mireia@example.org", status="active"
        )
    charge = charges.create_charge(
        person, kind=Charge.Kind.ENROLMENT, amount_cents=3800, concept="Immersió",
        origin="activities", department=Department.objects.get(name=Department.GENERAL),
        by=audit.system("prova"),
    )  # fmt: skip
    year.at("14/10/2025", "18:00", pay, year, charge, written)
    year.run()

    payment = Payment.objects.select_related("charge").get()
    assert (payment.method, payment.charge.status) == (method, Charge.Status.PAID)
    movement = payment.movements.get()
    assert (movement.account.kind, movement.amount_cents) == (account_kind, 3800)
    assert movement.value_date == datetime.date(2025, 10, 14)
