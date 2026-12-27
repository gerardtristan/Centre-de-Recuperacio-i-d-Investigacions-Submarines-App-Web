"""Imports en euros (ENC-163, decisió 134): una sola manera d'ensenyar-los i d'escriure'ls, i la
moneda en un sol lloc. Es desen en cèntims (enter); mai cap coma flotant. El navegador
(`static/js/import.js`) només dona format: qui llegeix i valida l'import és aquest mòdul."""

import re
from decimal import Decimal

from django import forms
from django.utils.formats import number_format
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

CURRENCY = "€"
MAX_CENTS = 99_999_999  # 999.999,99 €

# «45», «45,5», «45.50», «1.234,50», «1 234,50» i «1.234» (un sol punt amb tres xifres darrere:
# milers). Un espai interior només separa milers: «45 50» no és cap import.
_THOUSANDS = r"[1-9]\d{0,2}(?:(?:\.\d{3})+|(?:[ \xa0\u202f]\d{3})+)"
# El «€» i els espais de les puntes es treuen; els del mig, mai.
_EDGES = re.compile(rf"^[\s{CURRENCY}]+|[\s{CURRENCY}]+$")
_AMOUNT = re.compile(rf"^(?:({_THOUSANDS}|\d+)(?:,(\d{{1,2}}))?|(\d+)\.(\d{{1,2}}))$")


def format_amount(cents: int) -> str:
    """«1.234,50», sense el símbol: el que hi ha escrit dins del camp."""
    return number_format(Decimal(cents) / 100, decimal_pos=2, force_grouping=True)


def euros(cents: int) -> str:
    """«1.234,50 €»: el símbol, sempre a la mateixa línia (espai que no es parteix)."""
    return f"{format_amount(cents)}\u00a0{CURRENCY}"


def plain_euros(cents: int) -> str:
    """Per als fitxers (CSV): «1234,56 €», com sempre, sense punt dels milers."""
    return f"{number_format(Decimal(cents) / 100, decimal_pos=2)} {CURRENCY}"


def price(cents: int) -> str:
    """Un preu: zero vol dir gratuït."""
    return gettext("Gratuït") if cents == 0 else euros(cents)


def parse_amount(text: str, *, signed: bool = False) -> int:
    """Els cèntims d'un import escrit a mà. `ValueError` si no és un import; el signe negatiu
    només s'accepta amb `signed` (un llindar pot ser negatiu; un preu, no)."""
    compact = _EDGES.sub("", text)
    negative = signed and compact.startswith(("-", "−"))
    match = _AMOUNT.match(compact[1:].lstrip() if negative else compact)
    if not match:
        raise ValueError(text)
    units = re.sub(r"[.\s]", "", match[1] or match[3])
    cents = int(units) * 100 + int((match[2] or match[4] or "").ljust(2, "0"))
    return -cents if negative else cents


class EuroInput(forms.TextInput):
    """El camp amb el «€» a la vista, a la dreta, i el teclat de números al mòbil."""

    template_name = "core/_camp_import.html"

    def __init__(self, attrs=None):
        # Cap `maxlength`: tallaria el que s'enganxa i canviaria l'import; el límit és `max_cents`
        base = {"inputmode": "decimal", "autocomplete": "off", "data-import": True}
        super().__init__({**base, **(attrs or {})})

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        widget = context["widget"]
        if ident := widget["attrs"].get("id"):
            # El lector de pantalla diu «import en euros», sense perdre l'ajuda ni l'error
            widget["euros_id"] = f"{ident}-euros"
            described = widget["attrs"].get("aria-describedby")
            widget["attrs"]["aria-describedby"] = " ".join(
                filter(None, [described, widget["euros_id"]])
            )
        return context


class EuroField(forms.Field):
    """Un import en euros que es llegeix en cèntims (enter)."""

    widget = EuroInput
    default_error_messages = {
        "invalid": _("Escriu l'import en euros, per exemple 45 o 45,50."),
        "min": _("L'import ha de ser com a mínim %(limit)s."),
        "max": _("L'import ha de ser com a màxim %(limit)s."),
    }

    def __init__(self, *, min_cents=None, max_cents=MAX_CENTS, signed=False, **kwargs):
        super().__init__(**kwargs)
        self.min_cents, self.max_cents, self.signed = min_cents, max_cents, signed
        if signed:
            self.widget.attrs.pop("inputmode")  # el teclat de números de l'iPhone no té el «-»

    def to_python(self, value):
        if value in self.empty_values:
            return None
        try:
            cents = parse_amount(str(value), signed=self.signed)
        except ValueError:
            raise forms.ValidationError(self.error_messages["invalid"], code="invalid") from None
        for code, limit, wrong in (
            ("min", self.min_cents, self.min_cents is not None and cents < self.min_cents),
            ("max", self.max_cents, abs(cents) > self.max_cents),
        ):
            if wrong:
                raise forms.ValidationError(
                    self.error_messages[code], code=code, params={"limit": euros(limit)}
                )
        return self._from_cents(cents)

    def prepare_value(self, value):
        # El que s'ha escrit es torna tal com era; el que ve del programa, amb format
        if isinstance(value, int | Decimal) and not isinstance(value, bool):
            return format_amount(self._to_cents(value))
        return value

    def _from_cents(self, cents):
        return cents

    def _to_cents(self, value):
        return value


class EuroDecimalField(EuroField):
    """El mateix camp per al codi que treballa amb euros en `Decimal`."""

    def _from_cents(self, cents):
        return Decimal(cents).scaleb(-2)

    def _to_cents(self, value):
        return int(Decimal(value) * 100)
