"""ENC-009 (a2), D-06 a D-08: pagar, anul·lar i corregir una despesa des de la fitxa (MG1 i MG2;
RN-M09-11; CA-M09-02, 03 i 22). Els serveis ja existien (T-M09-05): aquí, les pantalles, la
repetició del formulari i el «no trobat». Només dades inventades."""

from datetime import date, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import services
from apps.expenses.models import Expense, Supplier
from apps.expenses.tests.test_expenses import data
from apps.margins.models import Period
from apps.treasury.models import Movement, TreasuryAccount

pytestmark = pytest.mark.django_db
R = Role.Code


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    def login(role):
        return login_as(make_admin(role), AREA_ADMIN)

    return login


@pytest.fixture
def expense(make_admin):  # noqa: F811
    supplier = Supplier.objects.create(name="Nàutica Inventada SL")
    return services.record_expense(by=make_admin(R.TREASURER), **data(supplier))


@pytest.fixture
def bank():
    return TreasuryAccount.objects.get(name="Banc principal")


def url(name, expense):
    return reverse(f"administration:{name}", args=[expense.pk])


def pay_form(bank, value_date="2026-10-20"):
    return {"accio": "paga", "paga-account": bank.pk, "paga-value_date": value_date}


def annul_form(reason="Factura duplicada", value_date=""):
    return {"accio": "anulla", "anulla-reason": reason, "anulla-value_date": value_date}


def expense_movements():
    return Movement.objects.filter(kind=Movement.Kind.EXPENSE)


def test_the_treasurer_pays_from_the_record_and_a_resubmission_does_not_pay_twice(
    as_role, expense, bank
):
    client = as_role(R.TREASURER)
    html = main_of(client.get(url("expense", expense)).content.decode())
    assert "Paga la despesa" in html and "Anul·la la despesa" in html and "Per pagar" in html

    response = client.post(url("expense", expense), pay_form(bank))
    assert response.status_code == 303
    movement = expense_movements().get()
    assert (movement.amount_cents, movement.department) == (25000, expense.department)
    assert Expense.objects.get(pk=expense.pk).status == "paid"

    again = client.post(url("expense", expense), pay_form(bank), follow=True)
    assert expense_movements().count() == 1
    assert "ja està pagada" in main_of(again.content.decode())


def test_a_payment_in_a_closed_period_saves_nothing(as_role, expense, bank):
    Period.objects.create(starts_on=date(2026, 10, 1), ends_on=date(2026, 10, 31), status="closed")
    response = as_role(R.TREASURER).post(url("expense", expense), pay_form(bank))
    assert response.status_code == 200
    assert "període tancat" in main_of(response.content.decode())
    assert Expense.objects.get(pk=expense.pk).status == "to_pay"
    assert not expense_movements().exists()


def test_enc_081_neither_the_payment_nor_its_annulment_is_dated_in_the_future(
    as_role, expense, bank
):
    """ENC-081: s'acceptava l'any 9999 i el moviment anava a un altre període."""
    client = as_role(R.TREASURER)
    tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
    for wrong in ("9999-12-31", tomorrow):
        response = client.post(url("expense", expense), pay_form(bank, wrong))
        assert "no pot ser futura" in main_of(response.content.decode())
        assert not expense_movements().exists()

    client.post(url("expense", expense), pay_form(bank, timezone.localdate().isoformat()))
    response = client.post(url("expense", expense), annul_form(value_date=tomorrow))
    assert "no pot ser futura" in main_of(response.content.decode())
    assert Expense.objects.get(pk=expense.pk).status == "paid"


def test_annulling_a_paid_expense_needs_a_reason_and_keeps_the_original_movement(
    as_role, expense, bank
):
    client = as_role(R.TREASURER)
    client.post(url("expense", expense), pay_form(bank))

    response = client.post(url("expense", expense), annul_form(reason=" "))
    assert response.status_code == 200 and "motiu" in main_of(response.content.decode())
    assert Expense.objects.get(pk=expense.pk).status == "paid"

    client.post(url("expense", expense), annul_form())
    again = client.post(url("expense", expense), annul_form(), follow=True)
    original = expense_movements().get()
    reversal = Movement.objects.get(reverses=original)
    assert (reversal.amount_cents, reversal.department) == (25000, expense.department)
    assert reversal.value_date == timezone.localdate()
    assert Expense.objects.get(pk=expense.pk).status == "annulled"
    assert AuditEntry.objects.get(action=services.EXPENSE_ANNULLED).reason == "Factura duplicada"
    html = main_of(again.content.decode())
    assert "ja està anul·lada" in html and "Factura duplicada" in html


