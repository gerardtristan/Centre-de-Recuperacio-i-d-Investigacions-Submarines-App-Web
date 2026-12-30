"""Catàleg d'indicadors del dashboard (T-M08-02; M08-6; RN-M08-03; CA-M08-05).

El catàleg és codi, no base de dades: la definició descriu exactament el càlcul i per això viu
amb el càlcul (P-488). Un indicador sense definició, panell, font, unitat o tipus no es pot
registrar (`Indicator` el rebutja en crear-se). A més de la definició, cada indicador té un text
d'ajuda editable (`dashboard.help_text.<codi>`, creat per la migració de l'app), que es mostra
sota la definició i mai la substitueix (RN-M08-03, opció B de P-488).

`source` és el servei de lectura del mòdul que dona la xifra (M08-2); el dashboard no recalcula
res (RN-M08-04). `detail_permission` i `detail_route` són l'enllaç al detall: el bloc només
enllaça si el compte té aquell permís, i el mòdul el torna a comprovar (RN-M08-05). Amb
`detail_filters`, el llistat s'obre ja filtrat i dona la mateixa xifra (ENC-129; `details.py`).
"""

from collections.abc import Callable
from dataclasses import dataclass

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext_lazy

from apps.core import business_settings

from . import details

HELP_TEXT = "dashboard.help_text"  # família d'ajustos: `dashboard.help_text.<codi>` (P-488)
CODE_MAX_LENGTH = 60 - len(HELP_TEXT) - 1  # la clau d'un ajust té 60 caràcters com a màxim

PANELS = {
    "general": _("General"),
    "economic": _("Econòmic"),
    "activity": _("Activitat"),
    "members": _("Socis"),
    "communication": _("Comunicació"),
}
UNITS = {"count": _("Recompte"), "percent": _("Percentatge"), "cents": _("Import"),
         "days": _("Dies")}  # fmt: skip
# «Altres» són places, material o dates: no diuen res de cap persona. Cap tipus no amaga ni
# arrodoneix res: les xifres són exactes (RN-M08-02, decisió 134).
KINDS = {"people": _("Persones"), "money": _("Diners"), "other": _("Altres")}


class InvalidIndicator(ValueError):
    pass


@dataclass(frozen=True)
class Indicator:
    code: str
    panels: tuple[str, ...]
    name: str | Promise
    definition: str | Promise
    source: str
    unit: str
    kind: str
    detail_permission: str = ""
    detail_route: str = ""
    detail_filters: Callable | None = None  # (`details.Look`) → filtres de l'adreça, o None
    detail_label: str | Promise = details.DETAIL
    # La xifra és l'estat d'un dia i el llistat només sap el d'avui: d'un altre dia, sense enllaç.
    snapshot: bool = False

    def __post_init__(self):
        problems = []
        if not (self.code.isidentifier() and self.code.islower()):
            problems.append("codi")
        if len(self.code) > CODE_MAX_LENGTH:
            problems.append("codi massa llarg")
        if not self.panels or not set(self.panels) <= PANELS.keys():
            problems.append("panell")
        for field in ("name", "definition", "source"):
            if not str(getattr(self, field)).strip():
                problems.append(field)
        if self.unit not in UNITS:
            problems.append("unitat")
        if self.kind not in KINDS:
            problems.append("tipus")
        if bool(self.detail_permission) != bool(self.detail_route):
            problems.append("permís i ruta del detall, tots dos o cap")
        if problems:
            raise InvalidIndicator(f"Indicador «{self.code}»: {', '.join(problems)}.")

    @property
    def help_key(self) -> str:
        return f"{HELP_TEXT}.{self.code}"

    def help_text(self, at=None) -> str:
        return business_settings.get(self.help_key, at)


def _catalog(*indicators: Indicator) -> dict[str, Indicator]:
    catalog = {}
    for indicator in indicators:
        if indicator.code in catalog:
            raise InvalidIndicator(f"Indicador «{indicator.code}» repetit.")
        catalog[indicator.code] = indicator
    return catalog


MEMBERS = ("members.list", "administration:members_list")  # P4
FEES = ("members.fees.view", "administration:fees")  # P10
LICENCES = ("licences.list", "administration:licences")  # LC4
ACTIVITIES = ("activities.manage", "administration:activities")  # AC7
ACTIVITY_REPORTS = ("activities.reports.view", "administration:activity_reports")  # AC20
EQUIPMENT_STOCK = ("equipment.stock.view", "administration:equipment_reports")  # MT4
EQUIPMENT_REVIEWS = ("equipment.reviews.manage", "administration:equipment_reviews")  # MT11
GRANTS = ("grants.view", "administration:grants_calendar")  # AJ3
TREASURY = ("treasury.view", "administration:treasury_accounts")  # T1
WITHOUT_INVOICE = ("expenses.pay", "administration:expenses_without_invoice")  # MG2
REPORT = ("expenses.reports", "administration:margin_report")  # MG8
MANDATES = ("payments.mandates.view", "administration:payments_campaign")  # A4
CONTACT = ("website.contact", "administration:website_contact")  # WP5, la safata de contacte

