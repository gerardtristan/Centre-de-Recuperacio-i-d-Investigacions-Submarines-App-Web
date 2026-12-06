"""Gràfics accessibles amb taula alternativa al dashboard (T-M08-11; CA-M08-11; design-system
§6.30). L'accés (DB1) no canvia: `test_views.test_ca_m08_01_and_12_only_db1_opens_the_dashboard`.
Només dades inventades."""

import re

import pytest
from django.core.cache import cache
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.dashboard import panels, privacy, views
from apps.dashboard.panels import Block, Breakdown
from apps.dashboard.privacy import BELOW, HIDDEN, SHOWN, Cell

URL = reverse("administration:dashboard")


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([5, 10, 0], [50, 100, 0]),
        ([3, 7], [43, 100]),
        ([0, 0], [0, 0]),  # tot a zero: cap divisió per zero
        ([], []),
        ([None, 4, None], [None, 100, None]),  # amagades: sense barra
        ([None], [None]),
        ([-500, 1000], [0, 100]),  # un saldo negatiu no té barra (P-832)
        ([-300], [0]),
    ],
)
def test_ca_m08_11_the_bar_is_a_whole_percent_of_the_largest_figure(values, expected):
    assert views.percents(values) == expected


def _page(make_admin, monkeypatch, cells, total):  # noqa: F811
    cache.clear()
    breakdown = Breakdown("", cells, total)
    blocks = {"active_by_type": Block("active_by_type", breakdowns=(breakdown,))}
    monkeypatch.setattr(panels, "panel", lambda *a, **k: blocks)
    monkeypatch.setattr(privacy, "min_group_size", lambda at=None: 3)
    response = admin_client(make_admin(Role.Code.ADMINISTRATOR)).get(URL)
    cache.clear()
    return response, main_of(response.content.decode())


@pytest.mark.django_db
def test_ca_m08_11_hidden_figures_have_no_bar_and_the_table_has_the_same_figures(
    make_admin,  # noqa: F811
    monkeypatch,
):
    cells = {"tipus-a": Cell(8, SHOWN), "tipus-b": Cell(1, BELOW), "tipus-c": Cell(4, HIDDEN)}
    response, page = _page(make_admin, monkeypatch, cells, Cell(13, SHOWN))
    files = response.context["blocks"][0]["breakdowns"][0]["files"]
    assert files == [
        ("tipus-a", "8", 100),
        ("tipus-b", "menys de 3", None),
        ("tipus-c", "amagat", None),
    ]
    assert "css/grafic.css" in response.content.decode()
    assert page.count('class="grafic-barra"') == 1  # només la xifra que es veu
    table = re.search(r'<details class="grafic-taula">.*?</details>', page, re.S).group(0)
    for label, figure in (("tipus-a", "8"), ("tipus-b", "menys de 3"), ("tipus-c", "amagat")):
        assert re.search(rf">{label}</th><td[^>]*>{figure}</td>", table)
    assert re.search(r">Total</th><td[^>]*>13</td>", table)
    assert '<table class="taula">' not in page.replace(table, "")  # la taula antiga ja no hi és


@pytest.mark.django_db
def test_ca_m08_11_without_rows_it_says_there_is_no_data(make_admin, monkeypatch):  # noqa: F811
    response, page = _page(make_admin, monkeypatch, {}, Cell(0, SHOWN))
    assert response.context["blocks"][0]["breakdowns"][0]["files"] == []
    assert "Sense dades en aquest període." in page
    assert "grafic-files" not in page and "grafic-taula" not in page
