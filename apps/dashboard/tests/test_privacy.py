"""Supressió de grups petits (T-M08-03; RN-M08-02; CA-M08-03; P-487)."""

import pytest

from apps.core import business_settings
from apps.core.models import Setting
from apps.dashboard import privacy
from apps.dashboard.privacy import BELOW, HIDDEN, ROUNDED, SHOWN, Cell, suppress


def states(cells):
    return {key: (cell.value, cell.state) for key, cell in cells.items()}


def labels(cells, n=3):
    return [cell.label(n) for cell in cells.values()]


def test_ca_m08_03_two_small_cells_say_less_than_n_and_the_total_is_shown():
    cells, total = suppress({"A": 120, "B": 40, "C": 2, "D": 1}, 3, 5)
    assert labels(cells) == ["120", "40", "menys de 3", "menys de 3"]
    assert total == Cell(163, ROUNDED, 165) and total.label(3) == "≈ 165"  # P-847


def test_ca_m08_03_one_small_cell_also_hides_the_next_smallest():
    cells, total = suppress({"A": 120, "B": 40, "C": 7, "D": 2}, 3, 5)
    assert states(cells) == {
        "A": (120, SHOWN), "B": (40, SHOWN), "C": (7, HIDDEN), "D": (2, BELOW),
    }  # fmt: skip
    assert labels(cells) == ["120", "40", "amagat", "menys de 3"]
    assert total.label(3) == "≈ 170"


def test_nothing_is_hidden_when_every_cell_reaches_the_minimum():
    cells, total = suppress({"A": 3, "B": 10}, 3, 5)
    assert states(cells) == {"A": (3, SHOWN), "B": (10, SHOWN)}
    assert total == Cell(13, SHOWN)


def test_a_tie_for_the_next_smallest_hides_the_first_in_order():
    cells, _ = suppress({"A": 5, "B": 1, "C": 5}, 3, 5)
    assert states(cells) == {"A": (5, HIDDEN), "B": (1, BELOW), "C": (5, SHOWN)}


def test_zero_is_also_less_than_n_but_hides_nobody():
    """P-649: el zero surt «menys de N», però no obliga a amagar res més (no és cap persona)."""
    cells, total = suppress({"A": 0, "B": 9, "C": 4}, 3, 5)
    assert states(cells) == {"A": (0, BELOW), "B": (9, SHOWN), "C": (4, SHOWN)}
    assert labels(cells) == ["menys de 3", "9", "4"] and total.label(3) == "≈ 15"


def test_p649_two_small_cells_adding_less_than_n_also_hide_the_next_smallest():
    """{gen: 0, feb: 1, mar: 4}: sense amagar el 4, total − 4 = 1 deia que al febrer n'hi havia
    una (la regla anterior només mirava si hi havia una sola cel·la petita)."""
    cells, total = suppress({"gen": 0, "feb": 1, "mar": 4}, 3, 5)
    assert labels(cells) == ["menys de 3", "menys de 3", "amagat"]
    assert total.label(3) == "≈ 5"


def test_p649_small_cells_adding_n_or_more_hide_nothing_else():
    cells, _ = suppress({"A": 1, "B": 2, "C": 8, "D": 30}, 3, 5)
    assert labels(cells) == ["menys de 3", "menys de 3", "8", "30"]


def test_p649_only_zeros_below_hide_nothing_else():
    cells, total = suppress({"A": 0, "B": 0, "C": 5}, 3, 5)
    assert labels(cells) == ["menys de 3", "menys de 3", "5"] and total.label(3) == "≈ 5"


def test_two_cells_one_small_hides_both_and_keeps_the_total():
    cells, total = suppress({"A": 120, "B": 2}, 3, 5)
    assert states(cells) == {"A": (120, HIDDEN), "B": (2, BELOW)}
    assert total == Cell(122, ROUNDED, 120)


def test_a_single_small_cell_hides_the_total_too():
    cells, total = suppress({"A": 2}, 3, 5)
    assert states(cells) == {"A": (2, BELOW)}
    assert total.label(3) == "menys de 5"  # per sota del pas, com a la P-870


def test_a_single_big_cell_shows_everything():
    cells, total = suppress({"A": 8}, 3, 5)
    assert states(cells) == {"A": (8, SHOWN)} and total == Cell(8, SHOWN)


def test_an_empty_breakdown():
    assert suppress({}, 3, 5) == ({}, Cell(0, SHOWN))


@pytest.mark.parametrize("n", [2, 10])
def test_the_minimum_is_a_parameter(n):
    cells, _ = suppress({"A": 9, "B": 9, "C": 1}, n, 5)
    assert labels(cells, n)[2] == f"menys de {n}"
    assert [cell.state for cell in cells.values()] == (
        [HIDDEN, SHOWN, BELOW] if n == 2 else [BELOW, BELOW, BELOW]
    )


@pytest.mark.django_db
def test_p487_the_minimum_is_a_setting_of_3_from_2_to_10():
    setting = Setting.objects.get(key=privacy.MIN_GROUP_SIZE)
    assert (setting.module, setting.value_type, setting.min_value, setting.max_value) == (
        "dashboard", "integer", 2, 10,
    )  # fmt: skip
    assert privacy.min_group_size() == 3 == business_settings.get(privacy.MIN_GROUP_SIZE)


