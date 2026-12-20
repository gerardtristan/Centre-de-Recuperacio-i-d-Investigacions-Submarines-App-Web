"""Proveïdors i categories de despesa (ENC-009 a; D-09; VC-33; MG14): crear, editar i desactivar
des de l'app, amb registre. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Department, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses.models import Expense, ExpenseCategory, Supplier

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "administration:expense_catalogues"


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    return lambda role: login_as(make_admin(role), AREA_ADMIN)


def test_a_fresh_install_can_save_an_expense(as_role):
    # D-09: sense cap proveïdor, el formulari de la despesa no es podia desar.
    assert not Supplier.objects.exists()
    client = as_role(R.TREASURER)
    client.post(reverse(URL), {"nou_proveidor": "1", "p-name": "Nàutica Inventada SL"})
    supplier = Supplier.objects.get()
    expense = {
        "supplier": supplier.pk,
        "invoice_date": "2027-06-10",
        "category": ExpenseCategory.objects.get(name="Embarcació").pk,
        "description": "Sortida a les Medes",
        "amount": "250,50",
        "department": Department.objects.get(name="General").pk,
    }
    client.post(reverse("administration:expense_new"), expense)
    assert Expense.objects.get().supplier == supplier


def test_create_edit_and_deactivate_a_supplier_with_the_audit_log(as_role):
    client = as_role(R.ADMINISTRATOR)
    client.post(reverse(URL), {"nou_proveidor": "1", "p-name": "Aire Inventat", "p-tax_id": ""})
    supplier = Supplier.objects.get()
    client.post(
        reverse(URL),
        {"desa_proveidor": supplier.pk, "p-name": "Aire Inventat SL", "p-tax_id": "B00000000"},
    )  # fmt: skip
    client.post(reverse(URL), {"classe": "proveidor", "id": supplier.pk, "actiu": "0"})
    supplier.refresh_from_db()
    assert (supplier.name, supplier.tax_id, supplier.active) == (
        "Aire Inventat SL", "B00000000", False,
    )  # fmt: skip
    entries = AuditEntry.objects.filter(target_type="expenses.supplier", target_id=str(supplier.pk))
    assert set(entries.values_list("action", "field")) == {
        ("expenses.supplier_created", ""),
        ("expenses.supplier_changed", "name"),
        ("expenses.supplier_changed", "tax_id"),
        ("expenses.catalogue_active_changed", "active"),
    }
    # Un proveïdor desactivat no es pot triar en una despesa nova.
    html = client.get(reverse("administration:expense_new")).content.decode()
    assert "Aire Inventat SL" not in html


def test_create_rename_and_reactivate_a_category(as_role):
    client = as_role(R.TREASURER)
    client.post(
        reverse(URL),
        {"nova_categoria": "1", "c-name": "Lloguer de sala", "c-is_material_rental": "on"},
    )
    category = ExpenseCategory.objects.get(name="Lloguer de sala")
    assert category.is_material_rental
    client.post(reverse(URL), {"classe": "categoria", "id": category.pk, "actiu": "0"})
    client.post(reverse(URL), {"desa_categoria": category.pk, "c-name": "Sala"})
    client.post(reverse(URL), {"classe": "categoria", "id": category.pk, "actiu": "1"})
    category.refresh_from_db()
    assert (category.name, category.active) == ("Sala", True)
    assert AuditEntry.objects.filter(
        action="expenses.category_changed", field="name", old_value="Lloguer de sala"
    ).exists()


def test_a_duplicate_category_name_is_an_error_and_saves_nothing(as_role):
    response = as_role(R.TREASURER).post(
        reverse(URL), {"nova_categoria": "1", "c-name": "Embarcació"}
    )
    assert response.status_code == 200
    assert "Ja hi ha una categoria amb aquest nom." in response.content.decode()
    assert ExpenseCategory.objects.filter(name="Embarcació").count() == 1


@pytest.mark.parametrize("role", [R.SECRETARY, R.PRESIDENT, R.BOARD])
def test_without_mg14_not_found(as_role, role):
    client = as_role(role)
    assert client.get(reverse(URL)).status_code == 404
    client.post(reverse(URL), {"nou_proveidor": "1", "p-name": "Intrús"})
    assert not Supplier.objects.exists()


def test_the_screen_lists_suppliers_and_categories(as_role):
    Supplier.objects.create(name="Nàutica Inventada SL", tax_id="B00000000", active=False)
    html = main_of(as_role(R.TREASURER).get(reverse(URL)).content.decode())
    assert "Proveïdors i categories" in html
    assert "Nàutica Inventada SL" in html and "Embarcació" in html and "Inactiu" in html
