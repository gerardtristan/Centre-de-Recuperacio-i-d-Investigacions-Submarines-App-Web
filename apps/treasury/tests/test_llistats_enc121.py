"""ENC-121 (a) (decisió 134, lot A): moviments i conciliació amb el servei comú de llistats. Proven:
(1) cerca, dates i ordre; (2) els filtres que ja hi havia, també des dels enllaços; (3) l'IBAN no
és mai un camp de cerca. Només dades inventades."""

from datetime import date

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.imports import bank_statement
from apps.core.models import AuditEntry, Payment, Person, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments.tests.test_payments_list import fee
from apps.treasury import views
from apps.treasury.models import Movement, StatementLineState, TreasuryAccount
from apps.treasury.references import transfer_reference
from apps.treasury.tests.test_exports import EXPORT, download
from apps.treasury.tests.test_reconciliation import lines
from apps.treasury.tests.test_record_income import new_transit, paid, record
from apps.treasury.tests.test_views import MOVEMENTS, adjustment, cash, client_for  # noqa: F401

pytestmark = pytest.mark.django_db
R = Role.Code
LINES = reverse("administration:treasury_reconciliation")
IBAN = "ES91 2100 0418 4502 0005 1332"  # l'exemple públic de la norma


@pytest.fixture
def account(make_admin):  # noqa: F811
    return make_admin(R.TREASURER)


@pytest.fixture
def treasurer(account):
    return client_for(account)


def without(code):
    RolePermission.objects.filter(role__code=R.TREASURER, permission_code=code).delete()


# --- Moviments ---------------------------------------------------------------------------------


@pytest.fixture
def movements(make_person, cash):  # noqa: F811
    payment = paid(make_person("Núria", "Coll"), amount=9000)
    Payment.objects.filter(pk=payment.pk).update(provider_reference="ORD-PROVA-77")
    new_transit()
    record(payment)
    return {
        "quota": Movement.objects.get(payment=payment),
        "arqueig": adjustment(cash, amount=123450, on=date(2026, 11, 20)),
        "sobra": adjustment(
            cash, direction=Movement.Direction.IN, amount=350, on=date(2026, 11, 21)
        ),
    }


def found(response, movements):
    assert response.status_code == 200
    names = {movement.pk: name for name, movement in movements.items()}
    return [names[row["movement"].pk] for row in response.context["rows"]]


def test_1_movements_by_concept_amount_and_reference(treasurer, movements):
    reference = transfer_reference(movements["quota"].payment.charge)
    for text, expected in {
        "caixa ARQUEIG": ["sobra", "arqueig"],
        "-1.234,50 €": ["arqueig"],
        "1234,50": ["arqueig"],
        reference.replace("-", " ").lower(): ["quota"],
        "ord-prova-77": ["quota"],
        "Núria": [],  # el llistat no ensenya cap nom, i tampoc no s'hi busca
        "res de res": [],
    }.items():
        assert found(treasurer.post(MOVEMENTS, {"q": text}), movements) == expected, text


def test_1_the_provider_reference_is_only_for_who_can_export(treasurer, movements):
    without(views.EXPORT)
    assert found(treasurer.post(MOVEMENTS, {"q": "ord-prova-77"}), movements) == []


def test_1_movements_by_date_and_order(treasurer, movements):
    def ask(**params):
        return found(treasurer.get(MOVEMENTS, params), movements)

    assert ask(des_de="2026-11-20", fins_a="2026-11-20") == ["arqueig"]
    assert ask() == ask(ordre="payment__charge") == ["sobra", "arqueig", "quota"]
    assert ask(ordre="data") == ["quota", "arqueig", "sobra"]
    assert ask(ordre="import") == ["arqueig", "sobra", "quota"]  # una sortida és negativa


def test_2_the_link_of_an_account_still_filters(treasurer, movements, cash):  # noqa: F811
    assert found(treasurer.get(MOVEMENTS, {"account": cash.pk}), movements) == ["sobra", "arqueig"]
    response = treasurer.post(
        MOVEMENTS, {"account": cash.pk, "q": "caixa"}, headers={"HX-Request": "true"}
    )
    assert response["HX-Replace-Url"] == f"{MOVEMENTS}?account={cash.pk}"


def test_the_export_takes_the_text_and_the_record_does_not_keep_it(treasurer, movements):
    _response, rows = download(treasurer, q="1.234,50")
    assert len(rows) == 2 and rows[1][6] == "1234,50"
    details = AuditEntry.objects.get(action=views.EXPORTED).details
    assert details == {"filters": {"search": True}, "rows": 1}


def test_an_export_with_wrong_dates_shows_the_list_with_the_error(treasurer, movements):
    response = treasurer.post(EXPORT, {"des_de": "2026-11-14", "fins_a": "2026-11-01"})
    html = main_of(response.content.decode())
    assert "La data final és anterior a la inicial." in html
    assert f'action="{MOVEMENTS}"' in html  # la barra torna a ser la del llistat
    assert not AuditEntry.objects.filter(action=views.EXPORTED).exists()


