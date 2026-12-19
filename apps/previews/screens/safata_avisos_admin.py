"""T-DX-336 (ENC-003; P-1200 = A): safata d'avisos de l'Inici d'administració. Contingut d'exemple,
inventat i fix; cap consulta. Només hi surten els avisos del compte d'administrador, mai els del
compte personal de la mateixa persona."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Safata d'avisos: Inici d'administració")
CONTEXT = {
    "zone": "admin",
    "unread": [
        {"title": _("Hi ha peces amb la revisió vençuda"), "date": "15/12/2026"},
        {"title": _("La campanya de mandats surt a la remesa"), "date": "14/12/2026"},
        {"title": _("S'ha canviat un valor de diners a Ajustos"), "date": "11/12/2026"},
    ],
}
