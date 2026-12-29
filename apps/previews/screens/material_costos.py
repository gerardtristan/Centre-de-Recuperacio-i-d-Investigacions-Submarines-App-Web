"""ENC-151: costos i preus del material d'una activitat, i el que veu el participant quan un preu
puja. Dades inventades i fixes; els imports i el guany els calcularà el servidor."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Costos i preus del material")


def _line(number, material, source, units, cost, price, **result):
    base = {"id": number, "material": material, "origen": source, "unitats": units}
    return base | {"cost": cost, "preu": price, "un_a_un_url": "#"} | result


CONTEXT = {
    "costos": {
        "accio_url": "",
        "apagat": True,
        "confirmar": True,
        "linies": [
            _line(
                1,
                _("Jaquet"),
                _("Centre de Palamós"),
                3,
                "10,00",
                "15,00",
                guany_centims=500,
            ),
            _line(
                2,
                _("Regulador"),
                _("Centre de Palamós"),
                3,
                "10,00",
                "8,00",
                perdua_centims=200,
            ),
            _line(3, _("Neoprè"), _("Club"), 2, "2,00", "8,00", guany_centims=600),
        ],
    },
    "canvi": {
        "id": 1,
        "material": _("Jaquet"),
        "abans_centims": 1500,
        "ara_centims": 1800,
        "accio_url": "",
    },
}
