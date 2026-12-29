"""Textos editables sense tocar el codi (T-M00-08; decisió 085, S-1 i S-3).

Cada correu editable és un ajust de text d'una àrea de textos (peça comuna d'ajustos, 055). Cada
àrea és un apartat d'ajustos, `settings.section.<àrea>` amb «Cons.» o «Sí» (T-M00-08d). Les
versions, l'historial amb el valor anterior, la nota, el permís i el registre d'activitat són els
de `business_settings.change`. Aquí hi ha els textos de l'àrea de socis (`texts-members`) i el que
és propi de tots els textos. Un altre mòdul té la seva àrea (`texts-<mòdul>`, ENC-018): registra els
seus correus al seu `ready` amb `register_emails` i en crea els ajustos amb una migració seva; el
nucli no n'importa cap.

- El text per defecte és al codi, traduïble. Un ajust buit (el valor inicial) vol dir «text per
  defecte»; desar-lo buit hi torna.
- Format: la primera línia és l'assumpte i la resta, el cos. Text pla: el correu editat no té
  part HTML i el text no pot portar etiquetes.
- Seguretat: el text mai no es tracta com una plantilla de Django. Només s'hi substitueixen, en
  una sola passada, les variables `{nom}` de la llista del correu; qualsevol altra clau `{` `}`
  es rebutja en desar-lo.
- Un correu amb variants (p. ex. abans i després del venciment) té un text per variant; `when`
  tria la variant a partir del context.
- Textos d'ajuda de les pantalles (T-M00-08e): la resposta d'un plafó «Ajuda». Text pla d'un sol
  bloc, sense assumpte ni variables; la pregunta és al codi. Les plantilles el llegeixen amb
  `{% text_ajuda %}` (`templatetags/textos.py`). El text de cada etapa de «Com va» (ENC-172) és
  igual: la pregunta és el nom de l'etapa.
"""

import logging
import re
from collections import namedtuple
from dataclasses import dataclass, field
from functools import partial

from django.conf import settings
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import dateformat, translation
from django.utils.functional import lazy
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from .models import Setting

# L'àrea dels textos d'aquest fitxer (T-M00-08d); les dels altres mòduls, amb `register_emails`.
SECTION = "texts-members"
SUBJECT_MAX = 200
logger = logging.getLogger(__name__)

# `get` treu el valor del context del correu; `sample` és la dada inventada de la vista prèvia.
Var = namedtuple("Var", "label sample get")


@dataclass(frozen=True)
class EmailText:
    template: str
    label: str
    default: str
    vars: dict = field(default_factory=dict)
    when: object = None
    # Variables sense les quals el correu ja no té sentit (097, CA-M00-08.2).
    required: tuple = ()


def short_date(value) -> str:
    return dateformat.format(value, "d/m/Y")


_AMOUNT = Var(gettext_lazy("import de la quota"), "55,00 €", lambda c: c["amount"])
_DUE_ON = Var(gettext_lazy("data de venciment"), "15/12/2026", lambda c: short_date(c["due_on"]))
_JOIN = Var(
    gettext_lazy("enllaç a «Fer-se soci»"),
    "https://cris1954.cat/fer-se-soci/",
    lambda c: c["join_url"],
)


def _downgrade(context) -> str:
    """Estat del pas a simpatitzant per triar la variant; qualsevol altre valor fa servir el
    text general (com l'antic `{% else %}`)."""
    state = context.get("downgrade")
    return state if state in ("accepted", "pending") else ""


# El paràgraf del pas a simpatitzant és l'única diferència entre les tres variants.
_RENEWAL = gettext_lazy(
    "La teva quota del C.R.I.S. es renova d'aquí a poc\n\nHola,\n\n"
    "La teva quota de soci de ple dret es renova el {data}.\n\n"
    "%(downgrade)s\n\n"
    "Si tens cap dubte, respon aquest correu."
)

