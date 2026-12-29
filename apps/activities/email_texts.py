"""Textos editables de les activitats (ENC-018; T-M00-08, `apps/core/texts.py`): els correus i, a
`HELP`, les etapes de «Com va» (ENC-172; `journey`), amb l'ajust buit de `core/0145`.

Els que `notifications.py` envia als participants. L'avís intern de la sol·licitud de baixa no
s'edita: la P-383 (decisió 130) no l'hi inclou.

El text per defecte és el que ja hi havia, PROVISIONAL [A validar: secretaria, i responsable de
cursos i sortides els dels cursos]. Els paràgrafs que canviaven segons el cas són textos diferents
(`when`). Cap variable no dona el motiu d'un «no apte» ni d'una cancel·lació del participant, ni cap
dada d'una altra persona inscrita (RN-M02-19). Els ajustos buits els crea `activities/0037` (i
`0043` i `0045`).
"""

from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, HelpText, Var, short_date

AREA = "texts-activities"


def _date_time(value) -> str:
    return f"{short_date(value)} {value:%H:%M}"


def _time_and_place(context) -> str:
    """Una línia per a l'hora i una per al lloc, si n'hi ha: una sortida pot no tenir-ne."""
    lines = []
    if context["time"]:
        lines.append(_("Hora: %(time)s") % {"time": context["time"]})
    if context["place"]:
        lines.append(_("Lloc: %(place)s") % {"place": context["place"]})
    return "".join(f"{line}\n" for line in lines)


def _dates_and_place(context) -> str:
    """Com queda l'activitat després d'un canvi (RN-M02-18): només el que en té."""
    first, last = short_date(context["starts_on"]), short_date(context["ends_on"])
    if first == last:
        lines = [_("Dia: %(day)s") % {"day": first}]
    else:
        lines = [_("Dies: del %(first)s al %(last)s") % {"first": first, "last": last}]
    if context["place"]:
        lines.append(_("Lloc: %(place)s") % {"place": context["place"]})
    if context["meeting_point"]:
        lines.append(_("Punt de trobada: %(place)s") % {"place": context["meeting_point"]})
    return "".join(f"{line}\n" for line in lines)


def _classes(context) -> str:
    return "\n".join(
        f"- {short_date(item['day'])} {item['time']} · {item['place']}"
        for item in context["sessions"]
    )


