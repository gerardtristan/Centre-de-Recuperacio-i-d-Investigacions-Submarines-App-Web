"""Textos editables dels correus de les llicències (ENC-018; T-M00-08, `apps/core/texts.py`).

Només l'avís al titular: els avisos interns a l'administració no s'editen (la P-383, decisió 130, no
els hi inclou). El text per defecte és el que ja hi havia, PROVISIONAL [A validar: secretaria].
Sense el número federatiu. L'ajust buit el crea `licences/0011`.
"""

from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var

EMAILS = {
    "texts-licences.avis-venciment-llicencia": EmailText(
        "avis-venciment-llicencia",
        gettext_lazy("Avís al titular que la llicència caduca"),
        gettext_lazy(
            "La teva llicència federativa caduca el {data}\n\nHola,\n\n"
            "La teva llicència federativa ({tipus}) caduca el {data}, d'aquí a {dies} dies.\n\n"
            "Per continuar bussejant amb llicència, la pots renovar des d'aquí:\n{enllac}\n\n"
            "Si ja l'has renovada, no cal que facis res. Si tens cap dubte, respon aquest correu."
        ),
        {
            "tipus": Var(
                gettext_lazy("tipus de llicència"), "Llicència anual", lambda c: c["licence_type"]
            ),
            "data": Var(gettext_lazy("dia que caduca"), "15/01/2027", lambda c: c["expires_on"]),
            "dies": Var(gettext_lazy("dies que falten"), "30", lambda c: c["days_before"]),
            "enllac": Var(
                gettext_lazy("enllaç per renovar-la"),
                "https://cris1954.cat/llicencies/",
                lambda c: c["link"],
            ),
        },
        required=("data", "enllac"),
    ),
}
