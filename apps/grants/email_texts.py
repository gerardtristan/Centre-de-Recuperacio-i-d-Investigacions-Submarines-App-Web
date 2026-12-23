"""Textos editables dels correus dels ajuts (ENC-018 e; P-383 B, decisió 130), a l'àrea del mòdul 09
(`apps/expenses/email_texts.py`): els recordatoris de les dates (`reminders.py`) i els avisos del
paquet de justificació (`package.py`).

Els textos per defecte són els que ja hi havia, PROVISIONALS [A validar: tresorer i junta]: només
l'organisme, la convocatòria, les dates i les referències; cap dada personal ni la descripció d'un
requeriment. El que canviava segons el cas són textos diferents (`when`).
"""

from django.utils.translation import gettext_lazy, ngettext

from apps.core.texts import EmailText, Var
from apps.expenses.email_texts import AREA

_COMMON = {
    "sollicitud": Var(
        gettext_lazy("número intern de la sol·licitud"), "1", lambda c: c["application_id"]
    ),
    "convocatoria": Var(
        gettext_lazy("nom de la convocatòria"),
        gettext_lazy("Ajut inventat 2027"),
        lambda c: c["call"],
    ),
    "organisme": Var(
        gettext_lazy("organisme que convoca"),
        gettext_lazy("Organisme inventat"),
        lambda c: c["body"],
    ),
}
_DAYS = Var(gettext_lazy("dies que falten"), "14", lambda c: c["days"])
_DUE_ON = Var(gettext_lazy("data límit"), "15/01/2027", lambda c: c["due_on"])
_VERSION = Var(gettext_lazy("versió enviada del paquet"), "1", lambda c: c["version"])
_EXPENSE = Var(gettext_lazy("número intern de la despesa"), "1", lambda c: c["expense_id"])


def _left_out(context) -> str:
    total = context["count"]
    return ngettext(
        "%(total)s despesa n'ha quedat fora", "%(total)s despeses n'han quedat fora", total
    ) % {"total": total}


def _email(template, label, default, variables, when=None):
    """Tot és obligatori menys l'organisme: la sol·licitud i la convocatòria ja diuen quin és."""
    return EmailText(
        template, label, default, _COMMON | variables, when=when,
        required=("sollicitud", "convocatoria", *variables),
    )  # fmt: skip


