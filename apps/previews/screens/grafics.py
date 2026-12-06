"""T-DX-179 Gràfic de barres amb taula alternativa (design-system §6.30; T-M08-11). Contingut
d'exemple, inventat i fix: dues desglossaments com els del dashboard, una amb una xifra que el
servidor amaga («menys de 3»), que no té barra, i que porta el títol amagat perquè l'encapçalament
del bloc ja el diu (T-DX-201)."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Gràfics")


def _files(parelles):
    """(etiqueta, nombre o text amagat) → (etiqueta, xifra escrita, percentatge o None)."""
    maxim = max(v for _e, v in parelles if isinstance(v, int)) or 1
    return [
        (e, str(v), round(v * 100 / maxim)) if isinstance(v, int) else (e, v, None)
        for e, v in parelles
    ]


CONTEXT = {
    "grafics": [
        {
            "id": "altes-mes",
            "titol": _("Altes per mes"),
            "columna": _("Mes"),
            "files": _files(
                [
                    (_("Gener"), 12),
                    (_("Febrer"), 7),
                    (_("Març"), 15),
                    (_("Abril"), 4),
                    (_("Maig"), 9),
                    (_("Juny"), 0),
                ]
            ),
            "total": "47",
        },
        {
            "id": "actius-tipus",
            "titol": _("Socis actius per tipus"),
            "amaga_titol": True,  # T-DX-201: l'encapçalament del bloc ja ho diu
            "columna": _("Tipus"),
            "files": _files(
                [
                    (_("Ordinari"), 140),
                    (_("Familiar"), 38),
                    (_("Jove"), 21),
                    (_("Honorari"), _("menys de 3")),
                ]
            ),
        },
        {"id": "buit", "titol": _("Baixes per mes"), "files": []},
    ],
}
