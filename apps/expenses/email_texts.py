"""Textos editables dels correus de les despeses (ENC-018 e; P-383 B, decisió 130; T-M00-08,
`apps/core/texts.py`).

L'àrea `texts-expenses` és una sola per a tot el mòdul 09: els ajuts, els marges i la facturació hi
posen els seus des del seu `email_texts.py`. Els textos per defecte són els que ja hi havia,
PROVISIONALS [A validar: tresorer i junta]: només referències internes, cap dada personal. Els
ajustos buits els crea `expenses/0013`.
"""

from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var

AREA = "texts-expenses"

_EXPENSE = Var(gettext_lazy("número intern de la despesa"), "1", lambda c: c["expense_id"])

EMAILS = {
    f"{AREA}.avis-despesa-sense-factura": EmailText(
        "avis-despesa-sense-factura",
        gettext_lazy("Avís: una despesa sense factura"),
        gettext_lazy(
            "Una despesa sense factura\n\nHola,\n\n"
            "S'ha registrat la despesa {despesa} sense la factura adjunta. Mentre no la tingui, "
            "surt a «Despeses sense factura» i el període no es pot tancar.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"despesa": _EXPENSE},
        required=("despesa",),
    ),
    f"{AREA}.avis-document-illegible": EmailText(
        "avis-document-illegible",
        gettext_lazy("Avís: cal tornar a pujar un document"),
        gettext_lazy(
            "Cal tornar a pujar un document d'una despesa\n\nHola,\n\n"
            "El document «{document}» de la despesa {despesa} s'ha marcat com a il·legible. "
            "Motiu: {motiu}\n\n"
            "Torna'l a pujar des de la plataforma quan puguis. Mentre no arribi el nou, la "
            "despesa compta com si no el tingués.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "document": Var(gettext_lazy("quin document és"), "Factura", lambda c: c["document"]),
            "despesa": _EXPENSE,
            "motiu": Var(gettext_lazy("motiu"), "Motiu inventat.", lambda c: c["reason"]),
        },
        required=("document", "despesa", "motiu"),
    ),
}
