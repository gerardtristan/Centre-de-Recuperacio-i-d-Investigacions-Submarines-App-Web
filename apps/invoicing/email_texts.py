"""Text editable de l'avís d'un salt a la numeració de les factures (ENC-018 e; P-383 B, decisió
130), a l'àrea del mòdul 09 (`apps/expenses/email_texts.py`). El text per defecte és el que ja hi
havia, PROVISIONAL [A validar: tresorer]; cap dada del client."""

from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var
from apps.expenses.email_texts import AREA

EMAILS = {
    f"{AREA}.avis-salt-serie-factures": EmailText(
        "avis-salt-serie-factures",
        gettext_lazy("Avís: un salt a la numeració de les factures"),
        gettext_lazy(
            "Un salt a la numeració de les factures\n\nHola,\n\n"
            "A la sèrie {serie} s'esperava el número {esperat} i el servei de facturació ha donat "
            "el {rebut}. Cal comprovar-ho amb el servei abans de continuar.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "serie": Var(gettext_lazy("sèrie de les factures"), "F", lambda c: c["series"]),
            "esperat": Var(gettext_lazy("número que tocava"), "12", lambda c: c["expected"]),
            "rebut": Var(gettext_lazy("número que ha arribat"), "14", lambda c: c["got"]),
        },
        required=("serie", "esperat", "rebut"),
    ),
}
