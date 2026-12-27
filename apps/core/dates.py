"""El camp de data comú (ENC-170, decisió 134; `templates/core/_camp_data.html`): el camp del
navegador, on la data es continua escrivint i que al mòbil obre el selector del telèfon, amb la data
en paraules a sota i «Obre el calendari», que ensenya els caps de setmana, els dies del calendari
del club i el que ja hi ha programat (`views/dates.py`, `static/js/camp-data.js`).

Cada mòdul diu què hi té programat amb `register_programme`, i **només el que aquell compte pot
veure**: el nucli no ho torna a filtrar."""

import datetime

from django import forms
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from . import club_calendar

_PROGRAMMES = []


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


def note(day: datetime.date, start: datetime.date | None = None) -> str:
    """La data en paraules; amb `start`, quants dies falten d'aquell termini a l'inici. Són dies
    naturals i només s'ensenyen: cap termini no es calcula aquí."""
    text = in_words(day)
    if start and start >= day:
        n = (start - day).days
        before = ngettext("%(n)s dia abans de l'inici", "%(n)s dies abans de l'inici", n) % {"n": n}
        text = f"{text}, {before if n else _('el mateix dia que comença')}"
    return f"{text}."


def warnings(days: set[datetime.date]) -> list[str]:
    """Els avisos en desar aquests dies: un festiu o un dia tancat avisa, però no prohibeix."""
    marked = club_calendar.between(min(days), max(days))
    text = _("El %(date)s és al calendari del club (%(reason)s). S'ha desat igualment.")
    return [
        text % {"date": f"{day:%d/%m/%Y}", "reason": marked[day].reason}
        for day in sorted(days & marked.keys())
    ]


class _Calendar:
    """`label`: el nom del camp, per a l'enllaç. `start`: l'id del camp de la data d'inici, si
    aquest és un termini que hi compta enrere."""

    template_name = "core/_camp_data.html"

    def __init__(self, label="", start="", attrs=None, format=None):
        self.label, self.start, self.start_day = label, start, None
        super().__init__(attrs=attrs, format=format)

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        widget = context["widget"]
        note_id = f"{widget['attrs'].get('id', name)}_nota"
        described = widget["attrs"].get("aria-describedby", "")
        widget["attrs"]["aria-describedby"] = f"{described} {note_id}".strip()
        day = parse(widget["value"])
        return context | {
            "note": note(day, self.start_day) if day else "",
            "note_id": note_id,
            "day": day,
            "label": self.label,
            "start": self.start,
        }


class DateInput(_Calendar, forms.DateInput):
    input_type = "date"


class DateTimeInput(_Calendar, forms.DateTimeInput):
    input_type = "datetime-local"
