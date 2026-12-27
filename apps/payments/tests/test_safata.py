"""Comptadors de pagaments a l'inici de l'administració (auditoria de disseny P0-6a, F5; P-983 = A,
decisió 117): cada comptador només amb el permís de la pantalla on porta (B6 o B4), i el
servidor continua denegant la pantalla sense permís. Des de la T-DX-334 (P-1121 A) són a la cua
«Per fer ara» del tresorer i de l'administrador. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core import audit, charges
from apps.core.models import Payment, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments import processing
from apps.payments.models import ProviderEvent
from apps.payments.tests.test_payments_list import (  # noqa: F401
    fee,
    in_progress,
    person,
    to_review,
)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
HOME = reverse("administration:home")
R = Role.Code


def home(account):
    response = client_for(account).get(HOME)
    assert response.status_code == 200
    return main_of(response.content.decode())


@pytest.fixture
def pending(to_review, person):  # noqa: F811
    """Un intent i un càrrec sense intent «a revisar», i una notificació sense intent."""
    audit.record(
        processing.TO_REVIEW, actor=audit.system("proves"), target=fee(person), reason="prova"
    )
    ProviderEvent.objects.create(
        provider_code="fake", payload_hash="2" * 64, result=ProviderEvent.Result.TO_REVIEW
    )


def test_the_treasurer_sees_every_counter(make_admin, pending):  # noqa: F811
    page = home(make_admin(R.TREASURER))
    assert 'id="cua-de-feina"' in page
    assert "<b>2</b> <span>pagaments a revisar</span>" in page
    assert "<b>1</b> <span>notificació sense intent</span>" in page
    assert "transferències sense rebut" not in page  # un comptador a 0 no es mostra
    assert "retornats per decidir" not in page and "Res pendent ara." not in page
    assert "Núria" not in page  # només xifres


def test_with_everything_at_zero_the_tray_says_so_without_links(make_admin):  # noqa: F811
    page = home(make_admin(R.TREASURER))
    assert 'id="cua-de-feina"' in page and "Res pendent ara." in page
    tray = page.split('id="cua-de-feina"')[1].split("</section>")[0]
    assert "<b>0</b>" not in page and "<ul" not in tray
    assert reverse("administration:payments_returns") not in page


def test_each_counter_needs_the_permission_of_its_screen(make_admin, pending):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR, without=["payments.returns"])  # B6 sí, B4 no
    page = home(admin)
    assert "pagaments a revisar" in page and "retornats per decidir" not in page
    assert "Res pendent ara." not in page
    assert client_for(admin).get(reverse("administration:payments_returns")).status_code == 404


def test_without_any_permission_there_are_no_payment_counters(make_admin, pending):  # noqa: F811
    secretary = make_admin(R.SECRETARY)
    page = home(secretary)
    assert "a revisar" not in page and "sense intent" not in page  # la seva cua és una altra
    assert client_for(secretary).get(reverse("administration:payments_list")).status_code == 404


@pytest.mark.parametrize("role", [R.TREASURER, R.ADMINISTRATOR])
def test_enc_080_a_receipt_that_comes_out_alone_is_not_pending_work(make_admin, person, role):  # noqa: F811
    """P-137 (B): el rebut de la transferència surt sol quan acaba la targeta en curs. No demana
    res a ningú: es veu al llistat de pagaments, però no a «Per fer ara»."""
    charge = fee(person)
    in_progress(charge)
    charges.record_payment(
        charge, method=Payment.Method.TRANSFER, origin="reconciliation", by=audit.system("proves")
    )
    account = make_admin(role)
    page = home(account)
    assert "sense rebut" not in page and "Res pendent ara." in page
    listed = client_for(account).get(reverse("administration:payments_list")).content.decode()
    assert "1 transferència conciliada sense rebut" in listed
