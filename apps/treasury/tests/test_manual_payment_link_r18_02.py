"""R18-02 (P-1112; decisió 126): l'enllaç «Registra un pagament a mà» a cada càrrec pendent del
llistat de pagaments i del llistat de quotes. Només amb M14 (el servidor, a més, torna a comprovar
el permís a la ruta de sempre); no hi ha cap pantalla ni cap permís nou. Dades inventades."""

# ruff: noqa: F811

from datetime import date

import pytest
from django.urls import reverse

from apps.core import audit, charges
from apps.core.models import Charge, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.models import AnnualFee, Member
from apps.members.tests.test_roster import make_member
from apps.payments import attempts, processing
from apps.payments.models import PaymentAttempt
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
S = PaymentAttempt.Status
PAYMENTS = reverse("administration:payments_list")
FEES = reverse("administration:fees")
SYSTEM = audit.system("proves-r18-02")
LABEL = "Registra un pagament a mà"


def manual_url(charge):
    return reverse("administration:treasury_manual_payment", args=[charge.pk])


def plain_charge(person, concept="Entrada a la sortida (prova)"):
    return charges.create_charge(
        person, kind="fee", amount_cents=4500, concept=concept, origin="members", by=SYSTEM
    )


def fee_charge(number=1954, status=Member.Status.ACTIVE):
    member = make_member(number, status=status)
    charge = plain_charge(member.person, concept=f"Quota 2027 (soci {number})")
    AnnualFee.objects.create(
        member=member,
        period=2027,
        kind=AnnualFee.Kind.ANNUAL,
        charge=charge,
        due_on=date(2027, 1, 1),
    )
    return member, charge


def page(account, url=PAYMENTS):
    response = client_for(account).get(url)
    assert response.status_code == 200
    return main_of(response.content.decode())


def has(html, text):
    """`in` amb un booleà: una fallada no fa que pytest comparï pàgines senceres."""
    return text in html


def failed_attempt(charge):
    attempt = attempts.create_attempt(charge, PaymentAttempt.Method.CARD)
    attempts.transition(attempt, S.IN_PROGRESS, by=SYSTEM)
    return attempts.transition(attempt, S.FAILED, by=SYSTEM)


@pytest.fixture
def stranger(make_person):
    return make_person("Núria", "Coll")


class TestPaymentsList:
    def test_a_pending_charge_of_a_failed_attempt_has_the_link_with_m14(
        self,
        make_admin,
        stranger,
    ):
        charge = plain_charge(stranger)
        failed_attempt(charge)
        assert has(page(make_admin(R.TREASURER)), manual_url(charge)) is True

    def test_a_charge_in_review_without_attempt_has_it_too(self, make_admin, stranger):
        charge = plain_charge(stranger)
        audit.record(
            processing.TO_REVIEW, actor=SYSTEM, target=charge, reason="Sense cobrar (prova)"
        )
        assert has(page(make_admin(R.TREASURER)), manual_url(charge)) is True

    def test_without_m14_there_is_no_link_and_the_route_is_not_found(
        self,
        make_admin,
        stranger,
    ):
        charge = plain_charge(stranger)
        failed_attempt(charge)
        # B6, però no M14 (tret a l'editor).
        administrator = make_admin(R.ADMINISTRATOR, without=["core.charges.record_manual"])
        assert has(page(administrator), LABEL) is False
        assert client_for(administrator).get(manual_url(charge)).status_code == 404

    def test_a_paid_charge_has_no_link(self, make_admin, stranger):
        charge = plain_charge(stranger)
        failed_attempt(charge)
        charges.record_manual_payment(charge, reason="Efectiu (prova)", by=make_admin(R.TREASURER))
        assert has(page(make_admin(R.TREASURER, username="altre")), LABEL) is False

    def test_an_attempt_that_may_still_charge_has_no_link(self, make_admin, stranger):
        charge = plain_charge(stranger)
        attempts.transition(attempts.create_attempt(charge, "card"), S.IN_PROGRESS, by=SYSTEM)
        assert has(page(make_admin(R.TREASURER)), LABEL) is False

    @pytest.mark.parametrize(
        ("method", "status", "shown"),
        [
            ("transfer", S.IN_PROGRESS, True),  # P-1266 A (decisió 133)
            ("bizum", S.IN_PROGRESS, False),
            ("card", S.TO_REVIEW, False),
        ],
    )
    def test_an_announced_transfer_has_the_link_and_the_rest_do_not(
        self, make_admin, stranger, method, status, shown
    ):
        charge = plain_charge(stranger)
        attempt = attempts.create_attempt(charge, method)
        attempts.transition(attempt, S.IN_PROGRESS, by=SYSTEM)
        if status == S.TO_REVIEW:
            attempts.transition(attempt, status, by=SYSTEM, reason="Sense resposta (prova)")
        assert has(page(make_admin(R.TREASURER)), manual_url(charge)) is shown

    def test_nobody_gets_the_link_for_their_own_charge(self, make_admin):
        treasurer = make_admin(R.TREASURER)
        charge = plain_charge(treasurer.person)
        failed_attempt(charge)
        assert has(page(treasurer), manual_url(charge)) is False

    def test_a_fee_needs_p10_like_the_route(self, make_admin):
        _member, charge = fee_charge()
        failed_attempt(charge)
        treasurer = make_admin(R.TREASURER)
        assert has(page(treasurer), manual_url(charge)) is True
        RolePermission.objects.filter(
            role__code=R.TREASURER, permission_code="members.fees.view"
        ).delete()
        assert has(page(treasurer), manual_url(charge)) is False
        assert client_for(treasurer).get(manual_url(charge)).status_code == 404


class TestFeesList:
    def test_each_pending_fee_has_the_link_with_m14(self, make_admin):
        _member, charge = fee_charge()
        assert has(page(make_admin(R.TREASURER), FEES), manual_url(charge)) is True

    def test_without_m14_there_is_no_link(self, make_admin):
        _member, charge = fee_charge()
        admin = make_admin(R.ADMINISTRATOR, without=["core.charges.record_manual"])
        assert has(page(admin, FEES), LABEL) is False

    def test_a_paid_fee_has_none(self, make_admin):
        _member, charge = fee_charge()
        charges.record_manual_payment(charge, reason="Efectiu (prova)", by=make_admin(R.TREASURER))
        assert has(page(make_admin(R.TREASURER, username="altre"), FEES), LABEL) is False

    def test_not_the_treasurers_own_fee(self, make_admin):
        treasurer = make_admin(R.TREASURER)
        _member, charge = fee_charge()
        Member.objects.filter(pk=_member.pk).update(person=treasurer.person)
        Charge.objects.filter(pk=charge.pk).update(person=treasurer.person)
        assert has(page(treasurer, FEES), manual_url(charge)) is False
