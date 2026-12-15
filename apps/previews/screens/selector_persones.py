"""T-DX-205 Selector de persones amb cerca (P-880 = B, decisió 112): tots els estats del component
amb persones inventades. La cerca de veritat la fa el servidor (T-M02-61 i T-M07-47)."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Selector de persones")
# T-DX-246 (auditoria, P2): els estats d'un component, no una pantalla; surt a part a l'índex
MOSTRARI = True

_TRES = [
    {"id": 101, "nom": "Marta Puig Inventada", "numero": "0412"},
    {"id": 102, "nom": "Martí Serra Inventat", "numero": "0388"},
    {"id": 103, "nom": "Martina Roca Inventada", "numero": ""},  # no és sòcia: sense número
]
_DEU = [
    {"id": 200 + i, "nom": f"Persona inventada {i}", "numero": f"{500 + i:04d}"}
    for i in range(1, 11)
]

CONTEXT = {
    "jo": {"id": 900, "nom": "Jordi Inventat", "numero": "0101"},
    # (clau, títol de l'estat, paràmetres del selector)
    "estats": [
        ("inicial", _("Abans d'escriure: cap llista"), {}),
        ("carregant", _("Buscant"), {"estat_previa": "carregant"}),
        ("resultats", _("Resultats: només nom i número"), {"estat": "ok", "resultats": _TRES}),
        ("mes", _("Més de 10: en surten 10"), {"estat": "ok", "resultats": _DEU, "mes": True}),
        ("buit", _("Cap coincidència"), {"estat": "buit", "resultats": []}),
        ("massa", _("Massa cerques"), {"estat": "massa", "resultats": []}),  # T-M02-62 (P-895)
        ("error", _("Error"), {"estat_previa": "error"}),
        ("sessio", _("Sessió caducada"), {"estat_previa": "sessio"}),
        ("denegat", _("Accés denegat"), {"estat_previa": "denegat"}),
        ("triada", _("Persona triada"), {"triada": _TRES[0]}),
    ],
}