# Cada llistat, ja filtrat (ENC-129), amb la xifra al text de l'enllaç: permís, ruta, filtres, text
# i si la xifra és l'estat d'un dia (`Indicator.snapshot`).
ACTIVE = (
    *MEMBERS, details.fixed(estat="active"),
    ngettext_lazy("Veure %(n)s soci", "Veure els %(n)s socis", "n"), True,
)  # fmt: skip
JOINED = (
    *MEMBERS, details.joined, ngettext_lazy("Veure %(n)s alta", "Veure les %(n)s altes", "n"),
)  # fmt: skip
UNPAID = (
    *FEES, details.fixed(estat="unpaid"),
    ngettext_lazy("Veure %(n)s impagat", "Veure els %(n)s impagats", "n"), True,
)  # fmt: skip
FREE_PLACES = (
    *ACTIVITIES, details.fixed(estat="open", places="lliures"),
    _("Veure les activitats amb places"), True,
)  # fmt: skip
LOW = (
    *ACTIVITIES, details.fixed(estat="open", places="poques"),
    ngettext_lazy("Veure %(n)s activitat", "Veure les %(n)s activitats", "n"), True,
)  # fmt: skip
TO_RENEW = (
    *LICENCES, details.fixed(estat="to_renew"),
    ngettext_lazy("Veure %(n)s llicència", "Veure les %(n)s llicències", "n"), True,
)  # fmt: skip
TO_REVIEW = (  # sense filtre: la pantalla ja només ensenya les que vencen
    *EQUIPMENT_REVIEWS, details.fixed(),
    ngettext_lazy("Veure %(n)s peça", "Veure les %(n)s peces", "n"), True,
)  # fmt: skip
CLOSING = (
    *GRANTS, details.fixed(tram="avis"),
    ngettext_lazy("Veure %(n)s data", "Veure les %(n)s dates", "n"), True,
)  # fmt: skip
BY_DEPARTMENT = (*REPORT, details.report, _("Veure l'informe de %(name)s"))
UNINVOICED = (
    *WITHOUT_INVOICE, details.period,
    ngettext_lazy("Veure %(n)s despesa", "Veure les %(n)s despeses", "n"),
)  # fmt: skip
UNINVOICED_AMOUNT = (*WITHOUT_INVOICE, details.period)
PENDING = (
    *CONTACT, details.pending,
    ngettext_lazy("Veure %(n)s missatge", "Veure els %(n)s missatges", "n"),
)  # fmt: skip


def _i(code, panels, name, definition, source, unit, kind, detail=("", "")):
    return Indicator(code, panels, name, definition, source, unit, kind, *detail)


