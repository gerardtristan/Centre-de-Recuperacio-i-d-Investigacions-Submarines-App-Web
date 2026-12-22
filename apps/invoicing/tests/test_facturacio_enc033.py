"""ENC-033 (MAN-45): els reintents de les factures fallides, el missatge de «Rectificatives» quan
el servei falla, el doble clic a «Factura manual» i una devolució sense pagament. La facturació
continua apagada; aquí s'encén només a la prova. Només dades inventades."""

import time
from unittest import mock
from uuid import uuid4

import pytest

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Department, Person, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.invoicing import services
from apps.invoicing.models import Invoice
from apps.invoicing.providers.fake import FakeInvoicingProvider
from apps.invoicing.tests.test_admin_views import MANUAL, RECTIFICATIONS, manual_form
from apps.invoicing.tests.test_invoices import COMPANY, enabled, fresh  # noqa: F401 (fixtures)
from apps.invoicing.tests.test_rectifications import invoiced, refund  # noqa: F401 (fixture)
from apps.treasury.models import Movement
from conftest import CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
LINES = [("Lloguer de la sala", 1, 5000)]
S = Invoice.Status


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    return make_admin(Role.Code.TREASURER)


@pytest.fixture
def client_mg9(login_as, treasurer):
    return login_as(treasurer, AREA_ADMIN)


def failed_invoice(by):
    FakeInvoicingProvider.fail_next = 1
    invoice = services.issue_manual(**COMPANY, lines=LINES, by=by)
    assert invoice.status == S.FAILED
    return invoice


# --- 1. Els reintents -------------------------------------------------------------------------


def test_the_periodic_task_asks_for_the_failed_invoices_again(enabled, treasurer):  # noqa: F811
    from apps.invoicing import tasks

    assert ("invoicing.retry_failed", "") in tasks.app.periodic_registry.periodic_tasks
    invoice = failed_invoice(treasurer)
    tasks.retry_failed(timestamp=0)
    invoice.refresh_from_db()
    assert (invoice.status, invoice.number, invoice.attempts) == (S.ISSUED, "F-000001", 2)


def test_with_invoicing_off_nothing_is_asked(treasurer, monkeypatch):
    with monkeypatch.context() as on:
        on.setattr(services, "enabled_kinds", lambda on=None: {"enrolment"})
        invoice = failed_invoice(treasurer)
    entries = AuditEntry.objects.count()
    assert services.retry_failed() == 0
    invoice.refresh_from_db()
    assert (invoice.status, invoice.attempts) == (S.FAILED, 1)
    assert AuditEntry.objects.count() == entries


def test_one_invoice_with_an_error_does_not_stop_the_others(
    enabled,  # noqa: F811
    treasurer,
    monkeypatch,
    caplog,
):
    broken, good = failed_invoice(treasurer), failed_invoice(treasurer)
    send = services._send

    def fails_with_the_first(invoice):
        if invoice.pk == broken.pk:
            raise RuntimeError("error inesperat inventat")
        return send(invoice)

    monkeypatch.setattr(services, "_send", fails_with_the_first)
    assert services.retry_failed() == 1
    broken.refresh_from_db()
    good.refresh_from_db()
    assert (broken.status, good.status) == (S.FAILED, S.ISSUED)
    assert str(broken.pk) in caplog.text and "Inventada" not in caplog.text


def test_an_invoice_issued_meanwhile_is_not_asked_again(enabled, treasurer, monkeypatch):  # noqa: F811
    """Dues execucions alhora: la segona torna a mirar l'estat amb la fila bloquejada."""
    failed_invoice(treasurer), failed_invoice(treasurer)
    asked = []

    def issues_both(invoice):
        asked.append(invoice.pk)
        numbered = {"status": S.ISSUED, "issued_on": "2026-12-22"}
        for n, pk in enumerate(Invoice.objects.values_list("pk", flat=True), 1):
            Invoice.objects.filter(pk=pk).update(number=f"F-{n:06d}", **numbered)
        invoice.refresh_from_db()
        return invoice

    monkeypatch.setattr(services, "_send", issues_both)
    assert services.retry_failed() == 1 and len(asked) == 1


# --- 2. El missatge de «Rectificatives» ---------------------------------------------------------


