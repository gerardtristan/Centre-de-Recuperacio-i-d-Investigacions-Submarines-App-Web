"""P-545 (decisió 115): «Resultats ambientals», la consulta de la junta (AC14). Tots els estats
de la pàgina amb dades inventades; la vista de veritat és del carril del PILOT (§6.33)."""

import datetime

from django.utils.translation import gettext_lazy as _

TITLE = _("Resultats ambientals")

_D = datetime.date
_ACTIVITATS = [
    {"titol": _("Neteja del fons de la Cala Inventada"), "url": "#", "data": _D(2026, 10, 18),
     "tipus": _("Sortida"), "projecte": _("Fons nets inventats"), "kilos": "12,4 kg",
     "especies": 7, "registrats": True},
    {"titol": _("Cens de nacres a l'Illa Inventada"), "url": "#", "data": _D(2026, 9, 6),
     "tipus": _("Sortida"), "projecte": _("Cens del litoral inventat"), "kilos": "",
     "especies": 3, "registrats": True},
    {"titol": _("Curs de biologia marina inventat"), "url": "#", "data": _D(2026, 6, 13),
     "tipus": _("Curs"), "projecte": "", "kilos": "0,8 kg", "especies": 11, "registrats": True},
    {"titol": _("Neteja del Port Inventat"), "url": "#", "data": _D(2026, 12, 20),
     "tipus": _("Sortida"), "projecte": _("Fons nets inventats"), "kilos": "", "especies": 0,
     "registrats": False},
]  # fmt: skip
_DOCUMENTS = [
    {"titol": _("Informe de residus 2026 (inventat)"), "url": "#", "data": _D(2026, 11, 30),
     "departament": _("Medi ambient")},
    {"titol": _("Seguiment de la posidònia (inventat)"), "url": "#", "data": _D(2026, 7, 2),
     "departament": _("Medi ambient")},
]  # fmt: skip
_RESUM = {"kilos": "13,2 kg", "amb_resultats": 3, "total": 4, "especies": 18}

CONTEXT = {
    "dades": {"resum": _RESUM, "activitats": _ACTIVITATS, "documents": _DOCUMENTS},
    # (clau, títol de l'estat, context del parcial). Accés denegat i sessió caducada no són el
    # parcial: al servidor, la pàgina comuna de «sense permís» i la redirecció a l'entrada.
    "estats": [
        ("buit", _("Encara no hi ha dades"), {"resum": None, "activitats": [], "documents": []}),
        ("carregant", _("Carregant"), {"carregant": True}),
        (
            "error",
            _("Error d'una part"),
            {"resum": _RESUM, "activitats": _ACTIVITATS[:2], "documents_error": True},
        ),
    ],
}
