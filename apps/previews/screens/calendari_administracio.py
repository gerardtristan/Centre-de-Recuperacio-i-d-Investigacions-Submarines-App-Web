"""ENC-165 (a): el calendari de l'administració (setmana, xocs i dia), amb dades inventades i fixes.
El servidor les farà amb les activitats reals."""

from datetime import date

from django.utils.translation import gettext_lazy as _

TITLE = _("Calendari de l'administració")

COURSE, OUTING = ("curs", _("Curs")), ("activitat", _("Sortida"))


def _session(titol, kind, hores, lloc, instructors, **extra):
    base = {"titol": titol, "url": "#", "tipus": kind[0], "tipus_nom": kind[1]}
    return base | {"hores": hores, "lloc": lloc, "instructors": instructors} | extra


THEORY = _session(
    _("Open Water: teoria"), COURSE, "19:00–21:00", _("Local del club"), "Laia", xoc=True
)
TALK = _session(
    _("Fotografia submarina: taller"), COURSE, "20:00–22:00", _("Local del club"), "Laia", xoc=True
)


def _day(day, *sessions, **extra):
    return {"data": date(2027, 4, day), "url": "#", "sessions": list(sessions)} | extra


CONTEXT = {
    "setmana": {
        "titol": _("Setmana del 12 al 18 d'abril de 2027"),
        "abans_url": "#",
        "avui_url": "#",
        "despres_url": "#",
        "dies": [
            _day(12, tancat=_("Festiu local")),
            _day(
                13,
                _session(
                    _("Entrenament"), COURSE, "19:00–21:00", _("Piscina de l'exemple"), "Oriol"
                ),
            ),
            _day(14, THEORY, TALK, avui=True),
            _day(
                15,
                _session(
                    _("Open Water: piscina"),
                    COURSE,
                    "20:00–22:00",
                    _("Piscina de l'exemple"),
                    "Oriol, Laia",
                ),
            ),
            _day(16),
            _day(
                17,
                _session(_("Sortida a les Medes"), OUTING, "08:00–14:00", _("L'Estartit"), "Marta"),
            ),
            _day(18, _session(_("Sortida a Tossa"), OUTING, "09:00–13:00", _("Tossa de Mar"), "")),
        ],
    },
    "xocs": [
        {
            "qui": "Laia",
            "mena": _("Instructor"),
            "quan": _("dimecres 14/04, de 20:00 a 21:00"),
            "sessions": [THEORY, TALK],
        },
    ],
    "dia": {
        "data": date(2027, 4, 14),
        "abans_url": "#",
        "setmana_url": "#",
        "despres_url": "#",
        "sessions": [
            THEORY
            | {
                "inscrits": 8,
                "inscrits_url": "#",
                "xocs": [_("Laia també és a «Fotografia submarina: taller» de 20:00 a 22:00")],
                "reassigna_url": "#",
            },
            TALK | {"inscrits": 1, "inscrits_url": "#", "xocs": [], "reassigna_url": "#"},
        ],
        "material": {
            "surt": [{"nom": _("Projector"), "per": _("Open Water: teoria")}],
            "torna": [],
        },
    },
}