# --- Conciliació -------------------------------------------------------------------------------


@pytest.fixture
def statement(account, make_person):
    quota = fee(make_person("Núria", "Coll"), "Quota 2027", 9000)
    rows = lines(
        account,
        (9000, f"TRANSF {transfer_reference(quota)}"),
        (-450, "COMISSIO MANTENIMENT"),
        (6000, bank_statement.mask(f"REBUT DE {IBAN} ESCOLA")),
    )
    client_for(account).get(LINES)  # calcula les propostes
    return {"quota": rows[0], "comissio": rows[1], "escola": rows[2], "charge": quota}


def listed(response, statement):
    assert response.status_code == 200
    names = {line.pk: name for name, line in statement.items() if name != "charge"}
    return [names[row["line"].pk] for row in response.context["rows"]]


def test_1_lines_by_concept_amount_reference_and_person(treasurer, statement):
    for text, expected in {
        "comissió": ["comissio"],
        "4,50": ["comissio"],
        "-4,50": ["comissio"],
        transfer_reference(statement["charge"]).replace("-", ""): ["quota"],
        "coll quota": ["quota"],  # la persona i el concepte del càrrec proposat
        "res de res": [],
    }.items():
        assert listed(treasurer.post(LINES, {"q": text}), statement) == expected, text


def test_1_without_p4_or_once_anonymised_a_name_finds_no_line(treasurer, statement):
    assert listed(treasurer.post(LINES, {"q": "coll"}), statement) == ["quota"]
    person = statement["charge"].person
    Person.objects.filter(pk=person.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0042"
    )
    assert listed(treasurer.post(LINES, {"q": "coll"}), statement) == []
    Person.objects.filter(pk=person.pk).update(status=Person.Status.ACTIVE, anonymous_ref=None)
    without("members.list")
    response = treasurer.post(LINES, {"q": "coll"})
    assert listed(response, statement) == []
    assert "referència o persona" not in response.content.decode()
    assert listed(treasurer.post(LINES, {"q": "quota"}), statement) == ["quota"]


def test_1_lines_by_date_and_order(treasurer, statement):
    def ask(**params):
        return listed(treasurer.get(LINES, params), statement)

    day = statement["comissio"].value_date.isoformat()
    assert ask(des_de=day, fins_a=day) == ["comissio"]
    assert ask() == ask(ordre="res") == ["escola", "comissio", "quota"]
    assert ask(ordre="import") == ["comissio", "escola", "quota"]


def test_1_a_line_with_two_charges_comes_out_once(treasurer, statement, make_person):
    state = StatementLineState.objects.get(statement_line=statement["quota"])
    state.proposed_charges.add(fee(make_person("Biel", "Coll"), "Quota 2027", 9000))
    states = StatementLineState.objects.all()
    assert views._found_lines(states, {"q": "coll"}, names=True).count() == 1


def test_2_the_tiles_and_the_text_filter_together(treasurer, statement):
    assert listed(treasurer.get(LINES, {"estat": "proposed"}), statement) == ["quota"]
    response = treasurer.post(LINES, {"estat": "proposed", "q": "comissio"})
    html = main_of(response.content.decode())
    assert "Cap línia amb aquests filtres." in html
    assert 'href="?estat=proposed" aria-current="true"' in html
    assert "<b>2</b>" in html  # els comptadors, sempre del total


def test_2_a_filter_without_text_goes_to_the_address(treasurer, statement):
    response = treasurer.post(LINES, {"estat": "pending"})
    assert response.status_code == 302
    assert response.url == f"{LINES}?estat=pending#llistat-resum"


def test_3_an_account_number_is_never_found(treasurer, statement, movements):
    TreasuryAccount.objects.filter(kind="bank").update(last4="1332")
    for text in (IBAN, IBAN.replace(" ", ""), "2100 0418", "1332"):
        assert listed(treasurer.post(LINES, {"q": text}), statement) == [], text
        assert found(treasurer.post(MOVEMENTS, {"q": text}), movements) == [], text


def test_the_queries_do_not_grow_with_the_rows(treasurer, account, statement, make_person):
    def queries():
        treasurer.get(LINES)  # el primer cop desa les propostes noves
        with CaptureQueriesContext(connection) as captured:
            response = treasurer.post(LINES, {"q": "coll"})
        return len(response.context["rows"]), len(captured)

    rows, few = queries()
    quotas = [fee(make_person("Biel", "Coll"), "Quota 2027", 9000) for _n in range(6)]
    lines(account, *[(9000, f"TRANSF {transfer_reference(quota)}") for quota in quotas])
    assert queries() == (rows + 6, few)
