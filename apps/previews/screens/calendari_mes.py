"""ENC-165 (c): la vista de mes del calendari, amb dades inventades i fixes. El servidor la farà amb
les activitats reals."""

from datetime import date, timedelta

from django.utils.translation import gettext_lazy as _

TITLE = _("Calendari del mes")

COURSE, OUTING = ("curs", _("Curs")), ("activitat", _("Sortida"))
STATES = {
    "esborrany": _("Esborrany"),
    "oberta": _("Oberta"),
    "plena": _("Plena"),
    "feta": _("Feta"),
}
MOVE_URL = "/en-construccio/moure-activitat/"


def _activity(titol, kind, estat):
    base = {"titol": titol, "url": "#", "tipus": kind[0], "tipus_nom": kind[1]}
    return base | {
        "estat": estat,
        "estat_nom": STATES[estat],
        "moure_url": "" if estat == "feta" else MOVE_URL,
    }


ACTIVITIES = {
    date(2027, 4, 6): [_activity(_("Entrenament"), COURSE, "feta")],
    date(2027, 4, 14): [
        _activity(_("Open Water"), COURSE, "plena"),
        _activity(_("Fotografia submarina: taller"), COURSE, "oberta"),
    ],
    date(2027, 4, 17): [_activity(_("Sortida a les Medes"), OUTING, "plena")],
    date(2027, 4, 18): [_activity(_("Sortida a Tossa"), OUTING, "oberta")],
    date(2027, 4, 24): [_activity(_("Neteja del port"), OUTING, "oberta")],
    date(2027, 5, 1): [_activity(_("Sortida a Palamós"), OUTING, "esborrany")],
}
START = date(2027, 4, 5)


def _day(offset):
    day = START + timedelta(days=offset)
    return {
        "data": day,
        "avui": day == date(2027, 4, 14),
        "tancat": _("Festiu local") if day == date(2027, 4, 12) else "",
        "activitats": ACTIVITIES.get(day, []),
    }


CONTEXT = {
    "mes": {
        "titol": _("Del 5 d'abril al 2 de maig de 2027"),
        "abans_url": "#",
        "avui_url": "#",
        "despres_url": "#",
        "total": sum(len(found) for found in ACTIVITIES.values()),
        "setmanes": [[_day(week * 7 + n) for n in range(7)] for week in range(4)],
    }
}
