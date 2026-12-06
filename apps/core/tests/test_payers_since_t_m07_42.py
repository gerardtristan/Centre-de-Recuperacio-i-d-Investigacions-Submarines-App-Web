"""`charges.payers_since` (T-M07-42): qui té un càrrec pagat d'uns tipus amb un pagament que compta
des d'una data. El fa servir l'excepció de client del 07 sense llegir els models de la 00. Només
dades inventades."""

import datetime

import pytest
from django.utils import timezone

from apps.core import audit, charges
from apps.core.models import Charge, Department, Payment, Person

pytestmark = pytest.mark.django_db
SYSTEM = audit.system("proves-t-m07-42")
K = Charge.Kind
NOW = timezone.now()
SINCE = NOW - datetime.timedelta(days=365)


def _paid(kind=K.ENROLMENT, *, days_ago=10):
    person = Person.objects.create(first_name="Pagadora", last_name="Inventada", origin="web")
    general = Department.objects.get(name=Department.GENERAL)
    charge = charges.create_charge(person, kind=kind, amount_cents=4500, concept="Concepte",
                                   origin="activities", by=SYSTEM, department=general)  # fmt: skip
    charges.record_payment(charge, method=Payment.Method.CARD, origin="provider", by=SYSTEM,
                           paid_at=NOW - datetime.timedelta(days=days_ago))  # fmt: skip
    return person, charge


def test_only_paid_charges_of_the_kinds_with_a_payment_inside_the_term():
    enrolment, _c = _paid(K.ENROLMENT)
    licence, _c = _paid(K.LICENCE)
    _paid(K.FEE)  # un altre tipus
    _paid(K.ENROLMENT, days_ago=400)  # fora del termini
    refunded, charge = _paid(K.ENROLMENT)
    charges.cancel(charge, "Devolució inventada", by=SYSTEM)
    assert charges.payers_since({K.ENROLMENT, K.LICENCE}, SINCE) == {enrolment.pk, licence.pk}


def test_nobody_without_payments():
    Person.objects.create(first_name="Sense", last_name="Pagaments", origin="web")
    assert charges.payers_since({K.ENROLMENT}, SINCE) == set()
