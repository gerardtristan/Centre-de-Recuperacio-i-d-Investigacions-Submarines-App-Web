"""ENC-009 (f), D-46 i D-47: les pantalles «Factura manual» i «Rectificatives» (MG9). Apagades amb
la facturació (`billing.enabled_charge_kinds` buit, P-02 i P-47): mentre ho estiguin, només l'avís i
cap formulari; el POST, «no trobat». Sense MG9, «no trobat». Només dades inventades."""

from uuid import uuid4

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.invoicing.models import Invoice
from apps.invoicing.tests.test_invoices import enabled, fresh  # noqa: F401 (fixtures)
from apps.invoicing.tests.test_rectifications import invoiced, refund  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
MANUAL = "/gestio/factures/manual/"
RECTIFICATIONS = "/gestio/factures/rectificatives/"
OFF = "La facturació no està activada"


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    def login(role):
        return login_as(make_admin(role), AREA_ADMIN)

    return login


def manual_form(**extra):
    data = {
        "key": str(uuid4()),  # ENC-033: la clau del formulari
        "customer_name": "Empresa Inventada SL",
        "customer_tax_id": "B00000000",
        "form-TOTAL_FORMS": "3",
        "form-INITIAL_FORMS": "0",
        "form-0-description": "Patrocini de la sortida",
        "form-0-quantity": "1",
        "form-0-unit": "300,00",
        "form-1-description": "Logotip a la samarreta",
        "form-1-quantity": "2",
        "form-1-unit": "25,50",
    }
    return {**data, **extra}


def test_the_routes_are_the_planned_ones():
    assert reverse("administration:invoice_manual") == MANUAL
    assert reverse("administration:invoice_rectifications") == RECTIFICATIONS


@pytest.mark.parametrize("url", [MANUAL, RECTIFICATIONS])
def test_while_invoicing_is_off_there_is_only_the_notice(as_role, url):
    client = as_role(R.TREASURER)
    html = main_of(client.get(url).content.decode())
    assert OFF in html and "<form" not in html
    assert client.post(url, manual_form()).status_code == 404
    assert not Invoice.objects.exists()


def test_with_invoicing_on_the_treasurer_issues_a_manual_invoice(as_role, enabled):  # noqa: F811
    response = as_role(R.TREASURER).post(MANUAL, manual_form())
    assert response.status_code == 303
    invoice = Invoice.objects.get()
    assert (invoice.series, invoice.status, invoice.total_cents) == ("F", "issued", 35100)
    assert invoice.customer_name == "Empresa Inventada SL" and invoice.customer_person is None
    assert sorted(invoice.lines.values_list("total_cents", flat=True)) == [5100, 30000]


def test_a_half_filled_line_is_refused(as_role, enabled):  # noqa: F811
    response = as_role(R.TREASURER).post(MANUAL, manual_form(**{"form-1-quantity": ""}))
    assert response.status_code == 200 and not Invoice.objects.exists()


def test_the_treasurer_issues_the_rectification_of_a_refund(as_role, invoiced):  # noqa: F811
    invoice, payment = invoiced
    movement = refund(payment, 2000)
    client = as_role(R.TREASURER)
    html = main_of(client.get(RECTIFICATIONS).content.decode())
    assert invoice.number in html and "20,00" in html and "Laia" not in html  # cap nom

    response = client.post(RECTIFICATIONS, {"devolucio": movement.pk, "motiu": "Baixa"})
    assert response.status_code == 303
    rectification = Invoice.objects.get(series="R")
    assert (rectification.rectifies, rectification.total_cents) == (invoice, 2000)
    assert invoice.number not in main_of(client.get(RECTIFICATIONS).content.decode())

    again = client.post(RECTIFICATIONS, {"devolucio": movement.pk, "motiu": "Baixa"}, follow=True)
    assert "ja té la seva rectificativa" in main_of(again.content.decode())
    assert Invoice.objects.filter(series="R").count() == 1


@pytest.mark.parametrize("role", [R.PRESIDENT, R.BOARD, R.SECRETARY, R.COURSES_MANAGER])
@pytest.mark.parametrize("url", [MANUAL, RECTIFICATIONS])
def test_without_mg9_it_is_not_found(as_role, enabled, role, url):  # noqa: F811
    client = as_role(role)
    assert client.get(url).status_code == 404
    assert client.post(url, manual_form()).status_code == 404


def test_the_menu_entry_only_shows_with_invoicing_on(as_role):
    """DISSENY (#934): amb la facturació apagada, cap entrada «Factura manual» al menú (seria un
    avís sense feina); amb un tipus encès, hi surt. L'ajust buit es llegeix com a apagat."""
    from apps.core.models import Setting
    from apps.invoicing.services import ENABLED_KINDS

    client = as_role(R.TREASURER)
    home = reverse("administration:home")
    assert f'href="{MANUAL}"' not in client.get(home).content.decode()
    Setting.objects.filter(key=ENABLED_KINDS).update(initial_value="ENROLMENT")
    assert f'href="{MANUAL}"' in client.get(home).content.decode()
