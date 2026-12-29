"""Textos editables dels correus del material (ENC-018; T-M00-08, `apps/core/texts.py`).

Només el del càrrec del material, llogat o del club, al participant: l'avís
intern de les revisions no s'edita (la P-383, decisió 130, no l'hi inclou). El text per defecte és
PROVISIONAL [A validar: junta i tresorer, S-M03-03]. L'ajust buit el crea `equipment/0014`.
"""

from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var

EMAILS = {
    "texts-equipment.avis-carrec-lloguer": EmailText(
        "avis-carrec-lloguer",
        gettext_lazy("Càrrec del material"),
        gettext_lazy(
            "Material de l'activitat: {activitat}\n\nHola,\n\n"
            "Per a «{activitat}» tens material reservat ({material}). Té un càrrec de "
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
