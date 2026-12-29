"""ENC-165 (c): el que surt abans de canviar una activitat de data, amb dades inventades i fixes."""

from datetime import date

from django.utils.translation import gettext_lazy as _

TITLE = _("Canviar una activitat de data")

CONTEXT = {
    "moure": {
        "titol": _("Sortida a Tossa"),
        "data": date(2027, 4, 22),
        "mirar_url": "/en-construccio/moure-activitat/",
        "accio_url": "",
        "mirat": True,
        "avisats": _("Els 8 inscrits i Marta rebran un avís."),
        "xocs": [_("Marta ja és a «Neteja del port» aquell dia de 09:00 a 13:00")],
        "material": [_("Material reservat: 6 ampolles de 12 l i 2 reguladors")],
        "cal_motiu": True,
    }
}
