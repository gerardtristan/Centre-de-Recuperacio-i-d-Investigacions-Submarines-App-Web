"""ENC-009 (d), D-23 i P-M09-E: la pantalla «Informe per departament» i el seu CSV (MG8). El CSV va
en cèntims i protegit contra fórmules (CA-M09-20); l'ajut surt en una línia pròpia. La Junta el
veu en consulta; sense MG8, «no trobat». Només dades inventades."""

from datetime import date

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.tests.helpers import general
from apps.core.models import Department, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import income
from apps.expenses.tests.test_expenses import invoice
from apps.treasury.models import TreasuryAccount

from .test_reports_frozen import environmental, frozen

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "/gestio/marges/informe/"


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    def login(role):
        return login_as(make_admin(role), AREA_ADMIN)

    return login


@pytest.fixture
def department(make_admin):  # noqa: F811
    """Un departament amb un nom que sembla una fórmula, amb un ajut i un patrocini d'octubre."""
    treasurer = make_admin(R.TREASURER)
    dept = Department.objects.create(name="=Medi Inventat")
    common = {
        "account": TreasuryAccount.objects.get(name="Banc principal"),
        "department": dept,
        "by": treasurer,
    }
    income.record_other_income(kind="grant", payer="Diputació Inventada", amount_cents=300000,
                               value_date=date(2026, 10, 20),
                               document_file=invoice(treasurer.person), **common)  # fmt: skip
    income.record_other_income(kind="sponsorship", payer="Empresa Inventada", amount_cents=5000,
                               value_date=date(2026, 10, 21), **common)  # fmt: skip
    return dept


def query(department, **extra):
    return {"departament": department.pk, "des_de": "2026-10-01", "fins_a": "2026-10-31",
            "agrupacio": "activity", **extra}  # fmt: skip


def test_the_route_is_the_planned_one():
    assert reverse("administration:margin_report") == URL


def test_the_treasurer_sees_the_grant_on_its_own_line_and_the_total(as_role, department):
    html = main_of(as_role(R.TREASURER).get(URL, query(department)).content.decode())
    assert "Ajuts" in html and "3.000,00" in html
    assert "Altres ingressos sense activitat" in html and "50,00" in html
    assert "Total del departament" in html and "3.050,00" in html
    assert "Descarrega el CSV" in html


def test_ca_m09_20_the_csv_is_in_cents_and_safe_from_formulas(as_role, department):
    response = as_role(R.TREASURER).get(URL, query(department, format="csv"))
    assert response["Content-Type"] == "text/csv; charset=utf-8"
    assert response["Content-Disposition"].startswith("attachment;")
    rows = response.content.decode().splitlines()
    assert rows[0] == "Departament;Concepte;Import (cèntims)"
    assert "'=Medi Inventat;Ajuts;300000" in rows
    assert rows[-1] == "'=Medi Inventat;Total del departament;305000"


def test_the_board_sees_it_in_read_only(as_role, department):
    assert as_role(R.BOARD).get(URL, query(department)).status_code == 200


def test_an_inverted_period_is_refused(as_role, department):
    response = as_role(R.TREASURER).get(URL, query(department, des_de="2026-11-01"))
    assert response.status_code == 200
    assert "Total del departament" not in main_of(response.content.decode())


@pytest.mark.parametrize("role", [R.PRESIDENT, R.SECRETARY, R.COURSES_MANAGER])
def test_without_mg8_it_is_not_found(as_role, department, role):
    client = as_role(role)
    assert client.get(URL, query(department)).status_code == 404
    assert client.get(URL, query(department, format="csv")).status_code == 404


def test_enc_045_each_activity_links_its_margin_only_with_mg6(as_role, make_admin):  # noqa: F811
    """La junta veu l'informe i el marge en consulta, però no té el menú «Activitats»: hi arriba
    d'aquí. Agrupat per subtipus o projecte, una fila són diverses activitats: cap enllaç."""
    manager, treasurer = make_admin(R.COURSES_MANAGER), make_admin(R.TREASURER)
    first, second = environmental(manager, None), environmental(manager, None)
    frozen(first, 13050, treasurer)
    frozen(second, 8200, treasurer)
    links = [
        f'href="{reverse("administration:activity_margin", args=[a.pk])}"' for a in (first, second)
    ]
    board = as_role(R.BOARD)
    html = main_of(board.get(URL, query(general())).content.decode())
    assert all(link in html for link in links)
    assert board.get(reverse("administration:activity_margin", args=[first.pk])).status_code == 200
    grouped = main_of(board.get(URL, query(general(), agrupacio="subtype")).content.decode())
    assert "Marge: Neteja" in grouped and not any(link in grouped for link in links)
    RolePermission.objects.filter(
        role__code=R.BOARD, permission_code="expenses.margin.view"
    ).delete()
    html = main_of(as_role(R.BOARD).get(URL, query(general())).content.decode())
    assert "130,50\xa0€" in html and not any(link in html for link in links)
