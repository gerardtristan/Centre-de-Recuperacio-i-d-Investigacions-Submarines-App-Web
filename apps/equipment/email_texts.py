"""Textos editables dels correus del material (ENC-018; T-M00-08, `apps/core/texts.py`).

Només el del càrrec del lloguer al participant: l'avís intern de les revisions no s'edita (P-383,
opció A mentre no es respongui). El text per defecte és el que ja hi havia, PROVISIONAL [A validar:
junta i tresorer, S-M03-03]. L'ajust buit el crea `equipment/0014`.
"""

from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var

EMAILS = {
    "texts-equipment.avis-carrec-lloguer": EmailText(
        "avis-carrec-lloguer",
        gettext_lazy("Càrrec del material llogat"),
        gettext_lazy(
            "Lloguer de material: {activitat}\n\nHola,\n\n"
            "Per a «{activitat}» t'hem llogat material ({material}). El lloguer té un càrrec de "
            "{import}, a part de la inscripció.\n"
            "El pots pagar aquí: {enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {
            "activitat": Var(
                gettext_lazy("nom de l'activitat"),
                "Sortida inventada a la costa",
                lambda c: c["title"],
            ),
            "material": Var(
                gettext_lazy("tipus de material"), "Regulador", lambda c: c["equipment"]
            ),
            "import": Var(gettext_lazy("import a pagar"), "12,00 €", lambda c: c["amount"]),
            "enllac": Var(
                gettext_lazy("enllaç per pagar"),
                "https://cris1954.cat/pagament/",
                lambda c: c["link"],
            ),
        },
        required=("activitat", "material", "import", "enllac"),
    ),
}
