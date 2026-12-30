"""ENC-153 (decisió 134; sistema de disseny §6.51): la cerca global, amb tots els estats i resultats
inventats. La de debò és a la capçalera de l'administració i la cerca la fa el servidor."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Cerca global")
MOSTRARI = True


def _result(title, detail, icon):
    return {"url": "#", "title": title, "detail": detail, "icon": icon}


CONTEXT = {
    "groups": [
        {
            "label": _("Activitats i cursos"),
            "results": [
                _result("Cens a la Llosa de Palamós", "03/01/2027 · Oberta", "fish"),
                _result("Projecte La Llosa de Palamós", "15/11/2026 · Finalitzada", "fish"),
            ],
            "more": {"url": "#", "label": _("Obre el llistat")},
        },
        {
            "label": _("Pagaments, càrrecs i moviments"),
            "results": [_result("Inscripció: Cens a la Llosa", "38,00 € · Pagat", "receipt")],
        },
        {
            "label": _("Material i centres"),
            "results": [_result("Centre de busseig de Palamós", "Centre", "map-pin")],
        },
    ],
    "estats": ["carregant", "massa", "sessio", "error"],
}
