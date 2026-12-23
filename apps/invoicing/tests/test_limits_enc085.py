"""ENC-085: casos límit de la facturació (L-M09-06 i L-M09-08), encesa només a la prova. Només
dades inventades."""

import pytest

from apps.accounts.security import AREA_ADMIN
from apps.core import notices
from apps.core.models import OutgoingEmail
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.invoicing import services
from apps.invoicing.models import Invoice
from apps.invoicing.providers.fake import FakeInvoicingProvider
from apps.invoicing.tests.test_invoices import deliver_last, enabled, fresh, pay  # noqa: F401
from apps.invoicing.tests.test_rectifications import refund
from apps.treasury.tests.test_record_income import record

pytestmark = pytest.mark.django_db
RECTIFICATIONS = "/gestio/factures/rectificatives/"


def test_l_m09_06_una_factura_fallida_avisa_el_tresorer_un_sol_cop(enabled, make_admin):  # noqa: F811
    treasurer, secretary = make_admin("treasurer"), make_admin("secretary")
    FakeInvoicingProvider.fail_next = 2
    pay()
    deliver_last()
    invoice = Invoice.objects.get()
    assert services.retry_failed() == 0  # el reintent també falla: cap avís més
    invoice.refresh_from_db()
    assert (invoice.status, invoice.attempts) == ("failed", 2)
    (notice,) = notices.for_account(treasurer)
    assert notice.title == "Una factura no s'ha pogut emetre"
    assert f"núm. intern {invoice.pk}" in notice.text and "60,00" in notice.text
    assert "Laia" not in notice.text  # cap dada del client
    assert notice.url == "/gestio/factures/fallides/"
    assert not notices.for_account(secretary)
    assert not OutgoingEmail.objects.exists()  # cap correu nou


def test_l_m09_06_una_factura_emesa_no_avisa_ningu(enabled, make_admin):  # noqa: F811
    treasurer = make_admin("treasurer")
    pay()
    deliver_last()
    assert not notices.for_account(treasurer)


@pytest.fixture
def before(monkeypatch):
    """Un cobrament d'abans d'activar la facturació, sense factura."""
    payment = pay().payments.get()
    deliver_last()
    record(payment)
    assert not Invoice.objects.exists()
    return payment


def test_l_m09_08_una_devolucio_sense_factura_surt_a_la_llista_amb_el_motiu(
    before, monkeypatch, login_as, make_admin  # noqa: F811
):  # fmt: skip
    movement = refund(before, 2000)
    client = login_as(make_admin("treasurer"), AREA_ADMIN)
    assert "20,00" not in main_of(client.get(RECTIFICATIONS).content.decode())  # apagada, res
    monkeypatch.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
    html = main_of(client.get(RECTIFICATIONS).content.decode())
    assert "20,00" in html and "El cobrament no té cap factura" in html
    assert "Laia" not in html and "<form" not in html  # cap nom i res a emetre
    assert client.post(RECTIFICATIONS, {"devolucio": movement.pk, "motiu": "x"}).status_code == 404
    assert not Invoice.objects.exists()


def test_l_m09_08_una_devolucio_d_abans_d_activar_la_facturacio_no_hi_surt(
    before, monkeypatch, login_as, make_admin  # noqa: F811
):  # fmt: skip
    """El dia de la devolució encara no es facturava: no n'hi faltava cap."""
    refund(before, 2000)
    monkeypatch.setattr(services, "enabled_kinds", lambda on=None: set() if on else {"enrolment"})
    client = login_as(make_admin("treasurer"), AREA_ADMIN)
    assert "20,00" not in main_of(client.get(RECTIFICATIONS).content.decode())