EMAILS = {
    # T-M01-17: text aprovat (085, S-1/S-3). No diu res de les quotes
    # pendents (RN-M01-20, P-50) ni del compte personal (Q-31).
    f"{SECTION}.baixa-efectiva": EmailText(
        "baixa-efectiva",
        gettext_lazy("Correu de baixa efectiva"),
        gettext_lazy(
            "La teva baixa al C.R.I.S. és efectiva\n\nHola,\n\n"
            "La teva baixa com a soci és efectiva des del {data}.\n\n"
            "El teu número de soci queda reservat: si algun dia tornes, el recuperaràs.\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {
            "data": Var(
                gettext_lazy("data de la baixa"),
                "31/12/2026",
                lambda c: short_date(c["effective_on"]),
            )
        },
        required=("data",),
    ),
    # T-M01-18 (Q-061 de la 072): text aprovat (085, S-1/S-3), també el de
    # la quota vençuda. Sense cap dada personal: només l'import i el venciment.
    f"{SECTION}.recordatori-quota": EmailText(
        "recordatori-quota",
        gettext_lazy("Recordatori de quota abans del venciment"),
        gettext_lazy(
            "Recordatori: la teva quota del C.R.I.S.\n\nHola,\n\n"
            "La teva quota de soci de {import} venç el {data}.\n\n"
            "Si ja l'has pagada, no cal que facis res.\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {"import": _AMOUNT, "data": _DUE_ON},
        required=("import", "data"),
        when=lambda c: not c.get("overdue"),
    ),
    f"{SECTION}.recordatori-quota-vencuda": EmailText(
        "recordatori-quota",
        gettext_lazy("Recordatori de quota vençuda (impagada)"),
        gettext_lazy(
            "Tens una quota del C.R.I.S. pendent de pagar\n\nHola,\n\n"
            "La teva quota de soci de {import} va vèncer el {data} i encara no consta com a "
            "pagada.\n\n"
            "Si ja l'has pagada, no cal que facis res.\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {"import": _AMOUNT, "data": _DUE_ON},
        required=("import", "data"),
        when=lambda c: bool(c.get("overdue")),
    ),
    # Avís de renovació (073, T-M01-43): un text per a cada estat del pas a simpatitzant.
    # Text aprovat (085, S-1/S-3; 073, punt 6; 085, T-6). Sense cap
    # import ni cap dada personal: només la data de renovació.
    **{
        f"{SECTION}.avis-renovacio{suffix}": EmailText(
            "avis-renovacio",
            label,
            lazy(lambda p: str(_RENEWAL) % {"downgrade": p}, str)(paragraph),
            {
                "data": Var(
                    gettext_lazy("data de renovació"),
                    "15/01/2027",
                    lambda c: short_date(c["renews_on"]),
                )
            },
            when=lambda c, state=state: _downgrade(c) == state,
            required=("data",),
        )
        for suffix, state, label, paragraph in (
            (
                "",
                "",
                gettext_lazy("Avís de renovació"),
                gettext_lazy(
                    "Si vols passar a simpatitzant en aquesta renovació, demana-ho a «Canvi de "
                    "tipus», al teu perfil, abans del cobrament de la nova quota. El canvi no "
                    "comporta cap devolució de la quota del període actual."
                ),
            ),
            (
                "-pas-acceptat",
                "accepted",
                gettext_lazy("Avís de renovació amb el pas a simpatitzant acceptat"),
                gettext_lazy(
                    "Tens acceptat el pas a simpatitzant: en aquesta renovació passaràs a "
                    "simpatitzant i la quota nova serà la d'aquest tipus."
                ),
            ),
            (
                "-pas-pendent",
                "pending",
                gettext_lazy("Avís de renovació amb el pas a simpatitzant pendent"),
                gettext_lazy(
                    "Tens una sol·licitud de pas a simpatitzant pendent: la secretaria la "
                    "revisarà i, si l'accepta, passaràs a simpatitzant en aquesta renovació."
                ),
            ),
        )
    },
    # T-M01-13: text aprovat (085, S-1/S-3). Cap dada de la persona: el
    # text és el mateix tant si el document ja existia com si no (CA-M01-02).
    f"{SECTION}.rebut-sollicitud-alta": EmailText(
        "rebut-sollicitud-alta",
        gettext_lazy("Rebut de la sol·licitud d'alta"),
        gettext_lazy(
            "Hem rebut la teva sol·licitud d'alta al C.R.I.S.\n\nHola,\n\n"
            "Hem rebut una sol·licitud d'alta com a soci del C.R.I.S. amb aquesta adreça de "
            "correu.\n\n"
            "Aquest correu només confirma que l'hem rebuda: encara no és una alta aprovada. "
            "L'administració del C.R.I.S. la revisarà i t'avisarà per correu.\n\n"
            "Si no has demanat l'alta, no cal que facis res."
        ),
    ),
    # T-M01-14: text aprovat (085, S-1/S-3). Cap dada de la persona i
    # sense motiu (079, P-69, RN-M01-88).
    f"{SECTION}.alta-rebutjada": EmailText(
        "alta-rebutjada",
        gettext_lazy("Sol·licitud d'alta rebutjada"),
        gettext_lazy(
            "La teva sol·licitud d'alta al C.R.I.S.\n\nHola,\n\n"
            "L'administració del C.R.I.S. ha revisat la sol·licitud d'alta com a soci feta amb "
            "aquestes dades i no l'ha pogut aprovar.\n\n"
            "Si tens cap dubte, respon a aquest correu.\n\n"
            "Si no has demanat l'alta, no cal que facis res."
        ),
    ),
    # T-M07-35 (108, C.4): TEXTOS PROVISIONALS [A validar: junta, P-771]. La benvinguda és un sol
    # correu informatiu del compte, sense ofertes ni preus (T-M07-43; 110, P-770 provisional, que
    # confirma la gestoria): què es pot fer a la plataforma i l'enllaç a «Fer-se soci».
    f"{SECTION}.benvinguda-compte": EmailText(
        "benvinguda-compte",
        gettext_lazy("Benvinguda a qui crea un compte i no és soci"),
        gettext_lazy(
            "Benvingut o benvinguda al C.R.I.S.\n\nHola,\n\n"
            "Ja tens el compte del C.R.I.S. Des de la plataforma pots veure les activitats i els "
            "cursos del club, apuntar-t'hi i pagar-los, i consultar i posar al dia les teves "
            "dades.\n\n"
            "Si et vols fer soci, a «Fer-se soci» hi trobaràs com fer-ho:\n{enllac}\n\n"
            "Si tens cap dubte, respon aquest correu."
        ),
        {"enllac": _JOIN},
        required=("enllac",),
    ),
    f"{SECTION}.seguiment-fer-se-soci": EmailText(
        "seguiment-fer-se-soci",
        gettext_lazy("Seguiment per fer-se soci (només als subscrits al butlletí)"),
        gettext_lazy(
            "Et vols fer soci del C.R.I.S.?\n\nHola,\n\n"
            "Fa uns dies que reps les novetats del C.R.I.S. Si et vols fer soci, aquí tens les "
            "quotes i el formulari:\n{enllac}\n\n"
            "Reps aquest correu perquè estàs subscrit al butlletí. Per donar-te'n de baixa:\n"
            "{baixa}"
        ),
        {
            "enllac": _JOIN,
            "baixa": Var(
                gettext_lazy("enllaç de baixa del butlletí"),
                "https://cris1954.cat/butlleti/baixa/exemple/",
                lambda c: c["unsubscribe_url"],
            ),
        },
        # La baixa a cada correu (108, C.5): un text editat sense l'enllaç no es desa.
        required=("enllac", "baixa"),
    ),
}
TEMPLATES = {e.template for e in EMAILS.values()}

# T-DX-265 (P-944, opció B; decisió 120; RGPD, art. 14.3.b): el paràgraf que `mail` afegeix al
# final del primer correu d'una persona les dades de la qual pot haver donat una altra (l'alta
# «per a una altra persona» o presencial, la inscripció o la llicència de convidat). Un sol bloc
# de text pla, sense assumpte; `{enllac}` porta a la política de privacitat vigent.
NOTICE = f"{SECTION}.avis-dades-d-una-altra-persona"
PARAGRAPHS = {
    NOTICE: EmailText(
        "",
        gettext_lazy(
            "Avís de protecció de dades al primer correu (dades donades per una altra persona)"
        ),
        gettext_lazy(
            "Protecció de dades: el responsable de les teves dades és el C.R.I.S. Si ens les ha "
            "donat una altra persona (per exemple, un familiar que t'ha fet l'alta o t'ha "
            "inscrit), a la política de privacitat hi trobaràs quines dades tenim, per a què les "
            "fem servir i com exercir els teus drets:\n{enllac}"
        ),
        {
            "enllac": Var(
                gettext_lazy("enllaç a la política de privacitat"),
                "https://cris1954.cat/politica-de-privacitat/",
                lambda c: settings.PUBLIC_SITE_URL + reverse("core:privacy"),
            )
        },
        required=("enllac",),
    ),
}


@dataclass(frozen=True)
class HelpText:
    screen: str
    question: str
    default: str

    @property
    def label(self) -> str:
        return _("%(screen)s: %(question)s") % {"screen": self.screen, "question": self.question}


# Plafons «Ajuda» de les pantalles fora de pagaments i tresoreria (P-393: només els plafons, no
# les ajudes de camp). Els textos per defecte són els que ja hi havia (T-DX-65).
_PROFILE = gettext_lazy("Ajuda d'«El meu perfil»")
_JOURNEY = gettext_lazy("«Com va»: fer-se soci")
HELP = {
    f"{SECTION}.ajuda-perfil-nom": HelpText(
        _PROFILE,
        gettext_lazy("Com canvio el nom o el document?"),
        gettext_lazy("Per canviar el nom o el document, adreça't a la secretaria."),
    ),
    f"{SECTION}.ajuda-perfil-llicencia": HelpText(
        _PROFILE,
        gettext_lazy("Qui porta el tipus i la data d'alta de la llicència?"),
        gettext_lazy("El tipus i la data d'alta els porta la secretaria."),
    ),
    f"{SECTION}.ajuda-edicio-soci": HelpText(
        gettext_lazy("Ajuda d'«Edita les dades» del soci"),
        gettext_lazy("Què queda registrat?"),
        gettext_lazy(
            "Cada canvi queda al registre d'activitat amb el valor anterior. El número de soci no "
            "es pot corregir des de l'aplicació."
        ),
    ),
    # ENC-172: les etapes de «Fer-se soci» (`members.journey`). Cada text val tant si l'etapa està
    # feta com si no: l'estat el diu la peça.
    f"{SECTION}.recorregut-alta-enviada": HelpText(
        _JOURNEY, gettext_lazy("Sol·licitud enviada"), gettext_lazy("L'hem rebuda.")
    ),
    f"{SECTION}.recorregut-alta-revisada": HelpText(
        _JOURNEY,
        gettext_lazy("Revisada"),
        gettext_lazy("L'administració del C.R.I.S. la revisa i t'avisa per correu."),
    ),
    # Sense el motiu: el rebuig es comunica sense (079, P-69; RN-M01-88; P-1289).
    f"{SECTION}.recorregut-alta-rebutjada": HelpText(
        _JOURNEY,
        gettext_lazy("Revisada (si es rebutja)"),
        gettext_lazy(
            "L'administració del C.R.I.S. no l'ha pogut aprovar. Per saber què ha passat, respon "
            "al correu que t'hem enviat. Si cal, pots tornar a enviar la sol·licitud des de "
            "«Fer-se soci»."
        ),
    ),
    f"{SECTION}.recorregut-alta-quota": HelpText(
        _JOURNEY,
        gettext_lazy("Quota pagada"),
        gettext_lazy("Ets soci actiu des que es confirma el pagament."),
    ),
    f"{SECTION}.recorregut-alta-carnet": HelpText(
        _JOURNEY, gettext_lazy("Carnet"), gettext_lazy("El trobaràs a «El meu carnet».")
    ),
}


def text_entry(key: str):
    return EMAILS.get(key) or PARAGRAPHS.get(key) or HELP[key]


_VAR = re.compile(r"\{([a-z_]+)\}")
# Només el que sembla una etiqueta (`<a ...>`, `</p>`, `<br/>`, `<!--`), no «<menys de 50 €».
_TAG = re.compile(r"<!--|</?[a-zA-Z][a-zA-Z0-9-]*(\s[^<>]*)?/?>")


def looks_like_html(value: str) -> bool:
    return bool(_TAG.search(value))


def _names(entry: EmailText) -> str:
    return ", ".join(f"{{{name}}}" for name in entry.vars) or "—"


def validate(key: str, value: str) -> None:
    """Regla del text editat (es registra a `business_settings`). Buit: el text per defecte."""
    if value == "":
        return
    if key in HELP:
        _validate_help(value)
        return
    entry = text_entry(key)
    if key in EMAILS:
        _validate_subject(value)
    if _TAG.search(value):
        raise ValidationError(_("El text no pot portar etiquetes HTML: s'envia com a text pla."))
    missing = [f"{{{name}}}" for name in entry.required if f"{{{name}}}" not in value]
    if missing:
        raise ValidationError(
            _("Falta una variable obligatòria d'aquest correu: %(names)s.")
            % {"names": ", ".join(missing)}
        )
    unknown = sorted({name for name in _VAR.findall(value) if name not in entry.vars})
    rest = _VAR.sub("", value)
    if unknown or "{" in rest or "}" in rest:
        raise ValidationError(
            _("Les claus { } només serveixen per a les variables d'aquest correu: %(names)s.")
            % {"names": _names(entry)}
        )


def _validate_subject(value: str) -> None:
    subject, _sep, body = value.partition("\n")
    if not subject.strip() or not body.strip():
        raise ValidationError(
            _("La primera línia és l'assumpte i, a sota, el cos del correu: calen tots dos.")
        )
    if len(subject.strip()) > SUBJECT_MAX:
        raise ValidationError(
            _("L'assumpte (la primera línia) pot tenir com a màxim %(max)s caràcters.")
            % {"max": SUBJECT_MAX}
        )


def _validate_help(value: str) -> None:
    if _TAG.search(value):
        raise ValidationError(_("El text no pot portar etiquetes HTML: es mostra com a text pla."))
    if "{" in value or "}" in value:
        raise ValidationError(_("Aquest text no té variables: no pot portar claus { }."))


def is_editable(setting) -> bool:
    # Per la clau i no per l'àrea: un text d'una àrea nova també té vista prèvia i ajuda.
    return setting.key in EMAILS or setting.key in PARAGRAPHS or setting.key in HELP


def normalise_lines(value):
    # El navegador envia els salts com a CR LF.
    return value.replace("\r\n", "\n") if isinstance(value, str) else value


def normalise(key: str, value):
    """Salts de línia uniformes; el text per defecte desat sense canvis es desa buit, perquè
    continuï sent «per defecte» (i traduïble)."""
    value = normalise_lines(value)
    if not isinstance(value, str):
        return value
    # Una ajuda en blanc deixaria el plafó buit: torna al text per defecte.
    blank = key in HELP and not value.strip()
    return "" if blank or value.strip() == str(text_entry(key).default).strip() else value


def _register_checks(keys) -> None:
    from . import business_settings

    for key in keys:
        business_settings.register_check(
            key, partial(validate, key), normalise=partial(normalise, key)
        )


def register() -> None:
    _register_checks(EMAILS | PARAGRAPHS | HELP)


def register_emails(emails: dict) -> None:
    """Els correus editables d'un altre mòdul (`{"texts-<mòdul>.<nom>": EmailText}`), des del seu
    `ready` (ENC-018). Els ajustos els crea una migració del mòdul."""
    EMAILS.update(emails)
    TEMPLATES.update(entry.template for entry in emails.values())
    _register_checks(emails)


def register_help(entries: dict) -> None:
    """Com `register_emails`, per als textos de pantalla d'un altre mòdul (ENC-172)."""
    HELP.update(entries)
    _register_checks(entries)


def _edited(key: str) -> str:
    from . import business_settings

    try:
        return business_settings.get(key)
    except Setting.DoesNotExist:  # la base de dades d'una prova sense les dades de la migració
        return ""


def current(key: str) -> str:
    """El text que s'envia ara: l'editat o, si no n'hi ha, el per defecte."""
    return _edited(key) or str(text_entry(key).default)


def status(key: str) -> str:
    return _("Editat") if _edited(key) else _("Text per defecte")


def help_text(key: str) -> str:
    if key in HELP:
        return _(
            "La resposta del plafó «Ajuda» de la pantalla o el text d'una etapa de «Com va». Text "
            "pla, sense HTML ni variables. Si el deixes buit, torna el text per defecte."
        )
    entry = text_entry(key)
    names = ", ".join(f"{{{n}}} ({v.label})" for n, v in entry.vars.items())
    if key in PARAGRAPHS:
        return _(
            "El paràgraf que s'afegeix al final del primer correu d'una persona les dades de la "
            "qual pot haver donat una altra. Text pla, sense HTML. Variables obligatòries: "
            "%(vars)s. Si el deixes buit, torna el text per defecte."
        ) % {"vars": names}
    text = _(
        "La primera línia és l'assumpte i la resta, el cos del correu. Text pla, sense HTML. "
        "Variables: %(vars)s. Si el deixes buit, torna el text per defecte."
    ) % {"vars": names or _("aquest correu no té variables")}
    if entry.required:
        required = ", ".join(f"{{{n}}}" for n in entry.required)
        text += " " + _("Variables obligatòries: %(names)s.") % {"names": required}
    return text


def _substitute(text: str, values: dict) -> str:
    # Una sola passada: el valor d'una variable no es torna a interpretar. Una variable sense
    # valor es queda com és: un correu no deixa mai de sortir per un text.
    def value(match):
        if match.group(1) in values:
            return values[match.group(1)]
        logger.warning("Variable sense valor en un text de correu: %s", match.group(1))
        return match.group(0)

    return _VAR.sub(value, normalise_lines(text))


def _fill(text: str, values: dict) -> tuple[str, str]:
    # Es parteix abans de substituir: un valor amb salts de línia no passa de l'assumpte al cos.
    subject, _sep, body = normalise_lines(text).partition("\n")
    subject, body = _substitute(subject, values), _substitute(body, values)
    return " ".join(subject.split()), body.strip("\n") + "\n"


def preview(key: str, value: str) -> tuple[str, str]:
    """Assumpte i cos amb les dades inventades de cada variable; d'una ajuda, la pregunta i la
    resposta. No desa res."""
    if key in HELP:
        return str(HELP[key].question), normalise_lines(value or str(HELP[key].default)).strip()
    entry = text_entry(key)
    samples = {n: str(v.sample) for n, v in entry.vars.items()}
    if key in PARAGRAPHS:
        return str(entry.label), _substitute(value or str(entry.default), samples).strip()
    return _fill(value or str(entry.default), samples)


def render_email(template: str, context: dict, language: str) -> tuple[str, str, str]:
    """Assumpte, cos i llengua d'un correu editable. El text editat és en català: no té
    traduccions fins que es decideixi la P-49 (061)."""
    key, entry = next(
        (k, e)
        for k, e in EMAILS.items()
        if e.template == template and (e.when is None or e.when(context))
    )
    edited = _edited(key)
    with translation.override(language):
        text = edited or str(entry.default)
    with translation.override(settings.LANGUAGE_CODE):
        original = str(entry.default)
    # La llengua en què és el text: l'editat i el que no té traducció són en català.
    if edited or text == original:
        language = settings.LANGUAGE_CODE
    with translation.override(language):
        values = {name: str(var.get(context)) for name, var in entry.vars.items()}
    subject, body = _fill(text, values)
    return subject, body, language


def notice(language: str) -> str:
    """El paràgraf `NOTICE` a punt d'afegir al cos d'un correu (T-DX-265). Com `render_email`:
    l'editat és en català; el per defecte, en la llengua del correu si en té traducció."""
    entry = PARAGRAPHS[NOTICE]
    with translation.override(language):
        text = _edited(NOTICE) or str(entry.default)
        values = {name: str(var.get({})) for name, var in entry.vars.items()}
    return _substitute(text, values).strip("\n") + "\n"