def test_a_paid_expense_is_corrected_with_a_new_one_with_the_same_invoice_number(
    as_role,
    expense,
    bank,
    make_admin,  # noqa: F811
):
    """RN-M09-11: una pagada s'anul·la i se'n registra una de nova. La factura és la mateixa:
    el número del proveïdor no pot impedir-ho."""
    client = as_role(R.TREASURER)
    client.post(url("expense", expense), pay_form(bank))
    client.post(url("expense", expense), annul_form(reason="Import equivocat"))

    form = client.get(reverse("administration:expense_new"), {"copia": expense.pk})
    assert 'value="F-2026-101"' in form.content.decode()

    fixed = services.record_expense(
        by=make_admin(R.ADMINISTRATOR), **data(expense.supplier, amount_cents=24000)
    )
    assert (fixed.invoice_number, fixed.status) == ("F-2026-101", "to_pay")
    with pytest.raises(services.ExpenseRejected):  # dues vives amb el mateix número, no
        services.record_expense(by=make_admin(R.TREASURER), **data(expense.supplier))


def test_correcting_an_unpaid_expense_logs_the_old_value_once(as_role, expense):
    client = as_role(R.TREASURER)
    html = main_of(client.get(url("expense_edit", expense)).content.decode())
    assert 'value="250,00"' in html and "Desa els canvis" in html

    edited = {
        "supplier": expense.supplier.pk,
        "invoice_number": "F-2026-101",
        "invoice_date": "2026-10-15",
        "category": expense.category.pk,
        "description": "Sortida a les Medes",
        "amount": "240,00",
        "tax": "",
        "department": expense.department.pk,
    }
    assert client.post(url("expense_edit", expense), edited).status_code == 303
    client.post(url("expense_edit", expense), edited)  # tornar-lo a enviar no canvia res

    entry = AuditEntry.objects.get(action=services.EXPENSE_CHANGED)
    assert (entry.field, entry.old_value, entry.new_value) == ("amount_cents", 25000, 24000)
    assert Expense.objects.get(pk=expense.pk).amount_cents == 24000


def test_a_paid_expense_cannot_be_corrected(as_role, expense, bank):
    client = as_role(R.TREASURER)
    client.post(url("expense", expense), pay_form(bank))
    response = client.post(url("expense_edit", expense), {"amount": "1,00"}, follow=True)
    assert "no es corregeix" in main_of(response.content.decode())
    assert Expense.objects.get(pk=expense.pk).amount_cents == 25000


def test_the_list_shows_every_expense_with_its_state(as_role, expense):
    html = main_of(as_role(R.TREASURER).get(reverse("administration:expenses")).content.decode())
    assert "Sortida a les Medes" in html and url("expense", expense) in html
    filtered = as_role(R.TREASURER).get(reverse("administration:expenses"), {"estat": "paid"})
    assert "Sortida a les Medes" not in main_of(filtered.content.decode())


def test_without_mg2_paying_and_annulling_is_not_found(as_role, expense, bank):
    """El President té MG1 (registrar i corregir) però no MG2: veu la fitxa sense els botons i
    el POST respon «no trobat» (el botó amagat no és cap control)."""
    client = as_role(R.PRESIDENT)
    html = main_of(client.get(url("expense", expense)).content.decode())
    assert "Paga la despesa" not in html and "Corregeix" in html
    assert client.post(url("expense", expense), pay_form(bank)).status_code == 404
    assert client.post(url("expense", expense), annul_form()).status_code == 404
    assert Expense.objects.get(pk=expense.pk).status == "to_pay"


@pytest.mark.parametrize("role", [R.SECRETARY, R.BOARD])
def test_without_mg1_or_mg2_everything_is_not_found(as_role, expense, role):
    client = as_role(role)
    assert client.get(reverse("administration:expenses")).status_code == 404
    assert client.get(url("expense", expense)).status_code == 404
    assert client.get(url("expense_edit", expense)).status_code == 404