# Indicadors inicials (M08-6, F §8.4). Definicions de RN-M08-10 (P-488).
CATALOG = _catalog(
    # General
    _i("active_members", ("general",), _("Socis actius"),
       _("Socis amb l'estat «actiu» el darrer dia del període."),
       "members.stats", "count", "people", ACTIVE),
    _i("new_members", ("general",), _("Altes del període"),
       _("Socis amb la data d'alta dins del període."),
       "members.stats", "count", "people", JOINED),
    _i("unpaid_members", ("general", "members"), _("Socis impagats"),
       _("Socis amb l'estat «impagat» el darrer dia del període."),  # RN-M01-07
       "members.stats", "count", "people", UNPAID),
    # RN-M02-07: les places ocupades.
    _i("free_places", ("general",), _("Places lliures a les properes activitats"),
       _("Places totals menys places ocupades (inscripcions pendents de pagament, confirmades "
         "i amb la plaça oferta) de les activitats obertes que comencen després d'avui."),
       "activities.stats", "count", "other", FREE_PLACES),
    _i("low_occupancy", ("general",), _("Activitats obertes amb poca ocupació"),
       _("Activitats obertes amb l'ocupació (inscripcions confirmades / places) per sota de "
         "l'ajust d'ocupació baixa del dashboard."),  # RN-M08-07
       "activities.low_occupancy_count", "count", "other", LOW),
    _i("licences_to_renew", ("general", "members"), _("Llicències per renovar"),
       _("Llicències vigents que caduquen dins dels dies de «per renovar» de les "
         "llicències."),  # VC-41
       "licences.to_renew", "count", "people", TO_RENEW),
    _i("equipment_to_review", ("general",), _("Material per revisar"),
       _("Equips que no són de baixa amb la revisió vençuda o dins dels dies d'avís de les "
         "revisions del material."),  # RN-M03-15
       "equipment.stock", "count", "other", TO_REVIEW),
    _i("grants_closing", ("general",), _("Ajuts que tanquen aviat"),
       _("Dates del calendari dels ajuts (tancaments, respostes previstes, justificacions i "
         "requeriments) d'avui fins al tram d'avís més llarg dels ajuts."),  # VC-36
       "grants.closing", "count", "other", CLOSING),
    # Cada tràmit hi té els seus enllaços (`procedures`): el bloc, cap.
    _i("procedure_times", ("general",), _("Quant triga cada tràmit"),
       _("Dies que passen, en l'hora del club, entre els passos dels tràmits acabats dins del "
         "període: habitualment (la mediana) i en el 10 % que més triga. Els que encara són oberts "
         "es compten a part."),
       "core.durations", "days", "other"),
    # Econòmic
    _i("activity_margin", ("economic",), _("Marge de les activitats realitzades"),
       _("Suma dels marges congelats (ingressos − despeses − cost de material) de les "
         "activitats tancades econòmicament dins del període, de tots els departaments, com a "
         "l'informe per departament. Els ajustos posteriors només surten a l'informe."),
       "margins.department_report", "cents", "money"),
    _i("department_income", ("economic",), _("Ingressos per departament"),
       _("Ajuts cobrats i altres ingressos sense activitat de cada departament dins del "
         "període, com a l'informe per departament (els de les activitats són dins del marge); "
         "la suma dels departaments és el total."),
       "margins.department_report", "cents", "money", BY_DEPARTMENT),
    _i("department_expenses", ("economic",), _("Despeses per departament"),
       _("Despeses pagades sense activitat de cada departament dins del període, menys les "
         "que s'hi han anul·lat o repartit més tard a una activitat, com a l'informe per "
         "departament (les repartides a activitats són dins del marge); la suma dels "
         "departaments és el total."),
       "margins.department_report", "cents", "money", BY_DEPARTMENT),
    _i("grants_granted", ("economic",), _("Ajuts concedits per departament"),
       _("Import concedit de les sol·licituds d'ajut resoltes dins del període (sense les "
         "denegades), per departament."),
       "grants.granted_by_department", "cents", "money", GRANTS),
    _i("expenses_without_invoice", ("economic",), _("Despeses sense factura"),
       _("Nombre de despeses sense factura (o amb la factura il·legible) amb la data de la "
         "factura dins del període."),
       "expenses.without_invoice_totals", "count", "other", UNINVOICED),
    _i("expenses_without_invoice_amount", ("economic",), _("Import de les despeses sense factura"),
       _("Suma de les despeses sense factura (o amb la factura il·legible) amb la data de la "
         "factura dins del període."),
       "expenses.without_invoice_totals", "cents", "money", UNINVOICED_AMOUNT),
    _i("treasury_balances", ("economic",), _("Saldos de tresoreria"),
       _("Saldo de cada compte el darrer dia del període; un compte inactiu a zero no surt."),
       "treasury.balance", "cents", "money", TREASURY),
    # Activitat
    _i("occupancy", ("activity",), _("Ocupació de cursos i sortides"),
       _("Places ocupades (inscripcions confirmades) / places totals de les activitats del "
         "període."),
       "activities.stats", "percent", "people", ACTIVITY_REPORTS),
    _i("attendance", ("activity",), _("Assistència"),
       _("Assistències registrades / inscrits confirmats de les sessions fetes dins del "
         "període."),
       "activities.stats", "percent", "people", ACTIVITY_REPORTS),
    _i("weekly_enrolments", ("activity",), _("Inscripcions per setmana"),
       _("Inscripcions confirmades de cada setmana del període; si el període té massa "
         "setmanes, de cada mes."),
       "activities.stats", "count", "people", ACTIVITY_REPORTS),
    _i("equipment_in_use", ("activity",), _("Material en ús"),
       _("Equips en ús (lliurats i no retornats) o assignats avui, segons l'estoc del material; "
         "només surt per al període en curs."),  # CA-M03-15
       "equipment.stock", "count", "other", EQUIPMENT_STOCK),
    # Socis
    _i("joins_and_leaves", ("members",), _("Altes i baixes per mes"),
       _("Socis amb la data d'alta i socis que passen a «baixa» en cada mes del període."),
       "members.stats", "count", "people", MEMBERS),
    _i("active_by_type", ("members",), _("Socis actius per tipus"),
       _("Socis amb l'estat «actiu» el darrer dia del període, per tipus de soci."),
       "members.stats", "count", "people", ACTIVE),
    _i("retention", ("members",), _("Retenció"),
       _("1 − baixes del període / socis actius el primer dia del període."),
       "members.stats", "percent", "people", MEMBERS),
    _i("signed_mandates", ("members",), _("Mandats signats"),
       _("Socis que han signat un mandat des que es va obrir la campanya de mandats; només "
         "mentre hi ha campanya."),
       "payments.mandates_signed", "count", "people", MANDATES),
    # Comunicació
    _i("confirmed_subscribers", ("communication",), _("Subscriptors confirmats"),
       _("Subscriptors del butlletí que han confirmat el correu."),
       "website.counts", "count", "people"),
    _i("pending_contact_messages", ("communication",), _("Missatges de contacte pendents"),
       _("Missatges del formulari de contacte que encara no s'han respost."),
       "website.counts", "count", "other", PENDING),
    _i("conference_attendees", ("communication",), _("Assistents a conferències"),
       _("Assistents a les conferències fetes dins del període (encara no disponible)."),
       "history.attendees", "count", "people"),
)  # fmt: skip


def name_of(code: str) -> str:
    """El nom de la fila de l'ajust d'ajuda (família `dashboard.help_text`)."""
    indicator = CATALOG.get(code)
    return str(indicator.name) if indicator else code
