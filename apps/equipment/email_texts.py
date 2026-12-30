"""Textos editables dels correus del material (ENC-018; T-M00-08, `apps/core/texts.py`).

El del càrrec del material, llogat o del club, el de tots els càrrecs d'un convidat (P-1357) i el
d'un preu que puja (ENC-151 b): l'avís
intern de les revisions no s'edita (la P-383, decisió 130, no l'hi inclou). El text per defecte és
PROVISIONAL [A validar: junta i tresorer, S-M03-03]. Els ajustos buits els creen `equipment/0014`,
`0019` i `0020`.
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
    "texts-equipment.avis-carrecs-convidat": EmailText(
        "avis-carrecs-convidat",
        gettext_lazy("Càrrecs del material d'un convidat, amb tots els enllaços"),
        gettext_lazy(
            "Material de l'activitat: {activitat}\n\nHola,\n\n"
            "Per a «{activitat}» tens material reservat ({material}). Cada cosa té el seu càrrec, "
            "a part de la inscripció: en total, {import}.\n"
            "Els pots pagar un per un, sense crear cap compte:\n\n{enllacos}\n\n"
            "Els enllaços caduquen d'aquí a {dies} dies. Són personals: no els reenviïs a ningú."
            "\n\nSi tens cap dubte, respon aquest correu."
        ),
        {
            "activitat": Var(
                gettext_lazy("nom de l'activitat"),
                "Sortida inventada a la costa",
                lambda c: c["title"],
            ),
            "material": Var(
                gettext_lazy("tipus de material"), "Jaquet, Regulador", lambda c: c["equipment"]
            ),
            "import": Var(gettext_lazy("import total"), "24,00 €", lambda c: c["amount"]),
            "enllacos": Var(
                gettext_lazy("cada càrrec, amb l'import i l'enllaç per pagar-lo"),
                "Lloguer de material: Jaquet: 12,00 €\nhttps://cris1954.cat/convidat/exemple-1/"
                "\n\n"
                "Lloguer de material: Regulador: 12,00 €\n"
                "https://cris1954.cat/convidat/exemple-2/",
                lambda c: c["links"],
            ),
            "dies": Var(gettext_lazy("dies que duren els enllaços"), "7", lambda c: str(c["days"])),
        },
        required=("activitat", "material", "import", "enllacos"),
    ),
    "texts-equipment.avis-preu-material": EmailText(
        "avis-preu-material",
        gettext_lazy("Preu del material que puja"),
        gettext_lazy(
            "Ha pujat el preu del material: {activitat}\n\nHola,\n\n"
            "Ha pujat el preu del material que tens reservat per a «{activitat}»: {material}.\n"
            "Digues si l'acceptes o si no el vols llogar: {enllac}\n"
            "Mentre no responguis, val el preu d'abans.\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {
            "activitat": Var(
                gettext_lazy("nom de l'activitat"),
                "Sortida inventada a la costa",
                lambda c: c["title"],
            ),
            "material": Var(
                gettext_lazy("material, amb el preu d'abans i el d'ara"),
                "Regulador: abans 12,00 €, ara 15,00 €",
                lambda c: c["equipment"],
            ),
            "enllac": Var(
                gettext_lazy("enllaç per respondre"),
                "https://cris1954.cat/socis/activitats/",
                lambda c: c["link"],
            ),
        },
        required=("activitat", "material", "enllac"),
    ),
}
