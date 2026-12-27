"""ENC-163 (decisió 134): els imports s'escriuen i es veuen com a euros. Una sola manera de
llegir-los (cèntims, mai coma flotant), de donar-los format i un sol camp per a tots."""

import ast
from decimal import Decimal

import pytest
from django import forms
from django.conf import settings

from apps.core import money
from apps.core.models import Setting
from apps.core.views.business_settings import ValueForm

NBSP = "\u00a0"


@pytest.mark.parametrize(
    ("text", "cents"),
    [
        ("45", 4500),
        ("45,5", 4550),
        ("45.50", 4550),
        ("1.234,50", 123450),
        ("45 €", 4500),
        ("1.234", 123400),  # un sol punt amb tres xifres darrere: milers
        ("1234,5", 123450),
        ("1.234.567,89", 123456789),
        (f"45,00{NBSP}€", 4500),
        ("0", 0),
    ],
)
def test_the_ways_of_writing_an_amount(text, cents):
    assert money.parse_amount(text) == cents


@pytest.mark.parametrize(
    "text", ["45,505", "12.34.5", "1,234.50", "abc", "-5", ",5", "45,", "0.125", "1e3", "€"]
)
def test_what_is_not_an_amount(text):
    with pytest.raises(ValueError):
        money.parse_amount(text)


def test_how_an_amount_is_shown():
    assert money.euros(123450) == f"1.234,50{NBSP}€"
    assert money.euros(-500) == f"-5,00{NBSP}€"
    assert money.price(0) == "Gratuït"
    assert money.price(4500) == f"45,00{NBSP}€"
    assert money.plain_euros(123456) == "1234,56 €"  # els fitxers CSV no canvien


class _Form(forms.Form):
    cents = money.EuroField(min_cents=1, max_cents=10_000, required=False)
    euros = money.EuroDecimalField(required=False)


def test_the_field_gives_cents_or_decimal_euros():
    form = _Form({"cents": "45,50 €", "euros": "1.234,50"})
    assert form.is_valid(), form.errors
    assert form.cleaned_data == {"cents": 4550, "euros": Decimal("1234.50")}


@pytest.mark.parametrize(
    ("text", "message"),
    [("45,505", "per exemple"), ("0", "com a mínim 0,01"), ("101", "com a màxim 100,00")],
)
def test_the_field_rejects_and_keeps_what_was_written(text, message):
    form = _Form({"cents": text})
    assert not form.is_valid()
    assert message in form.errors["cents"][0]
    assert f'value="{text}"' in str(form["cents"])


def test_the_input_shows_the_euro_sign_and_says_it_to_screen_readers():
    html = str(_Form(initial={"cents": 123450, "euros": Decimal("7")})["cents"])
    assert 'value="1.234,50"' in html and 'inputmode="decimal"' in html and "data-import" in html
    assert ">€</span>" in html and "Import en euros" in html
    assert 'aria-describedby="id_cents-euros"' in html
    assert 'value="7,00"' in str(_Form(initial={"euros": Decimal("7")})["euros"])


# Camps decimals que no són diners (nom de la variable o de la funció que el crea)
NOT_MONEY = {"kilos", "litres", "hours", "_coordinate_field"}
# ponytail: la PR (b) de l'ENC-163 els passa a EuroField i buida aquesta llista
PENDING = {
    "apps/equipment/views.py",
    "apps/equipment/views_inventory.py",
    "apps/equipment/views_reviews.py",
    "apps/expenses/views.py",
    "apps/margins/views.py",
    "apps/payments/remittance_views.py",
    "apps/payments/return_views.py",
    "apps/treasury/entry_views.py",
}


def _decimal_fields(tree):
    """(nom, línia) de cada `forms.DecimalField(...)`: el nom és el de la variable o funció."""
    for parent in ast.walk(tree):
        names = []
        if isinstance(parent, ast.Assign):
            names = [ast.unparse(target) for target in parent.targets]
        elif isinstance(parent, ast.FunctionDef):
            names = [parent.name]
        if not names:
            continue
        values = parent.body if isinstance(parent, ast.FunctionDef) else [parent]
        for node in values:
            value = getattr(node, "value", None)
            plain = ("forms.DecimalField", "DecimalField")
            if isinstance(value, ast.Call) and ast.unparse(value.func) in plain:
                yield names[0], value.lineno


def test_no_form_reads_money_with_a_plain_decimal_field():
    found = set()
    for path in (settings.BASE_DIR / "apps").rglob("*.py"):
        relative = path.relative_to(settings.BASE_DIR).as_posix()
        if {"tests", "migrations"} & set(path.parts) or path.name.startswith("models"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for name, line in _decimal_fields(tree):
            if name.split("[")[0] not in NOT_MONEY and "litres" not in name:
                found.add((relative, name, line))
    assert {f for f in found if f[0] not in PENDING} == set()
    assert PENDING == {f[0] for f in found}, "treu de PENDING el que ja fa servir el camp d'import"


@pytest.mark.parametrize(("text", "cents"), [("-50", -5000), ("−0,50 €", -50), ("45", 4500)])
def test_a_threshold_can_be_negative(text, cents):
    # El llindar d'avís de marge (VC-31) admet imports negatius; els preus, no (més amunt).
    assert money.parse_amount(text, signed=True) == cents
    field = money.EuroField(signed=True)
    assert field.clean(field.prepare_value(cents)) == cents
    assert "inputmode" not in field.widget.attrs  # el teclat de números de l'iPhone no té «-»


def test_the_negative_limit_counts_too():
    with pytest.raises(forms.ValidationError):
        money.EuroField(signed=True, max_cents=1000).clean("-10,01")


def test_the_settings_form_takes_a_negative_low_margin_threshold():
    setting = Setting(key="margins.test", value_type=Setting.ValueType.CENTS, min_value=None)
    form = ValueForm(setting, {"value": "-50,00", "note": "x"}, current=-5000)
    assert form["value"].initial == -5000
    assert form.fields["value"].clean("-50,00") == -5000
