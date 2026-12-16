"""T-DX-21 Cartola: càrrecs pendents i retornats per antiguitat. Pantalla proposada: el pla no la té
(D1), i els trams de dies són els del recurs, d'exemple. Contingut inventat; els imports ja surten
formatats, i quan funcioni el servidor els calcularà en cèntims.

T-DX-301 (auditoria T-DX-220, P2): una fila per càrrec, de la més antiga a la més nova, i els trams
com a filtre."""

from django.utils.translation import gettext_lazy as _

TITLE = _("Pendents per antiguitat")

PENDING = {"label": _("Pendent"), "symbol": "◷", "css": "estat-avis"}
RETURNED = {"label": _("Retornat"), "symbol": "✕", "css": "estat-error"}


BANDS = [
    {"label": _("0–30 dies"), "count": 2, "amount": "130,00 €"},
    {"label": _("31–60 dies"), "count": 2, "amount": "157,00 €"},
    {"label": _("Més de 60 dies"), "count": 1, "amount": "85,00 €", "late": True},
]


def _charge(number, name, concept, amount, days, status):
    """Un càrrec d'un soci (número i nom de pila inventats) i els dies que fa que es va crear."""
    return {
        "number": number,
        "name": name,
        "concept": concept,
        "amount": amount,
        "days": days,
        "status": status,
    }


CONTEXT = {
    "bands": BANDS,
    "charges": sorted(
        [
            _charge("0275", "Núria", _("Sortida a les Medes"), "45,00 €", 12, PENDING),
            _charge("0275", "Núria", _("Quota anual 2026"), "85,00 €", 74, RETURNED),
            _charge("0388", "Pau", _("Quota anual 2026"), "85,00 €", 45, RETURNED),
            _charge("0412", "Marta", _("Quota anual 2026"), "85,00 €", 25, PENDING),
            _charge("0501", "Arnau", _("Llicència federativa 2026"), "72,00 €", 38, PENDING),
        ],
        key=lambda charge: -charge["days"],
    ),
}
