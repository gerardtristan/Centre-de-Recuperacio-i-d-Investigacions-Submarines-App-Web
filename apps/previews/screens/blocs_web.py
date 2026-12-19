"""T-M07-19 Catàleg de blocs de la web pública (decisió 106, RN-M07-15). Contingut d'exemple, fix.

Cada bloc es pinta amb la seva plantilla real, `website/blocs/<kind>.html`, amb un `block` com el
que donarà el renderitzador del 07 (els camps «md» ja convertits; aquí, text pla, que s'escapa)."""

from datetime import date

from django.template.loader import render_to_string
from django.templatetags.static import static
from django.utils.functional import lazy
from django.utils.safestring import SafeString
from django.utils.translation import gettext_lazy as _


class _Columna:
    """Una columna d'una secció, pintada quan es mostra (com fa el renderitzador del 07)."""

    def __init__(self, *blocks):
        self.blocks = blocks

    def __str__(self):
        html = SafeString()  # cada bloc ja és HTML segur: l'ha pintat (i escapat) la seva plantilla
        for b in self.blocks:
            html += render_to_string(f"website/blocs/{b['kind']}.html", {"block": b})
        return html


def _foto(nom, alt, amplada=1600, alcada=1200):
    """Una foto del club de static/img/web (T-M07-31), com la donarà el renderitzador (`media`)."""
    url = lazy(static, str)(f"img/web/{nom}.jpg")
    return {"url": url, "alt_text": alt, "width": amplada, "height": alcada}


ESTRELLA = _foto(
    "fauna-estrella-de-mar-vermella", _("Una estrella de mar vermella sobre algues blanques.")
)
NUDIBRANQUI = _foto(
    "fauna-nudibranqui-lila", _("Un nudibranqui lila i taronja sobre una esponja vermella.")
)
ANEMONA = _foto(
    "fauna-anemona-groga", _("Una anemone groga oberta entre algues vermelles i liles."), 1600, 900
)
SARG = _foto("fauna-sarg-i-roca", _("Un sarg neda davant d'una roca coberta d'algues."))
BUSSEJADOR = _foto(
    "immersio-paret-amb-algues", _("Un bussejador davant d'una paret coberta d'algues."), 1600, 900
)
CORDA = _foto(
    "immersio-descens-per-la-corda", _("Un bussejador baixa agafat a la corda de l'ancoratge.")
)

PISCINA = _foto(
    "piscina-grup-sota-l-aigua", _("Diversos bussejadors neden pel fons de la piscina.")
)
NETEJA = _foto(
    "projectes-caixa-de-posidonia", _("Una caixa plena de fragments de posidònia recollits.")
)
BARCA = _foto(
    "sortida-a-punt-d-entrar", _("Bussejadors a la borda de la barca, a punt d'entrar."), 1200, 1600
)


def _act(titol, tipus, dia, preu=None, places=None, foto=None):
    """Una activitat inventada, com la donarà el renderitzador (sense noms de persones)."""
    return {
        "title": titol,
        "kind_label": tipus,
        "url": "#",
        "start": dia,
        "price": preu,
        "places_left": places,
        "photo": foto,
    }


ACTIVITATS = [
    _act(_("Bateig a la piscina"), _("Bateig"), date(2026, 12, 13), "30,00 €", 6, PISCINA),
    _act(_("Sortida a les Medes"), _("Sortida"), date(2026, 12, 20), "45,00 €", 0, BARCA),
    _act(_("Neteja del fons del port"), _("Medi ambient"), date(2027, 1, 10), None, None, NETEJA),
]

