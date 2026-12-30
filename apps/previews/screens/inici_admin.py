"""ENC-154 (decisió 134; sistema de disseny §6.52): la pàgina d'inici de l'administració, amb les
dreceres plenes, sense cap i al màxim. Tot inventat: la de debò desa al servidor."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Inici de l'administració")
MOSTRARI = True


def _drecera(numero, nom, icona):
    return {"id": numero, "name": nom, "url": "#", "icon": icona}


def _feina(numero, text):
    return {"url": "#", "count": numero, "text": text}


CONTEXT = {
    "shortcuts": [
        _drecera(1, _("Socis impagats"), "id-card"),
        _drecera(2, _("Sortides d'aquest mes"), "calendar-days"),
        _drecera(3, _("Passar llista"), "qr-code"),
        _drecera(4, _("Documents del club"), "folder"),
        _drecera(5, _("Exportacions"), "download"),
    ],
    "shortcut_count": 5,
    "shortcuts_max": 24,
    "shortcut_icons": [
        ("list", _("Llista")),
        ("id-card", _("Persona")),
        ("calendar-days", _("Calendari")),
        ("coins", _("Diners")),
        ("folder", _("Carpeta")),
        ("download", _("Descàrrega")),
    ],
    "queue": {
        "items": [
            _feina(3, _("altes per revisar")),
            _feina(1, _("homologació oberta")),
            _feina(2, _("pagaments sense compte")),
        ],
    },
}
