"""Gràfics accessibles amb taula alternativa al dashboard (T-M08-11; CA-M08-11; design-system
§6.30). L'accés (DB1) no canvia: `test_views.test_ca_m08_01_and_12_only_db1_opens_the_dashboard`.
Només dades inventades."""

import datetime
import re

import pytest
from django.core.cache import cache
from django.urls import reverse

from apps.core.models import Role
from apps.core.permission_catalog import CATALOG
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
        ([1, 1000], [1, 100]),  # una xifra positiva petita té barra (mínim 1)
        ([1, 200], [1, 100]),
    ],
)
def test_ca_m08_11_the_bar_is_a_whole_percent_of_the_largest_figure(values, expected):
    assert views.percents(values) == expected


def _page(make_admin, monkeypatch, cells, total, blocks=None):  # noqa: F811
    cache.clear()
    breakdown = Breakdown("", cells, total)
    blocks = blocks or {"active_by_type": Block("active_by_type", breakdowns=(breakdown,))}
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
    # «Què vol dir?» fa servir el plegable de la taula (auditoria P2): es mira el text del gràfic.
    assert "grafic-files" not in page and "Veure-ho en una taula" not in page


@pytest.mark.django_db
def test_ca_m08_11_the_scale_comes_only_from_the_shown_figures(make_admin, monkeypatch):  # noqa: F811
    cells = {"a": Cell(20, HIDDEN), "b": Cell(8, SHOWN)}
    response, page = _page(make_admin, monkeypatch, cells, Cell(28, SHOWN))
    assert response.context["blocks"][0]["breakdowns"][0]["files"] == [
        ("a", "amagat", None),
        ("b", "8", 100),
    ]
    assert page.count('class="grafic-barra"') == 1


@pytest.mark.django_db
def test_ca_m08_11_joins_and_leaves_share_one_scale_and_keep_their_titles(
    make_admin,  # noqa: F811
    monkeypatch,
):
    month, other = datetime.date(2026, 1, 1), datetime.date(2026, 2, 1)
    joined = Breakdown("joined", {month: Cell(12, SHOWN)}, Cell(12, SHOWN))
    # La de 50 és amagada: no entra al màxim comú.
    left = Breakdown("left", {month: Cell(4, SHOWN), other: Cell(50, HIDDEN)}, Cell(54, SHOWN))
    blocks = {"joins_and_leaves": Block("joins_and_leaves", breakdowns=(joined, left))}
    response, _page_html = _page(make_admin, monkeypatch, {}, None, blocks)
    block = response.context["blocks"][0]
    assert [f[2] for f in block["breakdowns"][0]["files"]] == [100]
    assert [f[2] for f in block["breakdowns"][1]["files"]] == [33, None]
    assert block["hide_title"] is False  # «Altes» i «Baixes» diuen quin gràfic és cada un


@pytest.mark.django_db
def test_ca_m08_11_a_single_chart_hides_the_title_that_repeats_the_card(make_admin, monkeypatch):  # noqa: F811
    response, _page_html = _page(make_admin, monkeypatch, {"a": Cell(8, SHOWN)}, Cell(8, SHOWN))
    assert response.context["blocks"][0]["hide_title"] is True


@pytest.mark.django_db
def test_p847_the_chart_and_its_table_show_the_same_rounded_total(make_admin, monkeypatch):  # noqa: F811
    """Amb un grup amagat, el total del gràfic i el de la taula alternativa diuen «≈ 15» (13
    arrodonit a 5), dins de `.grafic-total`; les files, les mateixes xifres a tots dos llocs."""
    cells, total = privacy.suppress({"tipus-a": 8, "tipus-b": 1, "tipus-c": 4}, 3, 5)
    response, page = _page(make_admin, monkeypatch, cells, total)
    assert response.context["blocks"][0]["breakdowns"][0]["total"] == "≈ 15"
    assert re.search(r'<p class="grafic-total">Total: <span class="xifra-viva">≈ 15</span>', page)
    table = re.search(r'<details class="grafic-taula">.*?</details>', page, re.S).group(0)
    assert re.search(r">Total</th><td[^>]*>≈ 15</td>", table)
    chart = re.findall(r'<span class="grafic-valor[^"]*">([^<]*)</span>', page)
    cells = r'<td class="xifra-viva cel-import" data-etiqueta="Xifra">([^<]*)</td>'
    assert chart == re.findall(cells, table)
    assert chart == ["8", "menys de 3", "amagat"]


@pytest.mark.django_db
def test_p870_a_total_of_4_with_a_hidden_group_says_less_than_5_in_the_chart_and_the_table(
    make_admin,  # noqa: F811
    monkeypatch,
):
    """P-870 B (decisió 112): «menys de 5» al gràfic i a la taula alternativa; el 4, igual."""
    cells, total = privacy.suppress({"tipus-a": 0, "tipus-b": 4}, 3, 5)
    response, page = _page(make_admin, monkeypatch, cells, total)
    assert response.context["blocks"][0]["breakdowns"][0]["total"] == "menys de 5"
    total_html = r'<p class="grafic-total">Total: <span class="xifra-viva">menys de 5</span>'
    assert re.search(total_html, page)
    table = re.search(r'<details class="grafic-taula">.*?</details>', page, re.S).group(0)
    assert re.search(r">Total</th><td[^>]*>menys de 5</td>", table)
    chart = re.findall(r'<span class="grafic-valor[^"]*">([^<]*)</span>', page)
    assert chart == ["menys de 3", "4"]
    assert "≈" not in page


@pytest.mark.django_db
def test_p847_without_a_hidden_group_the_total_is_exact(make_admin, monkeypatch):  # noqa: F811
    cells, total = privacy.suppress({"tipus-a": 8, "tipus-b": 4}, 3, 5)
    response, page = _page(make_admin, monkeypatch, cells, total)
    assert response.context["blocks"][0]["breakdowns"][0]["total"] == "12"
    assert "≈" not in page


@pytest.mark.django_db
def test_p847_only_the_administrator_edits_the_rounding_step(make_admin):  # noqa: F811
    """AJ08-6 (catàleg del nucli i matriu, core/0095): nom llegible a la pantalla d'ajustos; el RCS,
    amb «Cons.» de l'apartat, el veu però no el canvia. El pas nou val per al càlcul següent."""
    key = privacy.TOTAL_ROUNDING_STEP
    permission = CATALOG[f"settings.edit.{key}"]
    assert permission.requires == ("settings.section.dashboard",)
    section = reverse("administration:settings_section", args=["dashboard"])
    detail = reverse("administration:setting_detail", args=["dashboard", key])
    admin = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    page = admin.get(section).content.decode()
    assert "arrodoniment dels totals amb grups amagats al dashboard (P-847)" in page
    assert admin.post(detail, {"value": "10", "note": "Prova"}).status_code == 302
    assert privacy.total_rounding_step() == 10
    assert privacy.suppress({"A": 12, "B": 1}, 3, privacy.total_rounding_step())[1].label(3) == (
        "≈ 10"
    )
    manager = admin_client(make_admin(Role.Code.COURSES_MANAGER))
    assert manager.post(detail, {"value": "20", "note": "Prova"}).status_code == 404
    assert privacy.total_rounding_step() == 10