def test_a_failed_rectification_says_so(client_mg9, invoiced):  # noqa: F811
    _invoice, payment = invoiced
    movement = refund(payment, 2000)
    FakeInvoicingProvider.fail_next = 1
    data = {"devolucio": movement.pk, "motiu": "Baixa"}
    html = main_of(client_mg9.post(RECTIFICATIONS, data, follow=True).content.decode())
    assert Invoice.objects.get(series="R").status == S.FAILED
    assert "la rectificativa queda «fallida» i es tornarà a demanar" in html
    assert "emesa" not in html


# --- 3. El doble clic a «Factura manual» --------------------------------------------------------


def test_the_same_form_sent_twice_makes_one_invoice(client_mg9, enabled):  # noqa: F811
    form = manual_form()
    for _ in range(2):
        html = client_mg9.post(MANUAL, form, follow=True).content.decode()
        assert "Factura F-000001 emesa" in main_of(html)
    assert Invoice.objects.count() == 1 and FakeInvoicingProvider.counters == {"F": 1}
    assert AuditEntry.objects.filter(action=services.MANUAL_REQUESTED).count() == 1


def test_each_form_has_its_own_key(client_mg9, enabled):  # noqa: F811
    """Dues factures iguals es poden fer: cada vegada que s'obre la pàgina, el formulari és nou."""
    keys = {client_mg9.get(MANUAL).context["form"]["key"].value() for _ in range(2)}
    assert len(keys) == 2
    for key in keys:
        client_mg9.post(MANUAL, manual_form(key=str(key)))
    assert Invoice.objects.count() == 2


def test_a_form_already_sent_with_other_data_is_refused(client_mg9, enabled):  # noqa: F811
    form = manual_form()
    client_mg9.post(MANUAL, form)
    for change in ({"customer_name": "Una altra SL"}, {"form-0-unit": "301,00"}):
        response = client_mg9.post(MANUAL, {**form, **change})
        assert response.status_code == 200
        assert "ja s&#x27;ha enviat amb unes altres dades" in response.content.decode()
    assert Invoice.objects.count() == 1


def test_a_form_without_its_key_is_refused(client_mg9, enabled):  # noqa: F811
    response = client_mg9.post(MANUAL, manual_form(key=""))
    assert response.status_code == 200 and not Invoice.objects.exists()


class TestSimultaneous(CommittedDataTestCase):
    def test_a_double_click_makes_one_invoice(self):
        from apps.accounts.models import Account

        FakeInvoicingProvider.reset()
        self.addCleanup(FakeInvoicingProvider.reset)
        person = Person.objects.create(first_name="Tresoreria", origin="in_person")
        actor = Account.objects.create_admin(person, "tresorer.simultani")
        for name, value in (("has_perm", True), ("enabled_kinds", {"enrolment"})):
            patch = mock.patch.object(services, name, return_value=value)  # es prova la clau
            patch.start()
            self.addCleanup(patch.stop)
        real = FakeInvoicingProvider.issue

        def slow(provider, data):
            time.sleep(1)  # la segona petició arriba mentre el servei encara respon
            return real(provider, data)

        patch = mock.patch.object(FakeInvoicingProvider, "issue", slow)
        patch.start()
        self.addCleanup(patch.stop)
        key = uuid4()

        def issue():
            return services.issue_manual(**COMPANY, lines=LINES, by=actor, key=key).number

        assert run_together([issue, issue]) == ["F-000001", "F-000001"]
        assert Invoice.objects.count() == 1


# --- 4. Una devolució sense pagament ------------------------------------------------------------


def test_a_refund_without_a_payment_is_not_found(client_mg9, invoiced, treasurer):  # noqa: F811
    """Un càrrec té com a màxim una factura ordinària (`invoice_one_per_charge`), però les
    manuals no en tenen cap: amb dues d'emeses, buscar la d'una devolució sense pagament en
    trobava més d'una i la pantalla fallava."""
    _invoice, payment = invoiced
    for _ in range(2):
        services.issue_manual(**COMPANY, lines=LINES, by=treasurer)
    movement = Movement.objects.create(
        account=payment.movements.get(kind="income").account,
        direction="out",
        amount_cents=1000,
        value_date="2026-12-22",
        kind=Movement.Kind.REFUND,
        concept="Devolució inventada sense pagament",
        department=Department.objects.get(name="General"),
    )
    data = {"devolucio": movement.pk, "motiu": "Baixa"}
    assert client_mg9.post(RECTIFICATIONS, data).status_code == 404
    assert not Invoice.objects.filter(series="R").exists()
