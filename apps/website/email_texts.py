"""Textos editables dels correus de la web pública (ENC-018; T-M00-08, `apps/core/texts.py`).

La resposta a un missatge de contacte, el que envolta cada butlletí, l'enllaç de baixa demanat i
l'avís que el butlletí s'ha aturat (`website/0040`). La
confirmació del butlletí (un enllaç d'un sol ús) i l'avís intern d'un missatge nou no s'editen
(la P-383, decisió 130, no els hi inclou). Els textos per defecte són els que ja hi havia,
PROVISIONALS [A validar: junta i secretaria]. Els ajustos buits els crea `website/0037`.
"""

from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var

AREA = "texts-website"
_UNSUBSCRIBE = "https://cris1954.cat/butlleti/"

EMAILS = {
    # T-M07-13b (P-M07-D): el missatge del visitant no es repeteix al correu.
    f"{AREA}.resposta-contacte": EmailText(
        "resposta-contacte",
        gettext_lazy("Resposta a un missatge de contacte"),
        gettext_lazy(
            "Resposta del C.R.I.S.: {motiu}\n\nHola,\n\n"
            "Gràcies per escriure'ns («{motiu}»). Aquesta és la nostra resposta:\n\n"
            "{resposta}\n\n"
            "Si tens cap altre dubte, respon aquest correu."
        ),
        {
            "motiu": Var(
                gettext_lazy("motiu del missatge"), "Cursos i sortides", lambda c: c["reason"]
            ),
            "resposta": Var(
                gettext_lazy("la resposta que s'ha escrit"),
                "El proper curs comença al gener.",
                lambda c: c["answer"],
            ),
        },
        required=("resposta",),
    ),
    # T-M07-14b (RN-M07-06, CA-M07-08). Qui l'envia i la baixa hi han de ser sempre: són variables
    # obligatòries, i un text sense elles no es desa.
    f"{AREA}.butlleti": EmailText(
        "butlleti",
        gettext_lazy("Butlletí: el que envolta el contingut"),
        gettext_lazy(
            "{assumpte}\n\n{contingut}\n\n--\n"
            "Reps aquest butlletí perquè t'hi vas subscriure al web del {club}\n"
            "Dona't de baixa: {baixa}\n"
            "Rep-ne menys: {menys}"
        ),
        {
            "assumpte": Var(
                gettext_lazy("assumpte del butlletí"),
                "Novetats inventades de gener",
                lambda c: c["subject"],
            ),
            "contingut": Var(
                gettext_lazy("contingut del butlletí"),
                "Aquest mes hi ha dues sortides noves.",
                lambda c: c["body"],
            ),
            "club": Var(gettext_lazy("club que l'envia"), "C.R.I.S.", lambda c: "C.R.I.S."),
            "baixa": Var(
                gettext_lazy("enllaç de baixa"), _UNSUBSCRIBE, lambda c: c["unsubscribe_url"]
            ),
            "menys": Var(
                gettext_lazy("enllaç per rebre'n menys"),
                f"{_UNSUBSCRIBE}?menys",
                lambda c: f"{c['unsubscribe_url']}?menys",
            ),
        },
        required=("assumpte", "contingut", "club", "baixa"),
    ),
    # T-M07-33 (108, C.5): només surt si l'adreça rep el butlletí.
    f"{AREA}.enllac-baixa-butlleti": EmailText(
        "enllac-baixa-butlleti",
        gettext_lazy("Enllaç per donar-se de baixa del butlletí"),
        gettext_lazy(
            "Baixa del butlletí del C.R.I.S.\n\nHola,\n\n"
            "Hem rebut una petició per donar de baixa aquesta adreça del butlletí del C.R.I.S. "
            "Per fer-ho, obre aquest enllaç i prem el botó «Dona'm de baixa»:\n\n"
            "{enllac}\n\n"
            "Si no ho has demanat tu, no cal que facis res: continuaràs rebent el butlletí."
        ),
        {
            "enllac": Var(gettext_lazy("enllaç de baixa"), _UNSUBSCRIBE, lambda c: c["link"]),
        },
        required=("enllac",),
    ),
    # P-1230 B (decisió 131): només a una adreça que s'hi havia subscrit.
    f"{AREA}.butlleti-aturat": EmailText(
        "butlleti-aturat",
        gettext_lazy("Avís que el butlletí s'ha aturat"),
        gettext_lazy(
            "Ja no rebràs el butlletí del C.R.I.S.\n\nHola,\n\n"
            "En un formulari del web del C.R.I.S., algú ha escrit aquesta adreça i ha marcat que "
            "no vol rebre informació d'activitats. Per això hem aturat el butlletí.\n\n"
            "Si has estat tu, no cal que facis res.\n\n"
            "Si no has estat tu o has canviat d'opinió, t'hi pots tornar a subscriure aquí:\n\n"
            "{enllac}"
        ),
        {
            "enllac": Var(
                gettext_lazy("enllaç per tornar-s'hi a subscriure"),
                "https://cris1954.cat/butlleti/",
                lambda c: c["link"],
            ),
        },
        required=("enllac",),
    ),
}
