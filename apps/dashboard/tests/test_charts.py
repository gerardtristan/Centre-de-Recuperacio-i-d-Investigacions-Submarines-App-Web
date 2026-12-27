"""Gràfics accessibles amb taula alternativa al dashboard (T-M08-11; CA-M08-11; design-system
§6.30). L'accés (DB1) no canvia: `test_views.test_ca_m08_01_and_12_only_db1_opens_the_dashboard`.
Les xifres són exactes, també les petites, i el total és la suma de les files (ENC-128, decisió
134; RN-M08-02). Només dades inventades."""

import datetime
import re

import pytest
from django.core.cache import cache
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.dashboard import panels, views
from apps.dashboard.panels import Block, Breakdown

URL = reverse("administration:dashboard")


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([5, 10, 0], [50, 100, 0]),
        ([3, 7], [43, 100]),
        ([0, 0], [0, 0]),  # tot a zero: cap divisió per zero
        ([], []),
        ([-500, 1000], [0, 100]),  # un saldo negatiu no té barra (P-832)
        ([-300], [0]),
        ([1, 1000], [1, 100]),  # una xifra positiva petita té barra (mínim 1)
        ([1, 200], [1, 100]),
    ],
)
def test_ca_m08_11_the_bar_is_a_whole_percent_of_the_largest_figure(values, expected):
    assert views.percents(values) == expected


def _page(make_admin, monkeypatch, cells, blocks=None):  # noqa: F811
    cache.clear()
    breakdown = Breakdown("", cells, sum(cells.values()))
    blocks = blocks or {"active_by_type": Block("active_by_type", breakdowns=(breakdown,))}
    monkeypatch.setattr(panels, "panel", lambda *a, **k: blocks)
    response = admin_client(make_admin(Role.Code.ADMINISTRATOR)).get(URL)
    cache.clear()
    return response, main_of(response.content.decode())


@pytest.mark.django_db
@pytest.mark.parametrize(
    "cells",
    [
        {"tipus-a": 8, "tipus-b": 1, "tipus-c": 4},  # abans: «menys de 3», «amagat» i «≈ 15»
        {"tipus-a": 0, "tipus-b": 4},  # abans: «menys de 3» i total «menys de 5» (P-870)
        {"tipus-a": 1},  # una sola persona
        {"tipus-a": 8, "tipus-b": 4},
    ],
)
def test_enc128_the_chart_and_its_table_show_the_exact_figures_and_their_sum(
    make_admin,  # noqa: F811
    monkeypatch,
    cells,
):
    """Criteri 2 de l'ENC-128 (CA-M08-11): cada fila diu la seva xifra exacta i té barra; el total
    del gràfic i el de la taula alternativa són la suma de les files."""
    response, page = _page(make_admin, monkeypatch, cells)
    breakdown = response.context["blocks"][0]["breakdowns"][0]
    figures = [str(value) for value in cells.values()]
    total = str(sum(cells.values()))
    assert [(label, figure) for label, figure, _pc in breakdown["files"]] == list(
        zip(cells, figures, strict=True)
    )
    assert breakdown["total"] == total
    assert "css/grafic.css" in response.content.decode()
    assert page.count('class="grafic-barra"') == len(cells)  # cap fila sense barra
    assert re.search(
        rf'<p class="grafic-total">Total: <span class="xifra-viva">{total}</span>', page
    )
    table = re.search(r'<details class="grafic-taula">.*?</details>', page, re.S).group(0)
    assert re.search(rf">Total</th><td[^>]*>{total}</td>", table)
    chart = re.findall(r'<span class="grafic-valor[^"]*">([^<]*)</span>', page)
    in_table = r'<td class="xifra-viva cel-import" data-etiqueta="Xifra">([^<]*)</td>'
    assert chart == re.findall(in_table, table) == figures
    assert sum(int(figure) for figure in chart) == int(total)
    for gone in ("≈", "menys de", ">amagat<", "es-amagada"):
        assert gone not in page, gone
    assert '<table class="taula">' not in page.replace(table, "")  # la taula antiga ja no hi és


@pytest.mark.django_db
def test_ca_m08_11_without_rows_it_says_there_is_no_data(make_admin, monkeypatch):  # noqa: F811
    response, page = _page(make_admin, monkeypatch, {})
    assert response.context["blocks"][0]["breakdowns"][0]["files"] == []
    assert "Sense dades en aquest període." in page
    assert "grafic-files" not in page and "grafic-taula" not in page


@pytest.mark.django_db
def test_ca_m08_11_joins_and_leaves_share_one_scale_and_keep_their_titles(
    make_admin,  # noqa: F811
    monkeypatch,
):
    month, other = datetime.date(2026, 1, 1), datetime.date(2026, 2, 1)
    joined = Breakdown("joined", {month: 12}, 12)
    left = Breakdown("left", {month: 4, other: 50}, 54)  # el 50 és el màxim comú
    blocks = {"joins_and_leaves": Block("joins_and_leaves", breakdowns=(joined, left))}
    response, _page_html = _page(make_admin, monkeypatch, {}, blocks)
    block = response.context["blocks"][0]
    assert [f[2] for f in block["breakdowns"][0]["files"]] == [24]
    assert [f[2] for f in block["breakdowns"][1]["files"]] == [8, 100]
    assert block["hide_title"] is False  # «Altes» i «Baixes» diuen quin gràfic és cada un


@pytest.mark.django_db
def test_ca_m08_11_a_single_chart_hides_the_title_that_repeats_the_card(make_admin, monkeypatch):  # noqa: F811
    response, _page_html = _page(make_admin, monkeypatch, {"a": 8})
    assert response.context["blocks"][0]["hide_title"] is True
