"""ENC-148: una llista de material, amb dades inventades i fixes. El servidor hi posarà les
llistes, les línies (les pròpies i les que hereta) i les adreces."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Llistes de material")


def _line(number, material, mandatory=True, own=False):
    base = {"id": number, "material": material, "obligatori": mandatory, "quantitat": 1}
    origin = {"ve_de": "", "ve_de_url": ""} if own else {"ve_de": _("Busseig"), "ve_de_url": "#"}
    return base | {"propia": own} | origin


CONTEXT = {
    "llista": {
        "accio_url": "",
        "nom": "MINKA",
        "descripcio": _("És la llista per defecte del tipus «Sortida de medi ambient»."),
        "pot_editar": True,
        "llistes": [
            {"nom": _("Busseig"), "url": "#"},
            {"nom": "MINKA", "url": "#", "actual": True},
            {"nom": _("Neteja de fons"), "url": "#"},
            {"nom": _("Curs a piscina"), "url": "#"},
        ],
        "nova_url": "#",
        "parteix": {
            "opcions": [{"valor": 1, "nom": _("Busseig"), "triat": True}],
            "ajuda": _("Si canvia «Busseig», també canvia aquí."),
        },
        "linies": [
            _line(1, _("Neoprè")),
            _line(2, _("Màscara")),
            _line(3, _("Regulador")),
            _line(4, _("Jaquet")),
            _line(5, _("Ampolla")),
            _line(6, _("Llanterna"), mandatory=False),
            _line(7, _("Càmera submarina"), own=True),
        ],
    }
}
