"""T-DX-42 Apoderado: avisos de la junta i textos legals (P-91, A). Contingut d'exemple.

T-DX-302 (auditoria T-DX-220, P2): una sola safata del soci amb les novetats de la plataforma
(abans «Novetats», T-DX-09 Baliza, que fa la mateixa feina), amb data."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Avisos i novetats")
CONTEXT = {
    # T-DX-336 (ENC-003; P-1200 = A): els avisos del compte (quota, mandats, activitats)
    "personal_unread": 2,
    "personal": [
        {
            "id": "avis-quota",
            "title": _("La teva quota es renova aviat"),
            "text": _(
                "Text d'exemple: la quota es renova el 02/01/2027. "
                "Paga-la abans per no perdre el carnet."
            ),
            "date": "15/12/2026",
            "read": False,
        },
        {
            "id": "avis-sortida",
            "title": _("Canvi d'hora en una sortida"),
            "text": _("Text d'exemple: la sortida de dissabte comença una hora més tard."),
            "date": "10/12/2026",
            "read": False,
        },
        {
            "id": "avis-inscripcio",
            "title": _("Inscripció confirmada al curs d'iniciació"),
            "text": _("Text d'exemple: ja tens plaça. El curs comença el 09/01/2027."),
            "date": "01/12/2026",
            "read": True,
        },
    ],
    # «state»: confirmar (demana confirmar la lectura), confirmat (amb el dia i l'hora), llegit
    "notices": [
        {
            "id": "avis-assemblea",
            "title": _("Convocatòria de l'assemblea"),
            "text": _(
                "Text d'exemple: la junta convoca l'assemblea de socis. Confirma que l'has llegit."
            ),
            "date": "14/11/2026",
            "state": "confirmar",
        },
        {
            "id": "avis-local",
            "title": _("Canvi d'horari del local"),
            "text": _("Text d'exemple: el local obrirà una hora més tard durant aquest mes."),
            "date": "10/11/2026",
            "state": "confirmat",
            "confirmed": "10/11/2026 18:40",
        },
        {
            "id": "avis-calendari",
            "title": _("Calendari de sortides"),
            "text": _("Text d'exemple: ja es pot consultar el calendari de sortides."),
            "date": "02/11/2026",
            "state": "llegit",
        },
    ],
    # Novetats de la plataforma: «new» fins que el soci diu «Entès»
    "news": [
        {
            "id": "nov-carnet",
            "title": _("El carnet ja es pot baixar"),
            "note": _(
                "Des de «El meu carnet» ara pots desar-ne una còpia per quan no tinguis cobertura."
            ),
            "date": "12/11/2026",
            "new": True,
        },
        {
            "id": "nov-tema",
            "title": _("Tema fosc a la configuració"),
            "note": _(
                "A «Seguretat del compte» pots triar el tema clar, el fosc o el del sistema."
            ),
            "date": "03/11/2026",
            "new": False,
        },
    ],
    # Textos legals d'exemple: la versió acceptada i, si n'hi ha una de nova, la que cal acceptar
    "legal": [
        {"name": _("Normes del club"), "version": "2", "accepted": None},
        {"name": _("Política de privacitat"), "version": "3", "accepted": "05/09/2026"},
    ],
}