_TITLE = Var(
    gettext_lazy("nom de l'activitat"), "Sortida inventada a la costa", lambda c: c["title"]
)
_DAY = Var(gettext_lazy("dia"), "15/01/2027", lambda c: short_date(c["day"]))
_REASON = Var(gettext_lazy("motiu"), "Mala mar (exemple)", lambda c: c["reason"])
_CLASSES = Var(
    gettext_lazy("dia, hora i lloc de cada classe"),
    "- 15/01/2027 10:00 · Piscina (exemple)\n- 22/01/2027 10:00 · Piscina (exemple)",
    _classes,
)
_EMAILS = {
    "recordatori-activitat": EmailText(
        "recordatori-activitat",
        gettext_lazy("Recordatori d'una sessió o d'una sortida"),
        gettext_lazy(
            "Recordatori: {activitat}\n\nHola,\n\n"
            "Et recordem que el {data} tens «{activitat}».\n{hora_i_lloc}\n"
            "Si no hi pots anar, avisa el club tan aviat com puguis.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "data": _DAY,
            "hora_i_lloc": Var(
                gettext_lazy("una línia amb l'hora i una amb el lloc, si n'hi ha"),
                "Hora: 10:00\nLloc: Port (exemple)\n",
                _time_and_place,
            ),
        },
        required=("activitat", "data", "hora_i_lloc"),
    ),
    "resultat-curs-apte": EmailText(
        "resultat-curs",
        gettext_lazy("Resultat del curs: apte"),
        gettext_lazy(
            "Resultat del curs: {activitat}\n\nHola,\n\n"
            "Has superat el curs «{activitat}». Quan el club emeti el certificat, t'avisarem.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE},
        required=("activitat",),
        when=lambda c: bool(c["passed"]),
    ),
    "resultat-curs-no-apte": EmailText(
        "resultat-curs",
        gettext_lazy("Resultat del curs: no apte"),
        gettext_lazy(
            "Resultat del curs: {activitat}\n\nHola,\n\n"
            "El resultat del curs «{activitat}» és «no apte». El teu instructor en parlarà amb "
            "tu.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE},
        required=("activitat",),
        when=lambda c: not c["passed"],
    ),
    "certificat-emes": EmailText(
        "certificat-emes",
        gettext_lazy("Certificat del curs emès"),
        gettext_lazy(
            "Certificat del curs: {activitat}\n\nHola,\n\n"
            "El club ha emès el teu certificat del curs «{activitat}», amb el número {numero}.\n"
            "El trobaràs a «Les meves activitats», a la plataforma del club.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "numero": Var(
                gettext_lazy("número del certificat"), "2027-0001", lambda c: c["number"]
            ),
        },
        required=("activitat", "numero"),
    ),
    "reforc-confirmat-amb-preu": EmailText(
        "reforc-confirmat",
        gettext_lazy("Classes de reforç confirmades, amb preu"),
        gettext_lazy(
            "Classes de reforç: {activitat}\n\nHola,\n\n"
            "S'han confirmat les teves classes de reforç del curs «{activitat}»:\n\n{classes}\n\n"
            "Preu: {import}. El pots pagar a la plataforma del club.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "classes": _CLASSES,
            "import": Var(gettext_lazy("preu de les classes"), "30,00 €", lambda c: c["amount"]),
        },
        required=("activitat", "classes", "import"),
        when=lambda c: bool(c["amount"]),
    ),
    "reforc-confirmat-sense-cost": EmailText(
        "reforc-confirmat",
        gettext_lazy("Classes de reforç confirmades, sense cost"),
        gettext_lazy(
            "Classes de reforç: {activitat}\n\nHola,\n\n"
            "S'han confirmat les teves classes de reforç del curs «{activitat}»:\n\n{classes}\n\n"
            "No tenen cap cost.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE, "classes": _CLASSES},
        required=("activitat", "classes"),
        when=lambda c: not c["amount"],
    ),
    "confirmacio-inscripcio": EmailText(
        "confirmacio-inscripcio",
        gettext_lazy("Inscripció confirmada"),
        gettext_lazy(
            "Inscripció confirmada: {activitat}\n\nHola,\n\n"
            "La teva inscripció a «{activitat}» és confirmada. Comença el {data}.\n"
            "Trobaràs l'horari i el detall a «Les meves activitats», a la plataforma del "
            "club.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "data": Var(
                gettext_lazy("dia que comença l'activitat"),
                "15/01/2027",
                lambda c: short_date(c["starts_on"]),
            ),
        },
        required=("activitat", "data"),
    ),
    "termini-pagament": EmailText(
        "termini-pagament",
        gettext_lazy("Termini per pagar la inscripció"),
        gettext_lazy(
            "Paga la inscripció: {activitat}\n\nHola,\n\n"
            "Tens una plaça a «{activitat}». Per confirmar-la, paga {import} abans del {termini}; "
            "si no, la plaça passarà a una altra persona.\n"
            "Paga-la aquí: {enllac}\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "import": Var(gettext_lazy("import a pagar"), "45,00 €", lambda c: c["amount"]),
            "termini": Var(
                gettext_lazy("dia i hora límit per pagar"),
                "15/01/2027 10:00",
                lambda c: _date_time(c["due_at"]),
            ),
            "enllac": Var(
                gettext_lazy("enllaç per pagar"),
                "https://cris1954.cat/pagament/",
                lambda c: c["link"],
            ),
        },
        required=("activitat", "import", "termini", "enllac"),
    ),
    "oferta-placa": EmailText(
        "oferta-placa",
        gettext_lazy("Plaça oferta a qui era a la llista d'espera"),
        gettext_lazy(
            "Hi ha una plaça per a tu: {activitat}\n\nHola,\n\n"
            "S'ha alliberat una plaça a «{activitat}» i és per a tu. Si la vols, accepta-la a "
            "«Les meves activitats», a la plataforma del club, abans del {termini}; si no, passarà "
            "a la persona següent de la llista d'espera.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "termini": Var(
                gettext_lazy("dia i hora límit per acceptar-la"),
                "15/01/2027 10:00",
                lambda c: _date_time(c["expires_at"]),
            ),
        },
        required=("activitat", "termini"),
    ),
    "cancellacio-activitat": EmailText(
        "cancellacio-inscripcio",
        gettext_lazy("Activitat cancel·lada pel club"),
        gettext_lazy(
            "Inscripció cancel·lada: {activitat}\n\nHola,\n\n"
            "El club ha cancel·lat «{activitat}».\nMotiu: {motiu}\n"
            "Si ja l'havies pagada, el tresorer et farà la devolució.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE, "motiu": _REASON},
        required=("activitat", "motiu"),
        when=lambda c: bool(c["by_club"]),
    ),
    "cancellacio-inscripcio": EmailText(
        "cancellacio-inscripcio",
        gettext_lazy("Inscripció cancel·lada (no pel club)"),
        gettext_lazy(
            "Inscripció cancel·lada: {activitat}\n\nHola,\n\n"
            "La teva inscripció a «{activitat}» s'ha cancel·lat.\n"
            "Si ja l'havies pagada, el club revisarà la devolució segons les condicions de "
            "l'activitat.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE},
        required=("activitat",),
        when=lambda c: not c["by_club"],
    ),
    "resposta-baixa-acceptada": EmailText(
        "resposta-baixa-activitat",
        gettext_lazy("Sol·licitud de baixa acceptada"),
        gettext_lazy(
            "Baixa acceptada: {activitat}\n\nHola,\n\n"
            "El club ha acceptat la teva baixa de «{activitat}»: la inscripció queda "
            "cancel·lada.\nMotiu: {motiu}\n"
            "Si ja l'havies pagada, el tresorer revisarà la devolució.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE, "motiu": _REASON},
        required=("activitat", "motiu"),
        when=lambda c: bool(c["accepted"]),
    ),
    "resposta-baixa-no-acceptada": EmailText(
        "resposta-baixa-activitat",
        gettext_lazy("Sol·licitud de baixa no acceptada"),
        gettext_lazy(
            "Baixa no acceptada: {activitat}\n\nHola,\n\n"
            "El club no ha acceptat la teva baixa de «{activitat}»: la inscripció continua.\n"
            "Motiu: {motiu}\n"
            "Si vols parlar-ne, respon aquest correu.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE, "motiu": _REASON},
        required=("activitat", "motiu"),
        when=lambda c: not c["accepted"],
    ),
    "canvi-programa": EmailText(
        "canvi-programa",
        gettext_lazy("Canvi de dia, hora o lloc d'una sessió"),
        gettext_lazy(
            "Canvi a «{activitat}»\n\nHola,\n\n"
            "Ha canviat la sessió de «{activitat}»: ara és el {data} a les {hora}, {lloc}.\n"
            "Trobaràs l'horari al dia a «Les meves activitats», a la plataforma del club.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "data": _DAY,
            "hora": Var(gettext_lazy("hora"), "10:00", lambda c: c["time"]),
            "lloc": Var(gettext_lazy("lloc"), "Port (exemple)", lambda c: c["place"]),
        },
        required=("activitat", "data", "hora", "lloc"),
        when=lambda c: c.get("cancelled") is False,
    ),
    # RN-M02-18, L-M02-04: el mateix correu quan el canvi és de tota l'activitat.
    "canvi-programa-activitat": EmailText(
        "canvi-programa",
        gettext_lazy("Canvi de dates, lloc, punt de trobada o programa d'una activitat"),
        gettext_lazy(
            "Canvi a «{activitat}»\n\nHola,\n\n"
            "Hi ha canvis a «{activitat}». Ara queda així:\n{dates_i_lloc}\n"
            "Trobaràs el programa al dia a la fitxa de l'activitat, a «Cursos i sortides» de la "
            "web del club.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "activitat": _TITLE,
            "dates_i_lloc": Var(
                gettext_lazy("dates, lloc i punt de trobada"),
                "Dia: 15/01/2027\nLloc: Port (exemple)\nPunt de trobada: Moll (exemple)\n",
                _dates_and_place,
            ),
        },
        required=("activitat", "dates_i_lloc"),
        when=lambda c: "starts_on" in c,
    ),
    "canvi-programa-cancellada": EmailText(
        "canvi-programa",
        gettext_lazy("Sessió cancel·lada"),
        gettext_lazy(
            "Canvi a «{activitat}»\n\nHola,\n\n"
            "S'ha cancel·lat la sessió del {data} de «{activitat}».\n"
            "Trobaràs l'horari al dia a «Les meves activitats», a la plataforma del club.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {"activitat": _TITLE, "data": _DAY},
        required=("activitat", "data"),
        when=lambda c: bool(c.get("cancelled")),
    ),
    # AC15: l'assumpte i el missatge els escriu l'organitzador; aquí només hi ha el que els envolta.
    "missatge-activitat": EmailText(
        "missatge-activitat",
        gettext_lazy("Missatge de l'organització als inscrits"),
        gettext_lazy(
            "{assumpte}\n\nMissatge sobre «{activitat}»:\n\n{missatge}\n\n"
            "— {remitent}, de part del club"
        ),
        {
            "assumpte": Var(
                gettext_lazy("assumpte que escriu l'organitzador"),
                "Canvi del punt de trobada",
                lambda c: c["subject"],
            ),
            "activitat": _TITLE,
            "missatge": Var(
                gettext_lazy("text que escriu l'organitzador"),
                "Ens trobem mitja hora abans.",
                lambda c: c["body"],
            ),
            "remitent": Var(
                gettext_lazy("nom de qui l'envia"), "Pau Exemple", lambda c: c["sender"]
            ),
        },
        required=("assumpte", "activitat", "missatge", "remitent"),
    ),
}
EMAILS = {f"{AREA}.{name}": entry for name, entry in _EMAILS.items()}

# ENC-172: davant del text de «Classes» i d'«El dia», el servidor hi posa quantes en van i la data.
_COURSE = gettext_lazy("«Com va»: un curs")
_ACTIVITY = gettext_lazy("«Com va»: una activitat")
_PLACE = gettext_lazy("Hi tens plaça.")
_PAYMENT = gettext_lazy("La plaça és definitiva quan es confirma el pagament.")
_HELP = {
    "curs-inscripcio": HelpText(_COURSE, gettext_lazy("Inscripció"), _PLACE),
    "curs-pagament": HelpText(_COURSE, gettext_lazy("Pagament"), _PAYMENT),
    "curs-classes": HelpText(
        _COURSE, gettext_lazy("Classes"), gettext_lazy("L'horari és a «Les meves activitats».")
    ),
    "curs-avaluacio": HelpText(
        _COURSE,
        gettext_lazy("Avaluació"),
        gettext_lazy("L'instructor posa el resultat i t'avisem per correu."),
    ),
    "curs-homologacio": HelpText(
        _COURSE, gettext_lazy("Homologació"), gettext_lazy("El club l'envia a la federació.")
    ),
    "curs-titulacio": HelpText(
        _COURSE, gettext_lazy("Titulació"), gettext_lazy("La veuràs a «Les meves titulacions».")
    ),
    "activitat-inscripcio": HelpText(_ACTIVITY, gettext_lazy("Inscripció"), _PLACE),
    "activitat-pagament": HelpText(_ACTIVITY, gettext_lazy("Pagament"), _PAYMENT),
    "activitat-material": HelpText(
        _ACTIVITY,
        gettext_lazy("Material"),
        gettext_lazy("El que t'han de deixar és a «Les meves activitats»."),
    ),
    "activitat-dia": HelpText(
        _ACTIVITY, gettext_lazy("El dia"), gettext_lazy("El lloc és a «Les meves activitats».")
    ),
    "activitat-feta": HelpText(
        _ACTIVITY, gettext_lazy("Feta"), gettext_lazy("El club la tanca quan s'ha acabat.")
    ),
}
HELP = {f"{AREA}.recorregut-{name}": entry for name, entry in _HELP.items()}
