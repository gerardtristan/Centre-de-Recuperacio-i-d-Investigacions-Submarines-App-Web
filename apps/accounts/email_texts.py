"""Text editable del correu d'invitació a qui no és soci (ENC-140; T-M00-08), a l'àrea de socis.
Per defecte, PROVISIONAL [A validar: junta i secretaria]: no diu «soci» ni cap dada de la persona.
L'ajust buit el crea `core/0139`."""

from django.utils.translation import gettext_lazy

from apps.core.texts import SECTION, EmailText, Var

EMAILS = {
    f"{SECTION}.invitacio-no-soci": EmailText(
        "invitacio-no-soci",
        gettext_lazy("Invitació a crear el compte, a qui no és soci"),
        gettext_lazy(
            "Crea el teu compte del C.R.I.S.\n\nHola,\n\n"
            "El C.R.I.S. té les teves dades perquè t'has apuntat a una activitat o has fet un "
            "tràmit amb el club. Per crear el teu compte i triar la contrasenya, obre aquest "
            "enllaç:\n{enllac}\n\n"
            "L'enllaç caduca d'aquí a {hores} hores i només serveix una vegada.\n\n"
            "Amb el compte podràs veure les teves activitats i pagar el que tinguis pendent.\n\n"
            "Si l'enllaç ha caducat, respon aquest correu i te'n tornarem a enviar un. Si no saps "
            "de què et parlem, no cal que facis res."
        ),
        {
            "enllac": Var(
                gettext_lazy("enllaç per crear el compte"),
                "https://cris1954.cat/compte/invitacio/exemple/",
                lambda c: c["link"],
            ),
            "hores": Var(gettext_lazy("hores que dura l'enllaç"), "48", lambda c: c["hours"]),
        },
        required=("enllac",),
    )
}
