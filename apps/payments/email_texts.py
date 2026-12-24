"""Textos editables dels correus de pagaments (ENC-018 c; P-383 B, decisió 130; T-M00-08,
`apps/core/texts.py`).

Els que el 05a i el 05b envien al soci o al pagador, i els avisos a la tresoreria, que només porten
referències internes i cap dada personal. El text no pot treure cap variable obligatòria: l'enllaç,
l'import, la referència i totes les dades de l'avís previ de la domiciliació i dels mandats, que
demanen la llei i el banc. El compte surt només emmascarat; mai l'IBAN sencer (RN-M05a-06).
L'avís que ha canviat un mètode de pagament és de la configuració, de la base comuna, i es queda al
codi.

Els textos per defecte són els que ja hi havia, PROVISIONALS [A validar: junta i tresorer]. Els
paràgrafs que canviaven segons el cas són textos diferents (`when`). Els ajustos buits els crea
`payments/0035` a `payments/0042`.
"""

from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core.texts import EmailText, Var, short_date

AREA = "texts-payments"
_SITE = "https://cris1954.cat"


def _alternative(context) -> str:
    """Per què s'ofereix una altra manera de pagar (`returns.send_alternative`)."""
    if context["unusable"]:
        return "unusable"
    if context["saved_card"]:
        return "card"
    return "mandate" if context["mandate_link"] else "returned"


def _attempt_and_event(context) -> str:
    """Una línia per a cada referència interna que hi ha: un avís pot no tenir-ne cap."""
    lines = []
    if context["attempt_id"]:
        lines.append(_("Intent de pagament: %(id)s") % {"id": context["attempt_id"]})
    if context["event_id"]:
        lines.append(_("Notificació del proveïdor: %(id)s") % {"id": context["event_id"]})
    return "".join(f"{line}\n" for line in lines)


def _remittances(context) -> str:
    return "\n".join(
        _("- Remesa %(period)s, cobrament el %(date)s")
        % {"period": item["period"], "date": short_date(item["collection_date"])}
        for item in context["remittances"]
    )


def _fee_and_charge(context) -> str:
    if context["fee_id"]:
        return _("quota %(fee)s, càrrec %(charge)s") % {
            "fee": context["fee_id"],
            "charge": context["charge_id"],
        }
    return _("càrrec %(charge)s") % {"charge": context["charge_id"]}


def _member_notice(context) -> str:
    """Si el soci ja ho sap; res si l'avís no era per a ell."""
    if context["erased"]:
        line = _("Dades esborrades (RGPD): no s'avisa el soci.")
    elif context["no_email"]:
        line = _("El soci no té cap adreça de correu: cal avisar-lo d'una altra manera.")
    elif context["member_told"]:
        line = _("El soci ha rebut el correu per pagar-la d'una altra manera.")
    else:
        return ""
    return f"{line}\n"


def _refund_way(context) -> str:
    if context["provider"]:
        return _("Els diners tornen per on vas pagar i poden trigar uns dies.")
    return _("El tresorer et fa arribar els diners des del compte del club.")


def _refund_receipt(context) -> str:
    """Res, si el pagament no té rebut."""
    if not context["number"]:
        return ""
    if context["total"]:
        line = _("El rebut %(number)s queda anul·lat.") % context
    else:
        line = _("La devolució queda anotada al rebut %(number)s.") % context
    return f"{line}\n"


_CONCEPT = Var(gettext_lazy("concepte"), "Quota de soci (exemple)", lambda c: c["concept"])
_AMOUNT = Var(gettext_lazy("import"), "55,00 €", lambda c: c["amount"])
_PAY = Var(gettext_lazy("enllaç per pagar"), f"{_SITE}/socis/pagaments/1/", lambda c: c["link"])


def _choose_link(context) -> str:
    """A qui encara no té compte, l'enllaç l'hi fa crear primer (P-198 B): cal dir-l'hi."""
    if "activation_hours" not in context:
        return context["link"]
    return (
        context["link"]
        + "\n\n"
        + _(
            "Encara no tens compte a la plataforma: aquest enllaç te'l fa crear primer i, quan hi "
            "entris, podràs triar. Només serveix una vegada i caduca d'aquí a %(hours)s hores."
        )
        % {"hours": context["activation_hours"]}
    )


