"""T-DX-27 i T-DX-247: els projectes del Departament d'Història, per gestionar-los (auditoria
T-DX-220, P2): una taula amb l'estat, la persona responsable i la darrera actualització. Contingut
d'exemple, inventat: les persones també."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Projectes")
# (classe de l'estat, símbol, text): l'estat no es diu mai només amb el color
_EN_CURS = ("estat-info", "◷", _("En curs"))
_ACABAT = ("estat-ok", "✓", _("Acabat"))
_ATURAT = ("estat-neutre", "‖", _("Aturat"))
CONTEXT = {
    "projects": [
        {
            "name": _("Arxiu de fotografies"),
            "kind": _("Arxiu"),
            "note": _("Digitalitzar i catalogar les fotos del club dels primers anys."),
            "status": _EN_CURS,
            "owner": "Marta Puig Inventada",
            "updated": "02/12/2026",
        },
        {
            "name": _("Escafandre restaurat"),
            "kind": _("Material"),
            "note": _("Netejar i documentar un equip antic de la col·lecció del club."),
            "status": _ACABAT,
            "owner": "Martí Serra Inventat",
            "updated": "14/10/2026",
        },
        {
            "name": _("Mapa d'immersions"),
            "kind": _("Litoral"),
            "note": _("Recollir els punts d'immersió històrics del club en un mapa."),
            "status": _EN_CURS,
            "owner": "Jordi Inventat",
            "updated": "28/11/2026",
        },
        {
            "name": _("Veus del club"),
            "kind": _("Memòria"),
            "note": _("Entrevistes gravades amb socis veterans, amb el seu consentiment."),
            "status": _ATURAT,
            "owner": "Martina Roca Inventada",
            "updated": "05/06/2026",
        },
    ],
}
