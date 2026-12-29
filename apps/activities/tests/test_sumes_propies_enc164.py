"""ENC-164 (decisió 134; RN-M02-71): les sumes i el fitxer de les dades pròpies a «Medi ambient».
Només dades inventades."""

import csv
import io
from decimal import Decimal

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.activities import catalogue, custom_fields
from apps.activities.models import Activity
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .test_dades_propies_enc164 import WATER, a_field, change
from .test_environment import env_outing, manager  # noqa: F401 (fixture)
from .test_medi_ambient_pestanyes_enc147 import (  # noqa: F401 (fixtures)
    RESULTS,
    board,
    outings,
    rows_of,
    text,
)
from .test_valors_propis_enc164 import CARD, record

pytestmark = pytest.mark.django_db


@pytest.fixture
def fields(manager, outings):  # noqa: F811
    """Metres i hectàrees, un import i una llista, a les activitats de l'ENC-147."""
    metres = a_field(manager)
    hectares = a_field(manager, name="Praderia vista", unit="ha")
    cost = a_field(manager, name="Cost de la barca", kind="euros", unit="")
    water = a_field(manager, unit="", **WATER)
    for title, values in (
        ("Neteja A", {metres: Decimal("1000.5"), cost: 123450, water: "Bona"}),
        ("Neteja B", {metres: Decimal("0.25"), hectares: Decimal("2")}),
        ("Cens C", {hectares: Decimal("-0.5"), cost: 50}),
    ):
        record(Activity.objects.get(title=title), manager, values)
    return metres, hectares, cost, water


def summed(rows):
    return {field.name: shown.replace("\xa0", " ") for field, _value, shown in rows if shown}


def header_of(response):
    content = response.content.decode("utf-8-sig")
    return next(csv.reader(io.StringIO(content), delimiter=";"))


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({}, {"Superfície netejada": "1.000,75 m²", "Praderia vista": "1,5 ha",
              "Cost de la barca": "1.235,00 €"}),
        ({"projecte": "platges"}, {"Superfície netejada": "0,25 m²", "Praderia vista": "1,5 ha",
                                   "Cost de la barca": "0,50 €"}),
        ({"subtipus": "neteja"}, {"Superfície netejada": "1.000,75 m²", "Praderia vista": "2 ha",
                                  "Cost de la barca": "1.234,50 €"}),
        ({"des_de": "2027-05-01"}, {}),
    ],
)  # fmt: skip
def test_criterion_5_each_unit_has_its_own_sum(board, outings, fields, filters, expected):  # noqa: F811
    """I són les de les files filtrades. El que no és un nombre ni un import no se suma."""
    filters = {k: outings[v].pk if v in outings else v for k, v in filters.items()}
    response = board.get(RESULTS, filters)
    assert summed(response.context["totals"]["custom"]) == expected
    page = text(response).replace("\xa0", " ")
    for name, shown in expected.items():
        assert f"<dt>{name}</dt><dd>{shown}</dd>" in page


def test_the_groups_add_up_to_the_total(board, outings, fields):  # noqa: F811
    for shown in ("projecte", "subtipus"):
        response = board.get(RESULTS, {"mostra": shown})
        totals = response.context["totals"]["custom"]
        groups = [group["custom"] for group in response.context["groups"]]
        assert len(groups) > 1 and len(totals) == 3
        for position, (field, total, _text) in enumerate(totals):
            assert all(group[position][0] == field for group in groups)
            assert sum(group[position][1] or 0 for group in groups) == total
        assert "1,5 ha" in text(response).split("<tfoot>", 1)[1]


def test_the_file_has_a_column_for_each_field(board, manager, outings, fields):  # noqa: F811
    metres, _hectares, _cost, water = fields
    a_field(manager, name="Encara sense valors")
    empty = a_field(manager, name="Desactivat sense valors")
    a_field(manager, name="De la fitxa", **CARD)  # P-1345
    for field in (empty, water):
        catalogue.set_active(field, False, by=manager)
    change(metres, manager, name="=1+1")  # una fórmula al nom no s'executa
    response = board.post(RESULTS, {"format": "csv", "ordre": "data"})
    assert header_of(response)[8:] == [
        "'=1+1 (m²)", "Cost de la barca (€)", "Encara sense valors (m²)", "Praderia vista (ha)",
        "Transparència de l'aigua",
    ]  # fmt: skip
    assert [row[8:] for row in rows_of(response)] == [
        ["1000,5", "1234,50", "", "", "Bona"],
        ["0,25", "", "", "2", ""],
        ["", "0,50", "", "'-0,5", ""],
        ["", "", "", "", ""],
    ]


def test_the_grouped_file_has_the_same_sums(board, outings, fields):  # noqa: F811
    response = board.post(RESULTS, {"mostra": "subtipus", "format": "csv"})
    assert header_of(response)[4:] == [
        "Cost de la barca (€)", "Praderia vista (ha)", "Superfície netejada (m²)",
    ]  # fmt: skip
    assert [row[4:] for row in rows_of(response)] == [["0,50", "'-0,5", ""],
                                                      ["1234,50", "2", "1000,75"]]  # fmt: skip


def test_a_deactivated_field_keeps_adding_up(board, manager, outings, fields):  # noqa: F811
    catalogue.set_active(fields[0], False, by=manager)
    response = board.get(RESULTS)
    assert summed(response.context["totals"]["custom"])["Superfície netejada"] == "1.000,75 m²"


@pytest.mark.parametrize("data", [{}, {"mostra": "projecte"}, {"format": "csv"}])
def test_the_queries_do_not_grow(board, manager, outings, fields, data):  # noqa: F811
    def queries():
        with CaptureQueriesContext(connection) as found:
            assert board.post(RESULTS, data, follow=True).status_code == 200
        return len(found)

    queries()
    before = queries()
    for n in range(3):
        field = a_field(manager, name=f"Camp {n}")
        record(env_outing(manager, title=f"Neteja {n}"), manager, {field: Decimal(n)})
    assert custom_fields.columns() and queries() == before