TITLE = _("Blocs de la web")
# T-DX-246 (auditoria, P2): mostrari dels blocs de l'editor, no una pantalla; a part a l'índex
MOSTRARI = True
CONTEXT = {
    "groups": [
        {
            "name": _("Text"),
            "blocks": [
                {"kind": "heading", "level": 2, "text": _("Bussejar a la Mediterrània")},
                {
                    "kind": "text",
                    "title": _("Qui som"),
                    "body": _(
                        "Text d'exemple: un club de busseig de Barcelona que fa cursos, sortides "
                        "i projectes de medi ambient amb voluntaris."
                    ),
                    "width": "normal",
                },
                {"kind": "heading", "level": 3, "text": _("Sortides de cada mes")},
                {
                    "kind": "quote",
                    "text": _("Text d'exemple: la primera immersió no s'oblida mai."),
                    "attribution": _("Un alumne del curs d'iniciació"),
                    "background": "soft",
                },
                {
                    "kind": "quote",
                    "text": _("Text d'exemple: tenir cura del fons marí és cosa de tots."),
                    "background": "marine",
                },
                {
                    "kind": "list",
                    "title": _("Què cal portar"),
                    "items": [_("Roba de bany"), _("Tovallola"), _("La llicència al dia")],
                    "style": "checks",
                },
                {
                    "kind": "list",
                    "title": _("Com t'hi apuntes"),
                    "items": [_("Tria la sortida"), _("Omple les teves dades"), _("Paga la plaça")],
                    "style": "numbers",
                },
                {
                    "kind": "disclosure",
                    "question": _("Cal saber bussejar per venir a un bateig?"),
                    "answer": _("Text d'exemple: no, el bateig és per a qui no ha bussejat mai."),
                },
                {
                    "kind": "callout",
                    "tone": "info",
                    "title": _("Inscripcions obertes"),
                    "body": _("Text d'exemple: les places de dissabte es tanquen dijous."),
                },
                {
                    "kind": "callout",
                    "tone": "warning",
                    "body": _("Text d'exemple: si fa mala mar, la sortida es pot ajornar."),
                },
            ],
        },
        {
            "name": _("Mitjans"),
            "blocks": [
                {
                    "kind": "image",
                    "media": BUSSEJADOR,
                    "caption": _("Immersió de maig."),
                    "width": "wide",
                },
                {
                    "kind": "gallery",
                    "media": [ESTRELLA, NUDIBRANQUI, ANEMONA, SARG],
                    "caption": _("Fauna del fons marí."),
                    "columns": 4,
                },
                {
                    "kind": "carousel",
                    "media": [ESTRELLA, NUDIBRANQUI, ANEMONA, SARG],
                    "caption": _("Fauna del fons marí."),
                },
                {
                    "kind": "map",
                    "media": BARCA,
                    "url": "https://mapes.exemple.cat/local",  # RFC 2606: no porta enlloc
                    "caption": _("Text d'exemple: el local del club."),
                    "width": "normal",
                },
                {
                    "kind": "image_text",
                    "media": CORDA,
                    "title": _("Aprèn a bussejar"),
                    "body": _("Text d'exemple: cursos des de l'iniciació, a la piscina i al mar."),
                    "image_side": "right",
                    "background": "soft",
                },
                {
                    "kind": "video",
                    "source": "youtube",
                    "embed_url": "",  # buit: al catàleg, el clic no carrega res (video-web.js)
                    "notice": _(
                        "En prémer, es carrega el vídeo des de YouTube (Google), que pot desar "
                        "galetes i saber que l'has vist."
                    ),
                    "title": _("Un bateig al mar"),
                    "thumbnail": SARG,
                },
                {"kind": "file", "file": {"url": "#"}, "label": _("Programa de cursos (exemple)")},
            ],
        },
        {
            "name": _("Dades del club"),
            "blocks": [
                {
                    "kind": "upcoming_activities",
                    "title": _("Properes activitats"),
                    "items": ACTIVITATS,
                    "layout": "cards",
                },
                {
                    "kind": "featured_activities",
                    "title": _("Destacades"),
                    "items": ACTIVITATS[:2],
                    "layout": "list",
                },
                {
                    "kind": "past_activities",
                    "title": _("Activitats fetes"),
                    "items": [],
                    "layout": "cards",
                },
                {
                    "kind": "recent_news",
                    "title": _("Notícies"),
                    "items": [
                        {
                            "title": _("Comença la temporada de sortides"),
                            "url": "#",
                            "date": date(2026, 11, 20),
                        },
                        {
                            "title": _("Nou curs d'iniciació al gener"),
                            "url": "#",
                            "date": date(2026, 11, 12),
                        },
                    ],
                    "layout": "list",
                },
                {
                    "kind": "faq_topic",
                    "topic_name": _("Quotes"),
                    "questions": [
                        {
                            "question": _("Quan es paga la quota?"),
                            "answer": _("Text d'exemple: un cop l'any."),
                        },
                    ],
                },
                {
                    "kind": "key_figures",
                    "items": [
                        {"value": "1954", "label": _("Any de fundació")},
                        {"value": "12", "label": _("Text d'exemple: sortides l'any")},
                        {"value": "3", "label": _("Text d'exemple: projectes")},
                    ],
                    "background": "marine",
                },
                {
                    "kind": "project_cards",
                    "items": [
                        {
                            "title": _("Posidònia"),
                            "body": _("Text d'exemple: seguiment."),
                            "media": NETEJA,
                        },
                        {
                            "title": _("Busseig inclusiu"),
                            "body": _("Text d'exemple: piscina."),
                            "media": PISCINA,
                        },
                    ],
                    "columns": 2,
                },
                {"kind": "featured_trip", "activity": ACTIVITATS[1], "background": "soft"},
            ],
        },
        {
            "name": _("Disposició"),
            "blocks": [
                {
                    "kind": "section",
                    "background": "soft",
                    "width": "wide",
                    "columns": [
                        _Columna(
                            {"kind": "heading", "level": 3, "text": _("Cursos")},
                            {"kind": "text", "body": _("Text d'exemple: de l'iniciació a guia.")},
                        ),
                        _Columna(
                            {"kind": "heading", "level": 3, "text": _("Sortides")},
                            {"kind": "text", "body": _("Text d'exemple: cada cap de setmana.")},
                        ),
                        _Columna(
                            {"kind": "heading", "level": 3, "text": _("Medi ambient")},
                            {"kind": "text", "body": _("Text d'exemple: neteges i seguiments.")},
                        ),
                    ],
                },
                {"kind": "divider"},
                {"kind": "spacer", "size": "small"},
            ],
        },
        {
            "name": _("Acció"),
            "blocks": [
                {"kind": "button", "label": _("Veure les sortides"), "target": "#"},
                {
                    "kind": "join_cta",
                    "title": _("Fes-te soci del C.R.I.S."),
                    "body": _("Text d'exemple: cursos, sortides i material del club."),
                    "background": "marine",
                },
                {"kind": "newsletter"},
                {"kind": "contact_form", "title": _("Tens alguna pregunta?")},
            ],
        },
    ],
}