def test_a_total_below_the_minimum_is_hidden_too():
    """Trobat a la T-M08-14 amb la llavor: 1 baixa a l'any, tots els mesos «menys de 3» i el
    total «1» deixava saber que només n'hi havia una (P-648)."""
    cells, total = suppress({"gener": 0, "febrer": 1, "març": 0}, 3, 5)
    assert labels(cells) == ["menys de 3", "menys de 3", "menys de 3"]
    assert total.label(3) == "menys de 5"  # i per sota del pas (P-870)
    assert suppress({"A": 0, "B": 5}, 3, 5)[1].label(3) == "≈ 5"  # arriba al pas: es veu (P-847)


# --- Totals aproximats (P-847, decisió 111) ---------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [(0, 0), (1, 0), (2, 0), (3, 5), (7, 5), (12, 10), (13, 15), (15, 15), (1003, 1005)],
)
def test_p847_a_total_is_rounded_half_up_to_the_nearest_step(value, expected):
    """Mig cap amunt, sense mínim (decisió 111); un total així no surt mai «≈ 0» (P-870)."""
    assert privacy.round_total(value, 5) == expected


def test_p847_half_way_rounds_up_and_a_step_of_one_keeps_the_figure():
    assert privacy.round_total(25, 10) == 30 and privacy.round_total(24, 10) == 20
    assert [privacy.round_total(v, 1) for v in (0, 1, 7, 1003)] == [0, 1, 7, 1003]


def test_p847_without_any_hidden_group_the_total_is_exact():
    _, total = suppress({"A": 12, "B": 9}, 3, 5)
    assert total == Cell(21, SHOWN) and total.label(3) == "21"


def test_p847_a_total_with_a_hidden_group_is_rounded_and_says_so():
    _, total = suppress({"A": 12, "B": 9, "C": 1}, 3, 5)
    assert total.state == ROUNDED and total.label(3) == "≈ 20"


@pytest.mark.parametrize("january", [0, 1, 2])
def test_p847_two_periods_no_longer_give_away_the_hidden_group(january):
    """L'exemple de P-847: «Aquest any» amb gener petit i juny amagat i «Aquest mes» (juny, 5).
    Sense arrodonir, 6 − 5 = 1 deia gener; ara, amb gener 0, 1 o 2, l'any diu el mateix."""
    year_cells, year = suppress({"gener": january, "juny": 5}, 3, 5)
    _, month = suppress({"juny": 5}, 3, 5)
    assert year.value - month.value == january  # el que es deduïa amb el total exacte
    assert labels(year_cells) == ["menys de 3", "amagat" if january else "5"]
    assert (year.label(3), month.label(3)) == ("≈ 5", "5")


def test_p847_a_small_total_says_less_than_n_before_it_is_rounded():
    """P-648 va primer: un total per sota del mínim surt «menys de N», encara que tingui grups
    amagats; per sota del pas, també (P-870 B, decisió 112). El «≈», a partir del pas."""
    assert suppress({"A": 1, "B": 1}, 3, 5)[1] == Cell(2, BELOW, 5)  # no «≈ 0»
    assert suppress({"A": 0, "B": 3}, 3, 5)[1].label(3) == "menys de 5"  # abans, «≈ 5»
    assert suppress({"A": 0, "B": 2}, 2, 5)[1].label(2) == "menys de 5"  # abans, «≈ 0»
    assert suppress({"A": 0, "B": 7}, 10, 5)[1].label(10) == "menys de 10"  # el mínim és més gran


@pytest.mark.django_db
def test_p847_the_step_is_a_setting_of_5_from_1_to_100():
    setting = Setting.objects.get(key=privacy.TOTAL_ROUNDING_STEP)
    assert (setting.module, setting.value_type, setting.initial_value) == (
        "dashboard",
        "integer",
        5,
    )
    assert (setting.min_value, setting.max_value) == (1, 100)
    assert privacy.total_rounding_step() == 5


# --- Total d'1 a 4 amb un grup amagat (P-870, decisió 112) ------------------------------------


@pytest.mark.parametrize(
    "counts",
    [{"A": 1, "B": 0}, {"A": 1, "B": 1}, {"A": 0, "B": 4}, {"A": 1, "B": 3}, {"A": 2}],
)
def test_p870_a_total_from_1_to_4_with_a_hidden_group_says_less_than_5(counts):
    """La B de la P-870: com un grup petit, «menys de 5», i mai «≈ 0» ni «≈ 5» per a 3 o 4."""
    _, total = suppress(counts, 3, 5)
    assert total.state == BELOW and total.label(3) == "menys de 5"


def test_p870_from_5_up_the_total_is_rounded_and_the_visible_groups_do_not_change():
    cells, total = suppress({"A": 0, "B": 4}, 3, 5)
    assert labels(cells) == ["menys de 3", "4"]  # el 4 es veu com abans
    cells, total = suppress({"A": 0, "B": 5}, 3, 5)
    assert labels(cells) == ["menys de 3", "5"] and total.label(3) == "≈ 5"


@pytest.mark.parametrize(("min_size", "step"), [(2, 5), (2, 10), (3, 20), (10, 5)])
def test_p870_never_about_zero_whatever_the_settings(min_size, step):
    """Ni amb un pas més gran que el mínim: per sota del pas o del mínim, «menys de» el més gran."""
    for total in range(1, 2 * max(min_size, step)):
        result = suppress({"A": 0, "B": total}, min_size, step)[1]
        assert result.label(min_size) != "≈ 0"
        if total < max(min_size, step):
            assert result.label(min_size) == f"menys de {max(min_size, step)}"