_CHOOSE = Var(
    gettext_lazy("enllaç per triar com es paga la quota"),
    f"{_SITE}/socis/pagaments/metode/",
    _choose_link,
)
_REFERENCE = Var(gettext_lazy("referència del mandat"), "CRIS000000M01", lambda c: c["reference"])
_CREDITOR = Var(
    gettext_lazy("identificador de creditor del club"), "ES00ZZZ (exemple)", lambda c: c["creditor"]
)
_ACCOUNT = Var(
    gettext_lazy("compte, només amb les quatre últimes xifres"),
    "ES … 0000",
    lambda c: c["masked_iban"],
)
_MANDATE = Var(
    gettext_lazy("enllaç a la pantalla del mandat"),
    f"{_SITE}/socis/pagaments/mandat/",
    lambda c: c["link"],
)
_COLLECTED_ON = Var(
    gettext_lazy("dia del cobrament"), "15/01/2027", lambda c: short_date(c["collection_date"])
)
_REASON = Var(gettext_lazy("motiu"), "Motiu inventat.", lambda c: c["reason"])


def _email(template, label, default, variables, when=None):
    """Aquí totes les variables són obligatòries: cada una és una dada que el correu ha de dir."""
    return EmailText(template, label, default, variables, when=when, required=tuple(variables))


_RETURNED = {"concepte": _CONCEPT, "import": _AMOUNT, "enllac": _PAY}
# Una quota que la targeta guardada no ha cobrat, per a la tresoreria: tres casos, un sol text.
_SAVED_CARD = {
    "concepte": _CONCEPT,
    "referencia": Var(
        gettext_lazy("números interns de la quota i del càrrec"),
        "quota 1, càrrec 1",
        _fee_and_charge,
    ),
    "motiu": _REASON,
    "avis_soci": Var(
        gettext_lazy("si el soci ja està avisat (una línia, o res)"),
        "El soci ha rebut el correu per pagar-la d'una altra manera.\n",
        _member_notice,
    ),
}

