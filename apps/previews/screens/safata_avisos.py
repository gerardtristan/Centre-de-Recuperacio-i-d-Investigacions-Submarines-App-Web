"""T-DX-336 (ENC-003; P-1200 = A): safata d'avisos de l'àrea del soci, a l'Inici i al menú.
Contingut d'exemple, inventat i fix; cap consulta. La safata sencera és «Avisos i novetats»."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Safata d'avisos: àrea del soci")
CONTEXT = {
    "zone": "soci",
    "unread": [
        {"title": _("La teva quota es renova aviat"), "date": "15/12/2026"},
        {"title": _("Signa el mandat de domiciliació"), "date": "12/12/2026"},
        {"title": _("Canvi d'hora en una sortida"), "date": "10/12/2026"},
    ],
}
