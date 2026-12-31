"""Textos editables dels correus dels marges i dels períodes (ENC-018 e; P-383 B, decisió 130), a
l'àrea del mòdul 09 (`apps/expenses/email_texts.py`). Els textos per defecte són els que ja hi
havia, PROVISIONALS [A validar: tresorer i junta]; cap dada personal."""

from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var
from apps.expenses.email_texts import AREA

EMAILS = {
    f"{AREA}.avis-marge-baix": EmailText(
        "avis-marge-baix",
        gettext_lazy("Avís: marge previst per sota del llindar"),
        gettext_lazy(
            "Marge previst per sota del llindar: {activitat}\n\nHola,\n\n"
            "El marge previst de l'activitat «{activitat}» és de {marge}, per sota del llindar de "
            "{llindar}. Revisa'n els ingressos, les despeses o el preu abans que comenci.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": Var(
                gettext_lazy("nom de l'activitat"),
                gettext_lazy("Sortida inventada a la costa"),
                lambda c: c["activity"],
            ),
            "marge": Var(gettext_lazy("marge previst"), "-25,00 €", lambda c: c["margin"]),
            "llindar": Var(gettext_lazy("llindar de l'avís"), "0,00 €", lambda c: c["threshold"]),
        },
        required=("activitat", "marge", "llindar"),
    ),
    f"{AREA}.avis-sense-inscrits": EmailText(
        "avis-sense-inscrits",
        gettext_lazy("Avís: inscripcions tancades sense cap inscrit"),
        gettext_lazy(
            "Tancada sense cap inscrit: {activitat}\n\nHola,\n\n"
            "Les inscripcions de l'activitat «{activitat}» s'han tancat sense cap inscrit i "
            "l'activitat té {cost} de costos previstos.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": Var(
                gettext_lazy("nom de l'activitat"),
                gettext_lazy("Sortida inventada a la costa"),
                lambda c: c["activity"],
            ),
            "cost": Var(gettext_lazy("costos previstos"), "100,00 €", lambda c: c["cost"]),
        },
        required=("activitat", "cost"),
    ),
    f"{AREA}.avis-reobertura-periode": EmailText(
        "avis-reobertura-periode",
        gettext_lazy("Avís: un període reobert"),
        gettext_lazy(
            "S'ha reobert el període {periode}\n\nHola,\n\n"
            "L'administració ha reobert el període {periode}. Motiu: {motiu}\n\n"
            "Mentre és obert, els moviments i els marges d'aquest període es poden tornar a "
            "canviar. Queda al registre d'activitat.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "periode": Var(
                gettext_lazy("dates del període"), "01/01/2027 – 31/03/2027", lambda c: c["period"]
            ),
            "motiu": Var(gettext_lazy("motiu"), "Motiu inventat.", lambda c: c["reason"]),
        },
        required=("periode", "motiu"),
    ),
}