_EMAILS = {
    # --- Avís previ i mandats (RN-M05b-11, CA-M05a-04, RN-M05a-08): les dades són obligades ---
    "avis-previ-remesa": _email(
        "avis-previ-remesa",
        gettext_lazy("Avís abans de cobrar la quota domiciliada"),
        gettext_lazy(
            "Avís de cobrament de la quota el {data}\n\nHola,\n\n"
            "El C.R.I.S. cobrarà per domiciliació el rebut següent el {data}:\n\n"
            "Concepte: {concepte}\nImport: {import}\nReferència del mandat: {referencia}\n"
            "Identificador de creditor: {creditor}\nCompte: {compte}\n\n"
            "No cal que facis res. Si alguna dada no és correcta, respon aquest correu abans de "
            "la data del cobrament."
        ),
        {
            "data": _COLLECTED_ON,
            "concepte": _CONCEPT,
            "import": _AMOUNT,
            "referencia": _REFERENCE,
            "creditor": _CREDITOR,
            "compte": _ACCOUNT,
        },
    ),
    "avis-previ-targeta": _email(
        "avis-previ-targeta",
        gettext_lazy("Avís abans de cobrar la quota amb la targeta guardada"),
        gettext_lazy(
            "El {data} cobrarem la quota amb la teva targeta\n\nHola,\n\n"
            "El C.R.I.S. cobrarà la quota amb la targeta que tens guardada:\n\n"
            "Concepte: {concepte}\nImport: {import}\nDia: {data}\n"
            "Targeta: acabada en {targeta}\n\n"
            "No cal que facis res. Si vols canviar de targeta o pagar la quota d'una altra "
            "manera, fes-ho abans d'aquest dia:\n\n{enllac}\n\n"
            "Si alguna dada no és correcta, respon aquest correu."
        ),
        {
            "data": _COLLECTED_ON,
            "concepte": _CONCEPT,
            "import": _AMOUNT,
            "targeta": Var(
                gettext_lazy("quatre últimes xifres de la targeta"), "0000", lambda c: c["last4"]
            ),
            "enllac": _CHOOSE,
        },
    ),
    "mandat-signat": _email(
        "mandat-signat",
        gettext_lazy("Mandat de domiciliació signat"),
        gettext_lazy(
            "Mandat de domiciliació signat: {referencia}\n\nHola,\n\n"
            "Has signat el mandat de domiciliació SEPA de la quota de soci del C.R.I.S. el "
            "{data}.\n\n"
            "Referència del mandat: {referencia}\nIdentificador de creditor: {creditor}\n"
            "Compte: {compte}\nTipus: recurrent (la quota de cada any)\n\n"
            "Rebràs un avís abans de cada càrrec. Pots revocar el mandat quan vulguis des de la "
            "plataforma:\n\n{enllac}\n\n"
            "Si no has signat aquest mandat, respon aquest correu."
        ),
        {
            "data": Var(
                gettext_lazy("dia de la signatura"),
                "15/01/2027",
                lambda c: short_date(c["signed_on"]),
            ),
            "referencia": _REFERENCE,
            "creditor": _CREDITOR,
            "compte": _ACCOUNT,
            "enllac": _MANDATE,
        },
    ),
    "mandat-revocat": _email(
        "mandat-revocat",
        gettext_lazy("Mandat de domiciliació revocat"),
        gettext_lazy(
            "Mandat de domiciliació {referencia} revocat\n\nHola,\n\n"
            # També quan el revoca la tresoreria a petició escrita (P-1225).
            "El teu mandat de domiciliació {referencia} (compte {compte}) ha quedat revocat. No "
            "el farem servir per cobrar cap quota més.\n\n"
            "A partir d'ara pagaràs cada quota amb targeta, Bizum o transferència quan es "
            "generi. Si vols tornar a domiciliar-la, pots signar un mandat nou a la "
            "plataforma.\n\n"
            "Si no ho has fet ni ho has demanat, respon aquest correu."
        ),
        {"referencia": _REFERENCE, "compte": _ACCOUNT},
    ),
    "mandat-caducat": _email(
        "mandat-caducat",
        gettext_lazy("Mandat de domiciliació caducat"),
        gettext_lazy(
            "El mandat de domiciliació {referencia} ha caducat\n\nHola,\n\n"
            "El mandat de domiciliació {referencia} (compte {compte}) ha caducat perquè fa "
            "{mesos} mesos que no s'hi ha cobrat cap quota. Ja no el farem servir.\n\n"
            "Si vols continuar pagant la quota per domiciliació, signa'n un de nou a la "
            "plataforma:\n\n{enllac}\n\n"
            "Si no, pots pagar la quota amb targeta, Bizum o transferència quan arribi."
        ),
        {
            "referencia": _REFERENCE,
            "compte": _ACCOUNT,
            "mesos": Var(gettext_lazy("mesos sense cobrar"), "36", lambda c: c["months"]),
            "enllac": _MANDATE,
        },
    ),
    # --- Campanya de mandats (RN-M05a-14) ---
    "campanya-mandats-invitacio": _email(
        "campanya-mandats-invitacio",
        gettext_lazy("Campanya: invitació a triar com es paga la quota"),
        gettext_lazy(
            "Com vols pagar la quota del C.R.I.S.?\n\nHola,\n\n{text}\n\n"
            "Tria com vols pagar la quota a la plataforma:\n\n{enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {
            "text": Var(
                gettext_lazy("text de la invitació que ha publicat la junta"),
                "Aquí hi va el text de la invitació (exemple).",
                lambda c: c["text"],
            ),
            "enllac": _CHOOSE,
        },
    ),
    "campanya-mandats-recordatori": _email(
        "campanya-mandats-recordatori",
        gettext_lazy("Campanya: recordatori"),
        gettext_lazy(
            "Recordatori: tria com vols pagar la quota\n\nHola,\n\n"
            "Encara no ens has dit com vols pagar la quota de soci. Pots triar domiciliació "
            "bancària o pagar-la cada vegada amb targeta, Bizum o transferència.\n\n{enllac}\n\n"
            "Si no tries res, quan es generi la quota la podràs pagar amb targeta, Bizum o "
            "transferència.\n\nSi ja has triat, no cal que facis res."
        ),
        {"enllac": _CHOOSE},
    ),
    "campanya-mandats-darrer-recordatori": _email(
        "campanya-mandats-darrer-recordatori",
        gettext_lazy("Campanya: darrer recordatori"),
        gettext_lazy(
            "Darrer recordatori: tria com vols pagar la quota\n\nHola,\n\n"
            "El club ja ha fixat la remesa de quotes domiciliades, que es cobrarà el {data}. "
            "Encara no ens has dit com vols pagar la quota de soci.\n\n{enllac}\n\n"
            "Aquesta remesa ja no et pot incloure: si tens una quota pendent, la podràs pagar "
            "amb targeta, Bizum o transferència. Si tries la domiciliació ara, la farem servir "
            "per a les quotes següents.\n\n"
            "Aquest és el darrer recordatori. Si ja has triat, no cal que facis res."
        ),
        {"data": _COLLECTED_ON, "enllac": _CHOOSE},
    ),
    # --- Pagaments ---
    "pagament-confirmat": _email(
        "pagament-confirmat",
        gettext_lazy("Pagament confirmat, amb el rebut"),
        gettext_lazy(
            "Pagament confirmat: rebut {rebut}\n\nHola,\n\n"
            "Hem rebut el pagament de {import} per «{concepte}». Gràcies!\n\n"
            "El número del rebut és {rebut}. El pots veure i desar com a PDF a la "
            "plataforma:\n\n{enllac}\n\n"
            "Si no reconeixes aquest pagament, respon aquest correu."
        ),
        {
            "rebut": Var(gettext_lazy("número del rebut"), "R-2027-000001", lambda c: c["number"]),
            "import": _AMOUNT,
            "concepte": _CONCEPT,
            "enllac": Var(
                gettext_lazy("enllaç al rebut"),
                f"{_SITE}/socis/pagaments/1/rebut/",
                lambda c: c["link"],
            ),
        },
    ),
    "devolucio-feta": _email(
        "devolucio-feta",
        gettext_lazy("Devolució feta, al pagador"),
        gettext_lazy(
            "T'hem tornat {import}\n\nHola,\n\n"
            "El club t'ha tornat {import} del pagament de «{concepte}».\n\n"
            "{via}\n{rebut}\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {
            "import": _AMOUNT,
            "concepte": _CONCEPT,
            "via": Var(
                gettext_lazy("com arriben els diners"),
                "Els diners tornen per on vas pagar i poden trigar uns dies.",
                _refund_way,
            ),
            "rebut": Var(
                gettext_lazy("què passa amb el rebut (una línia, o res)"),
                "La devolució queda anotada al rebut R-2027-000001.\n",
                _refund_receipt,
            ),
        },
    ),
    "recordatori-transferencia": _email(
        "recordatori-transferencia",
        gettext_lazy("Transferència que no ha arribat"),
        gettext_lazy(
            "No ens ha arribat la transferència: {concepte}\n\nHola,\n\n"
            "No ens ha arribat la transferència de «{concepte}» ({import}) amb la referència "
            "{referencia}. Encara està pendent de pagament.\n\n"
            "Si ja l'has feta, no cal que facis res: quan arribi, la veurem. Si no, pots "
            "pagar-lo amb targeta, Bizum o transferència des d'aquest enllaç:\n{enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {
            "concepte": _CONCEPT,
            "import": _AMOUNT,
            "referencia": Var(
                gettext_lazy("referència de la transferència"),
                "CRIS-000000",
                lambda c: c["reference"],
            ),
            "enllac": _PAY,
        },
    ),
    # P-M05b-F i T-M05b-15b: una altra manera de pagar. Cap codi del banc.
    "alternativa-rebut-retornat": _email(
        "alternativa-pagament",
        gettext_lazy("Rebut domiciliat que el banc ha retornat"),
        gettext_lazy(
            "No s'ha pogut cobrar: {concepte}\n\nHola,\n\n"
            "El banc ha retornat el rebut domiciliat de «{concepte}» ({import}). No el tornarem "
            "a passar pel banc.\n\n"
            "Pots pagar-lo amb targeta, Bizum o transferència des d'aquest enllaç:\n{enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        _RETURNED,
        when=lambda c: _alternative(c) == "returned",
    ),
    "alternativa-mandat-nou": _email(
        "alternativa-pagament",
        gettext_lazy("Rebut domiciliat retornat: cal un mandat nou"),
        gettext_lazy(
            "No s'ha pogut cobrar: {concepte}\n\nHola,\n\n"
            "El banc ha retornat el rebut domiciliat de «{concepte}» ({import}). No el tornarem "
            "a passar pel banc.\n\n"
            "Pots pagar-lo amb targeta, Bizum o transferència des d'aquest enllaç:\n{enllac}\n\n"
            "El banc ens diu que el compte de la domiciliació ja no es pot fer servir. Si vols "
            "continuar domiciliant les quotes, signa un mandat nou amb un altre "
            "compte:\n{enllac_mandat}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {
            **_RETURNED,
            "enllac_mandat": _MANDATE._replace(
                label=gettext_lazy("enllaç per signar un mandat nou"),
                get=lambda c: c["mandate_link"],
            ),
        },
        when=lambda c: _alternative(c) == "mandate",
    ),
    "alternativa-targeta-no-cobrada": _email(
        "alternativa-pagament",
        gettext_lazy("Targeta guardada que no s'ha pogut cobrar"),
        gettext_lazy(
            "No s'ha pogut cobrar: {concepte}\n\nHola,\n\n"
            "No hem pogut cobrar «{concepte}» ({import}) amb la teva targeta guardada.\n\n"
            "Pots pagar-lo amb targeta, Bizum o transferència des d'aquest enllaç:\n{enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        _RETURNED,
        when=lambda c: _alternative(c) == "card",
    ),
    "alternativa-targeta-inservible": _email(
        "alternativa-pagament",
        gettext_lazy("Targeta guardada que ja no es pot fer servir"),
        gettext_lazy(
            "La teva targeta guardada ja no es pot fer servir: {concepte}\n\nHola,\n\n"
            "La teva targeta guardada ja no es pot fer servir per pagar «{concepte}» "
            "({import}).\n\n"
            "Pots pagar-lo amb targeta, Bizum o transferència des d'aquest enllaç:\n{enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        _RETURNED,
        when=lambda c: _alternative(c) == "unusable",
    ),
    # RN-M05b-04 (P-1267 A i MAN-64, decisió 133): el tresorer ha tancat la revisió i el càrrec
    # encara s'ha de pagar.
    "torna-a-pagar": _email(
        "torna-a-pagar",
        gettext_lazy("Ja pots tornar a pagar: no s'ha cobrat"),
        gettext_lazy(
            "Ja pots tornar a pagar: {concepte}\n\nHola,\n\n"
            "Hem revisat el pagament de «{concepte}» i no s'ha cobrat.\n\n"
            "Pots pagar {import} amb targeta, Bizum o transferència des d'aquest "
            "enllaç:\n{enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        _RETURNED,
        when=lambda c: not c["other_amount"],
    ),
    "torna-a-pagar-altre-import": _email(
        "torna-a-pagar",
        gettext_lazy("Ja pots tornar a pagar: s'havia cobrat un import diferent"),
        gettext_lazy(
            "Ja pots tornar a pagar: {concepte}\n\nHola,\n\n"
            "El pagament de «{concepte}» va arribar amb un import diferent del que tocava. El "
            "tresorer ja l'ha revisat.\n\n"
            "Pots pagar l'import correcte, {import}, amb targeta, Bizum o transferència des "
            "d'aquest enllaç:\n{enllac}\n\n"
            "Si no saps què se n'ha fet, dels diners que ja havies pagat, respon aquest correu."
        ),
        _RETURNED,
        when=lambda c: c["other_amount"],
    ),
    # --- Avisos a la tresoreria: només referències internes, cap dada personal ---
    "avis-pagament-revisar": _email(
        "avis-pagament-revisar",
        gettext_lazy("Avís a la tresoreria: un pagament a revisar"),
        gettext_lazy(
            "Un pagament ha quedat a revisar\n\nHola,\n\n"
            "Un pagament ha quedat «a revisar» i no s'ha donat per pagat.\n\n"
            "Motiu: {motiu}\n{referencies}\n"
            "Revisa'l a la plataforma abans de fer cap devolució.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "motiu": _REASON,
            "referencies": Var(
                gettext_lazy("intent i notificació, una línia per a cada un que hi hagi"),
                "Intent de pagament: 1\nNotificació del proveïdor: 1\n",
                _attempt_and_event,
            ),
        },
    ),
    "quota-targeta-no-cobrada": _email(
        "quota-targeta-revisar",
        gettext_lazy("Avís a la tresoreria: quota no cobrada amb la targeta guardada"),
        gettext_lazy(
            "Quota no cobrada amb la targeta guardada\n\nHola,\n\n"
            "La quota «{concepte}» ({referencia}) no s'ha cobrat amb la targeta guardada i "
            "continua pendent.\n\n"
            "Motiu: {motiu}\n{avis_soci}\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        _SAVED_CARD,
        when=lambda c: not c["reviewed"] and not c["maybe_charged"],
    ),
    "quota-targeta-revisar": _email(
        "quota-targeta-revisar",
        gettext_lazy("Avís a la tresoreria: quota amb la targeta guardada per revisar"),
        gettext_lazy(
            "Una quota amb la targeta guardada per revisar\n\nHola,\n\n"
            "La quota «{concepte}» ({referencia}) no s'ha cobrat amb la targeta guardada i "
            "continua pendent.\n\n"
            "Motiu: {motiu}\n{avis_soci}\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        _SAVED_CARD,
        when=lambda c: c["reviewed"] and not c["maybe_charged"],
    ),
    "quota-targeta-comprovar": _email(
        "quota-targeta-revisar",
        gettext_lazy("Avís a la tresoreria: quota que potser s'ha cobrat amb la targeta"),
        gettext_lazy(
            "Una quota amb la targeta guardada per revisar\n\nHola,\n\n"
            "La quota «{concepte}» ({referencia}): pot ser que s'hagi cobrat amb la targeta "
            "guardada; comprova-ho al proveïdor abans de demanar res al soci.\n\n"
            "Motiu: {motiu}\n{avis_soci}\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        _SAVED_CARD,
        when=lambda c: bool(c["maybe_charged"]),
    ),
    "avis-mandat-revocat-remesa": _email(
        "avis-mandat-revocat-remesa",
        gettext_lazy("Avís a la tresoreria: mandat revocat amb un rebut ja al banc"),
        gettext_lazy(
            "Mandat {referencia} revocat amb un rebut ja al banc\n\nHola,\n\n"
            "S'ha revocat el mandat de domiciliació {referencia}, però té un rebut en una "
            "remesa que ja pot ser al banc:\n\n{remeses}\n\n"
            "El banc presentarà el rebut igualment. Mira si encara el pots retirar al banc o si "
            "caldrà tornar l'import al soci quan es cobri.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "referencia": _REFERENCE,
            "remeses": Var(
                gettext_lazy("remesa i dia del cobrament, una per línia"),
                "- Remesa 2027-01, cobrament el 15/01/2027",
                _remittances,
            ),
        },
    ),
    "avis-liquidacio-rebutjada": _email(
        "avis-liquidacio-rebutjada",
        gettext_lazy("Avís a la tresoreria: liquidació del proveïdor que no quadra"),
        gettext_lazy(
            "Una liquidació del proveïdor no quadra\n\nHola,\n\n"
            "Una liquidació del proveïdor de pagaments no quadra i no s'ha apuntat a la "
            "tresoreria.\n\n"
            "Proveïdor: {proveidor}\nLiquidació: {liquidacio}\nMotiu: {motiu}\n\n"
            "Revisa-la amb el proveïdor. Mentre no arribi una liquidació correcta, el trànsit "
            "del proveïdor no es buida.\n\n"
            "Aquest correu només és un avís de la plataforma del club."
        ),
        {
            "proveidor": Var(gettext_lazy("proveïdor"), "exemple", lambda c: c["provider"]),
            "liquidacio": Var(
                gettext_lazy("número de la liquidació"), "LIQ-1", lambda c: c["external_id"]
            ),
            "motiu": _REASON._replace(get=lambda c: " ".join(str(e) for e in c["errors"])),
        },
    ),
}
EMAILS = {f"{AREA}.{name}": entry for name, entry in _EMAILS.items()}
