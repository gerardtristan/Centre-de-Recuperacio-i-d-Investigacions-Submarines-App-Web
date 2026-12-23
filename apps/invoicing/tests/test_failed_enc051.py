"""ENC-051 (P-1086 A, decisió 130; L-M09-07): el tresorer tanca una factura fallida com a «no
s'emetrà», amb motiu. Es conserva, no es torna a demanar mai més i deixa d'aturar l'esborrat. Val
també amb la facturació apagada. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core import events
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Event, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.invoicing import services
from apps.invoicing.models import Invoice
from apps.invoicing.providers.fake import FakeInvoicingProvider
from apps.invoicing.tests.test_facturacio_enc033 import failed_invoice, treasurer  # noqa: F401
from apps.invoicing.tests.test_invoices import deliver_last, enabled, fresh, pay  # noqa: F401
from apps.invoicing.tests.test_rectifications import invoiced, refund  # noqa: F401 (fixture)
from apps.margins import period_closing
from apps.margins.models import Period

pytestmark = pytest.mark.django_db
FAILED = "/gestio/factures/fallides/"
R, S = Role.Code, Invoice.Status


@pytest.fixture
def failed(treasurer, monkeypatch):  # noqa: F811
    """Una factura fallida i, després, la facturació apagada: el cas de la P-1086."""
    with monkeypatch.context() as on:
        on.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
        return failed_invoice(treasurer)


def test_the_treasurer_closes_it_with_invoicing_off(login_as, treasurer, failed):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    assert reverse("administration:invoice_failed") == FAILED
    page = main_of(client.get(FAILED).content.decode())
    assert "Lloguer de la sala" in page and "50,00" in page and "no està activada" in page
    form = {"factura": failed.pk, "motiu": "El club ja no factura"}
    page = main_of(client.post(FAILED, form, follow=True).content.decode())
    failed.refresh_from_db()
    assert (failed.status, failed.number, failed.total_cents) == (S.ABANDONED, "", 5000)
    assert "No s&#x27;emetrà" in page and "<form" not in page  # es conserva a la llista
    entry = AuditEntry.objects.get(action=services.INVOICE_ABANDONED)
    assert (entry.actor_account, entry.reason) == (treasurer, "El club ja no factura")
    assert (entry.old_value, entry.new_value) == ("failed", "abandoned")


def test_without_a_reason_nothing_changes(login_as, treasurer, failed):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    form = {"factura": failed.pk, "motiu": "  "}
    assert "Cal el motiu" in main_of(client.post(FAILED, form, follow=True).content.decode())
    failed.refresh_from_db()
    assert failed.status == S.FAILED
    assert client.post(FAILED, {"factura": "x", "motiu": "a"}).status_code == 404


@pytest.mark.parametrize("role", [R.PRESIDENT, R.BOARD, R.SECRETARY])
def test_without_mg9_it_is_not_found(login_as, make_admin, failed, role):  # noqa: F811
    account = make_admin(role)
    client = login_as(account, AREA_ADMIN)
    assert client.get(FAILED).status_code == 404
    assert client.post(FAILED, {"factura": failed.pk, "motiu": "a"}).status_code == 404
    with pytest.raises(Http404):
        services.abandon(failed, reason="a", by=account)
    failed.refresh_from_db()
    assert failed.status == S.FAILED


def test_a_closed_one_is_never_asked_again(enabled, treasurer):  # noqa: F811
    """Ni la tasca diària ni un altre avís de cobrament: el càrrec ja té la seva factura."""
    FakeInvoicingProvider.fail_next = 1
    pay()
    deliver_last()
    services.abandon(Invoice.objects.get(), reason="No cal", by=treasurer)
    assert services.retry_failed() == 0
    services.on_charge_paid(Event.objects.filter(name=events.CHARGE_PAID).latest("pk"))
    assert list(Invoice.objects.values_list("status", "attempts")) == [(S.ABANDONED, 1)]


@pytest.mark.parametrize("issued", [True, False])
def test_only_a_failed_one_can_be_closed(enabled, treasurer, issued):  # noqa: F811
    invoice = failed_invoice(treasurer)
    if issued:
        services.retry_failed()
    else:
        services.abandon(invoice, reason="No cal", by=treasurer)
    with pytest.raises(ValidationError, match="fallida"):
        services.abandon(invoice, reason="Un altre cop", by=treasurer)
    invoice.refresh_from_db()
    assert invoice.status == (S.ISSUED if issued else S.ABANDONED)


def test_a_closed_rectification_does_not_count_as_rectified(invoiced, treasurer):  # noqa: F811
    """El que no s'ha rectificat no gasta l'import de la factura, com una de fallida."""
    invoice, payment = invoiced
    Invoice.objects.filter(pk=invoice.pk).update(base_cents=5000, total_cents=5000)
    FakeInvoicingProvider.fail_next = 1
    first = services.issue_rectification(
        invoice, refund(payment, 4000), reason="Baixa", by=treasurer
    )
    services.abandon(first, reason="No cal", by=treasurer)
    movement = refund(payment, 2000)  # amb els 4.000 d'abans, passaria dels 5.000
    second = services.issue_rectification(invoice, movement, reason="Baixa", by=treasurer)
    assert second.status == S.ISSUED


def test_it_leaves_the_checklist_of_the_period(login_as, treasurer, failed):  # noqa: F811
    day = failed.created_at.date()
    margin = datetime.timedelta(days=2)
    period = Period.objects.create(starts_on=day - margin, ends_on=day + margin)
    key = f"invoice_failed:{failed.pk}"
    assert key in [item["key"] for item in period_closing.checklist(period)]
    page = login_as(treasurer, AREA_ADMIN).get(reverse("administration:margin_periods"))
    assert f'href="{FAILED}"' in main_of(page.content.decode())  # el camí, sense facturació
    services.abandon(failed, reason="No cal", by=treasurer)
    assert key not in [item["key"] for item in period_closing.checklist(period)]


def test_the_export_says_it_will_not_be_issued(enabled, treasurer):  # noqa: F811
    FakeInvoicingProvider.fail_next = 1
    pay()
    deliver_last()
    invoice = Invoice.objects.get()
    services.abandon(invoice, reason="No cal", by=treasurer)
    (row,) = core_privacy.export_person(invoice.customer_person)["factures"]["factures"]
    assert (row["estat"], row["numero"]) == ("No s'emetrà", "")
