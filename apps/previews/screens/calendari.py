"""T-DX-23 Horario: el calendari general de l'àrea del soci. Contingut d'exemple, inventat i fix.

Una agenda per dies (T-DX-304: sense la graella d'hores). Els encavalcaments els calcularà el
servidor; aquí són fixos.
"""

from django.utils.translation import gettext_lazy as _

TITLE = _("Calendari")


def _act(title, kind, hours, place, enrolled=False, clash=False):
    return {
        "title": title,
        "kind": kind,
        "hours": hours,
        "place": place,
        "enrolled": enrolled,
        "clash": clash,
    }


CONTEXT = {
    "week": _("Setmana del 12 al 18 d'abril de 2027"),
    "days": [
        {"name": _("Dilluns 12/04"), "acts": []},
        {
            "name": _("Dimarts 13/04"),
            "acts": [
                _act(
                    _("Entrenament a la piscina"),
                    _("Entrenament"),
                    "19:00–21:00",
                    _("Piscina de l'exemple"),
                ),
            ],
        },
        {
            "name": _("Dimecres 14/04"),
            "acts": [
                _act(
                    _("Curs Open Water: teoria"),
                    _("Curs"),
                    "19:00–21:00",
                    _("Local del club"),
                    enrolled=True,
                    clash=True,
                ),
                _act(
                    _("Xerrada: fotografia submarina"),
                    _("Xerrada"),
                    "20:00–22:00",
                    _("Local del club"),
                    clash=True,
                ),
            ],
        },
        {
            "name": _("Dijous 15/04"),
            "acts": [
                _act(
                    _("Curs Open Water: piscina"),
                    _("Curs"),
                    "20:00–22:00",
                    _("Piscina de l'exemple"),
                    enrolled=True,
                ),
            ],
        },
        {"name": _("Divendres 16/04"), "acts": []},
        {
            "name": _("Dissabte 17/04"),
            "acts": [
                _act(
                    _("Sortida a les Medes"),
                    _("Sortida"),
                    "08:00–14:00",
                    _("L'Estartit"),
                    enrolled=True,
                ),
            ],
        },
        {
            "name": _("Diumenge 18/04"),
            "acts": [
                _act(
                    _("Sortida a Tossa"),
                    _("Sortida"),
                    "09:00–13:00",
                    _("Tossa de Mar"),
                ),
            ],
        },
    ],
    "clash_note": _(
        "Dimecres 14/04, de 20:00 a 21:00, la teva inscripció a «Curs Open Water: teoria» "
        "es trepitja amb «Xerrada: fotografia submarina»."
    ),
}
