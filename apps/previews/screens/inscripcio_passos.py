"""ENC-144: els passos de la inscripció presencial i el pas del material, amb dades inventades i
fixes. El servidor hi posarà la persona, el material de l'activitat i els imports."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Inscripció presencial")


def _row(number, name, choice, kind="", size="", cents=None):
    base = {"id": number, "nom": name, "tria": choice, "mida_tipus": kind}
    return base | {"mida": size, "preu_centims": cents}


CONTEXT = {
    "etiqueta": _("Passos de la inscripció"),
    "passos": [
        {"titol": _("Persona"), "estat": "fet", "detall": "Dolors Arnau Peris"},
        {"titol": _("Material"), "estat": "ara", "detall": _("Què porta i què necessita")},
        {"titol": _("Opcions"), "estat": "pendent"},
        {"titol": _("Resum"), "estat": "pendent"},
    ],
    "material": {
        "accio_url": "",
        "enrere_url": "#",
        "obligatori": [
            _row(1, _("Neoprè"), "need", "size", "M", 1200),
            _row(2, _("Jaquet"), "need", "size", "M", 1500),
            _row(3, _("Regulador"), "need", cents=1500),
            _row(4, _("Màscara"), "own"),
            _row(5, _("Aletes"), "own"),
        ],
        "opcional": [
            {"id": 6, "nom": _("Llanterna"), "preu_centims": 300, "triat": True},
            {"id": 7, "nom": _("Guants"), "preu_centims": 200, "mida_tipus": "size", "mida": ""},
        ],
        "resum": {
            "linies": [
                {"concepte": _("Inscripció"), "centims": 3800},
                {"concepte": _("Material"), "centims": 4500},
            ],
            "total_centims": 8300,
        },
    },
}