_EMAILS = {
    "avis-ajut-tancament": _email(
        "avis-ajut-tancament",
        gettext_lazy("Ajuts: la convocatòria tanca aviat"),
        gettext_lazy(
            "Ajut: «{convocatoria}» tanca d'aquí a {dies} dies\n\nHola,\n\n"
            "La convocatòria «{convocatoria}» ({organisme}) tanca el {data}, d'aquí a {dies} dies, "
            "i la sol·licitud {sollicitud} encara no s'ha presentat.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "data": Var(gettext_lazy("dia que tanca"), "15/01/2027", lambda c: c["closes_on"]),
            "dies": _DAYS,
        },
    ),
    "avis-ajut-resposta": _email(
        "avis-ajut-resposta",
        gettext_lazy("Ajuts: avui és la data prevista de resposta"),
        gettext_lazy(
            "Ajut: avui és la data prevista de resposta de «{convocatoria}»\n\nHola,\n\n"
            "La sol·licitud {sollicitud} a la convocatòria «{convocatoria}» ({organisme}) es va "
            "presentar el {presentada} i la resposta era prevista per al {prevista}. Encara consta "
            "com a presentada: potser cal preguntar-ho a l'organisme.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "presentada": Var(
                gettext_lazy("dia que es va presentar"), "15/10/2026", lambda c: c["submitted_on"]
            ),
            "prevista": Var(
                gettext_lazy("dia previst de resposta"), "15/01/2027", lambda c: c["expected_on"]
            ),
        },
    ),
    "avis-ajut-justificacio": _email(
        "avis-ajut-justificacio",
        gettext_lazy("Ajuts: la justificació venç aviat"),
        gettext_lazy(
            "Ajut: la justificació de «{convocatoria}» venç d'aquí a {dies} dies\n\nHola,\n\n"
            "La justificació de la sol·licitud {sollicitud} a la convocatòria «{convocatoria}» "
            "({organisme}) venç el {data}, d'aquí a {dies} dies. Revisa que totes les despeses "
            "lligades tinguin la factura i el comprovant.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"data": _DUE_ON, "dies": _DAYS},
    ),
    "avis-ajut-requeriment-nou": _email(
        "avis-ajut-requeriment",
        gettext_lazy("Ajuts: requeriment d'esmena nou"),
        gettext_lazy(
            "Ajut: requeriment d'esmena nou\n\nHola,\n\n"
            "S'ha registrat un requeriment d'esmena a la sol·licitud {sollicitud} de la "
            "convocatòria «{convocatoria}» ({organisme}). La data límit és el {data}.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"data": _DUE_ON},
        when=lambda c: not c["days"],
    ),
    "avis-ajut-requeriment": _email(
        "avis-ajut-requeriment",
        gettext_lazy("Ajuts: un requeriment d'esmena venç aviat"),
        gettext_lazy(
            "Ajut: un requeriment d'esmena venç d'aquí a {dies} dies\n\nHola,\n\n"
            "El requeriment d'esmena de la sol·licitud {sollicitud} a la convocatòria "
            "«{convocatoria}» ({organisme}) venç el {data}, d'aquí a {dies} dies, i encara no s'ha "
            "respost.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"data": _DUE_ON, "dies": _DAYS},
        when=lambda c: bool(c["days"]),
    ),
    "avis-ajut-despeses-fora": _email(
        "avis-ajut-paquet",
        gettext_lazy("Ajuts: despeses fora del paquet de justificació"),
        gettext_lazy(
            "Ajut: hi ha despeses fora del paquet de justificació\n\nHola,\n\n"
            "En generar el paquet de justificació de la sol·licitud {sollicitud} a la convocatòria "
            "«{convocatoria}» ({organisme}), {despeses} (sense factura, sense comprovant, "
            "il·legible, anul·lada o sense la còpia emmascarada). La plataforma en diu el "
            "motiu.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "despeses": Var(
                gettext_lazy("quantes despeses n'han quedat fora"),
                "2 despeses n'han quedat fora",
                _left_out,
            )
        },
        when=lambda c: c["kind"] == "excluded",
    ),
    "avis-ajut-despesa-anullada": _email(
        "avis-ajut-paquet",
        gettext_lazy("Ajuts: despesa anul·lada d'un paquet enviat"),
        gettext_lazy(
            "Ajut: s'ha anul·lat una despesa d'un paquet enviat\n\nHola,\n\n"
            "S'ha anul·lat la despesa {despesa}, de {import}, que és a la versió {versio} enviada "
            "del paquet de la sol·licitud {sollicitud} a la convocatòria «{convocatoria}» "
            "({organisme}). El paquet enviat no canvia: decideix què cal fer.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "despesa": _EXPENSE,
            "import": Var(gettext_lazy("import imputat"), "120,00 €", lambda c: c["amount"]),
            "versio": _VERSION,
        },
        when=lambda c: c["kind"] == "annulled",
    ),
    "avis-ajut-document-illegible": _email(
        "avis-ajut-paquet",
        gettext_lazy("Ajuts: document il·legible d'un paquet enviat"),
        gettext_lazy(
            "Ajut: un document d'un paquet enviat és il·legible\n\nHola,\n\n"
            "S'ha marcat il·legible el document «{document}» de la despesa {despesa}, que és a la "
            "versió {versio} enviada del paquet de la sol·licitud {sollicitud} a la convocatòria "
            "«{convocatoria}» ({organisme}). El paquet enviat no canvia: si cal, obre un "
            "requeriment d'iniciativa del club.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "document": Var(gettext_lazy("quin document és"), "Factura", lambda c: c["document"]),
            "despesa": _EXPENSE,
            "versio": _VERSION,
        },
        when=lambda c: c["kind"] == "illegible",
    ),
}

EMAILS = {f"{AREA}.{name}": entry for name, entry in _EMAILS.items()}
