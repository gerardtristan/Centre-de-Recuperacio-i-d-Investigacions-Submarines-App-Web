"""ENC-172 «Com va»: el recorregut, amb etapes inventades i fixes. El servidor de cada mòdul les
farà amb els estats reals."""

from datetime import date

from django.utils.translation import gettext_lazy as _

TITLE = _("Com va (el recorregut)")


def _stage(titol, estat, detall, data=None):
    return {"titol": titol, "estat": estat, "detall": detall, "data": data}


CONTEXT = {
    "curs": {
        "accio_detall": _("Digues-nos la talla del neoprè abans de la primera classe de mar."),
        "accio_text": _("Digues la talla"),
        "accio_url": "#",
        "etapes": [
            _stage(_("Inscripció"), "feta", _("Hi tens plaça"), date(2027, 2, 12)),
            _stage(_("Pagament"), "feta", _("400,00 € pagats"), date(2027, 2, 12)),
            _stage(
                _("Classes"),
                "ara",
                _("3 de 6 fetes. La pròxima: dilluns 22 de març, a les 19.00"),
            ),
            _stage(_("Avaluació"), "pendent", _("Després de l'última classe")),
            _stage(_("Homologació"), "pendent", _("El club l'envia a la federació")),
            _stage(_("Titulació"), "pendent", _("La veuràs a «La meva llicència»")),
        ],
    },
    "alta": {
        "titol": _("Fer-se soci"),
        "accio_detall": _("Falta la data de naixement. Torna a enviar la sol·licitud amb la data."),
        "accio_text": _("Torna-ho a demanar"),
        "accio_url": "#",
        "etapes": [
            _stage(_("Sol·licitud enviada"), "feta", _("L'hem rebuda"), date(2027, 1, 8)),
            _stage(
                _("Revisada"),
                "rebutjada",
                _("Motiu: falta la data de naixement."),
                date(2027, 1, 11),
            ),
        ],
    },
}
