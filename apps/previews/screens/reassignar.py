"""ENC-165 (b) Reasigna: repartir les sessions d'un instructor que falta, amb dades inventades i
fixes. El servidor farà les propostes amb els instructors lliures que compleixen els requisits."""

from datetime import date

from django.utils.translation import gettext_lazy as _

TITLE = _("Reassignar sessions")

LAIA, ORIOL = {"id": 1, "nom": "Laia"}, {"id": 2, "nom": "Oriol"}


def _session(number, hora, titol, propostes, **extra):
    base = {"id": number, "hora": hora, "data": date(2027, 4, 17), "titol": titol}
    return base | {"actual": "Jordi", "versio": 1, "propostes": propostes} | extra


CONTEXT = {
    "reassigna": {
        "accio_url": "#",
        "cancel_url": "#",
        "falta": "Jordi",
        "avisats": _("S'avisarà Jordi, qui triïs i les persones inscrites."),
        "sessions": [
            _session(1, "10:00", _("Pràctica a la piscina"), [LAIA, ORIOL], proposat=1),
            _session(2, "11:30", _("Classe teòrica"), [ORIOL], proposat=2),
            _session(
                3,
                "12:00",
                _("Immersió des de la costa"),
                [],
                motiu=_("Cap instructor amb llicència vigent lliure a aquesta hora."),
            ),
        ],
    },
}
