"""El camp de data comú (ENC-170, decisió 134; `templates/core/_camp_data.html`): el camp del
navegador, on la data es continua escrivint i que al mòbil obre el selector del telèfon, amb la data
en paraules a sota i «Obre el calendari», que ensenya els caps de setmana, els dies del calendari
del club i el que ja hi ha programat (`views/dates.py`, `static/js/camp-data.js`).

Cada mòdul diu què hi té programat amb `register_programme`, i **només el que aquell compte pot
veure**: el nucli no ho torna a filtrar."""

import datetime

from django import forms
from django.contrib import messages
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from . import club_calendar

_PROGRAMMES = []
WARNED = 5  # avisos d'un sol cop: una data de final mal escrita en podria donar centenars


def register_programme(provider) -> None:
    """`provider(account, start, end)` torna parelles `(dia, títol)` del que el compte pot veure."""
    if provider not in _PROGRAMMES:
        _PROGRAMMES.append(provider)


def programme(account, start, end) -> dict[datetime.date, list[str]]:
    found = {}
    for provider in _PROGRAMMES:
        for day, title in provider(account, start, end):
            found.setdefault(day, set()).add(title)
    return {day: sorted(titles) for day, titles in found.items()}


def parse(value) -> datetime.date | None:
    """El dia del valor d'un camp de data o de data i hora («2027-03-09T19:00»), o res."""
    try:
        return datetime.date.fromisoformat(str(value or "")[:10])
    except ValueError:
        return None


def in_words(day: datetime.date) -> str:
    """«dimarts 9 de març de 2027». El Django en català no té els mesos amb la preposició."""
    month = date_format(day, "F").lower()
    text = _("%(weekday)s %(day)s %(month)s de %(year)s")
    of_month = f"d'{month}" if month[0] in "aeiou" else f"de {month}"
    return text % {"weekday": date_format(day, "l").lower(), "day": day.day, "month": of_month,
                   "year": day.year}  # fmt: skip


def note(value, start: datetime.date | None = None, hour_unset=False) -> str:
    """El valor del camp en paraules; amb `start`, quants dies falten d'aquell termini a l'inici.
    Són dies naturals i només s'ensenyen: cap termini no es calcula aquí. Amb `hour_unset`, el dia
    l'ha triat el calendari i l'hora no l'ha triada ningú: si encara és les 00:00, es diu."""
    day = parse(value)
    if day is None:
        return ""
    text = in_words(day)
    if start and start >= day:
        n = (start - day).days
        before = ngettext("%(n)s dia abans de l'inici", "%(n)s dies abans de l'inici", n) % {"n": n}
        text = f"{text}, {before if n else _('el mateix dia que comença')}"
    if hour_unset and str(value)[10:] == "T00:00":
        return f"{text}. " + _("Comprova l'hora: ara són les 00:00.")
    return f"{text}."


def told(value, start=None, hour_unset=False) -> str:
    """`note` i, si el dia és al calendari del club, per què."""
    day = parse(value)
    club_day = day and club_calendar.on(day)
    text = note(value, start, hour_unset)
    return f"{text} {club_day.reason}." if club_day else text


def midnights(form, *names) -> list[str]:
    """Els avisos en desar una hora que s'ha quedat a les 00:00 en triar el dia al calendari."""
    text = _("«%(field)s» queda a les 00:00. Si no és l'hora que volies, canvia-la.")
    return [
        text % {"field": form.fields[name].label}
        for name in names
        if form.fields[name].widget.hour_unset
        and timezone.localtime(form.cleaned_data[name]).time() == datetime.time()
    ]


def warn(request, *days) -> None:
    """Els avisos de `warnings` en una pantalla; un dia buit no compta."""
    if days := {day for day in days if day}:
        for text in warnings(days):
            messages.warning(request, text)


def warnings(days: set[datetime.date]) -> list[str]:
    """Els avisos en desar aquests dies: un festiu o un dia tancat avisa, però no prohibeix."""
    marked = club_calendar.between(min(days), max(days))
    text = _("El %(date)s és al calendari del club (%(reason)s). S'ha desat igualment.")
    found = sorted(days & marked.keys())
    told = [
        text % {"date": f"{day:%d/%m/%Y}", "reason": marked[day].reason} for day in found[:WARNED]
    ]
    if n := len(found) - len(told):
        more = ngettext(
            "I %(n)s dia més que és al calendari del club.",
            "I %(n)s dies més que són al calendari del club.",
            n,
        )
        told.append(more % {"n": n})
    return told


class _Calendar:
    """`label`: el nom del camp, per a l'enllaç. `start`: l'id del camp de la data d'inici, si
    aquest és un termini que hi compta enrere."""

    template_name = "core/_camp_data.html"
    hour_unset = False

    def __init__(self, label="", start="", attrs=None, format=None):
        self.label, self.start, self.start_day = label, start, None
        super().__init__(attrs=attrs, format=format)

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        widget = context["widget"]
        note_id = f"{widget['attrs'].get('id', name)}_nota"
        described = widget["attrs"].get("aria-describedby", "")
        widget["attrs"]["aria-describedby"] = f"{described} {note_id}".strip()
        return context | {
            "note": told(widget["value"], self.start_day, self.hour_unset),
            "note_id": note_id,
            "day": parse(widget["value"]),
            "label": self.label,
            "start": self.start,
            "hour_unset": self.hour_unset,
        }


class DateInput(_Calendar, forms.DateInput):
    input_type = "date"


class DateTimeInput(_Calendar, forms.DateTimeInput):
    input_type = "datetime-local"

    def value_from_datadict(self, data, files, name):
        self.hour_unset = bool(data.get(f"{name}_sense_hora"))  # l'escriu camp-data.js
        return super().value_from_datadict(data, files, name)
