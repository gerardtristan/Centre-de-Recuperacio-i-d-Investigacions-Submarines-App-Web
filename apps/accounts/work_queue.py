"""Cua de feina de l'Inici d'administració (fase C del mapa de funcions per perfil; P-1121 A,
19/12/2026; T-DX-334). Cada perfil veu les coses que li toca atendre, com a xifres que porten a la
llista on s'atenen. Una xifra surt només si el compte pot obrir la pantalla de destí (el mateix
criteri que el menú: `AdminNav.entries`), i la pantalla torna a comprovar el permís. Només xifres:
cap nom ni import. Una xifra a 0 no surt.

Cada perfil és un rol (`PROFILES`): el compte veu la unió de les fonts dels seus rols actius. Un
rol sense perfil no té la targeta."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache

from django.urls import reverse
from django.utils.translation import ngettext_lazy

from apps.accounts.navigation import Entry, admin_nav_for
from apps.core.models import Role
from apps.core.permissions import active_role_codes, has_perm


@dataclass(frozen=True)
class Source:
    """Una cosa per atendre: la ruta de la llista, el text (singular o plural segons la xifra) i
    com es compta. `anchor` porta a una zona de la pantalla de destí (`#…`) o a un filtre de la
    llista (`?…`)."""

    route: str
    text: object
    count: Callable
    anchor: str = ""


@dataclass(frozen=True)
class Item:
    url: str
    count: int
    text: str


@dataclass(frozen=True)
class WorkQueue:
    items: tuple[Item, ...]
    shortcuts: tuple[Entry, ...]  # «Accions habituals»: el que el perfil comença, no el que espera
    shown: bool  # el compte té cua (encara que ara no tingui res a fer)


R = Role.Code
PROFILES = {
    R.SECRETARY: (
        "joins",
        "changes",
        "activity_leaves",
        "homologations",
        "licences",
        "record_licences",
        "contact",
    ),
    R.TREASURER: (
        "review",
        "events",
        "returns",
        "candidates",
        "unpaid",
        "unreconciled",
        "no_invoice",
        "to_send",
        "activity_leaves",
    ),
    # T-DX-346 (MAN-33): el RGPD té termini legal, per això va primer.
    R.ADMINISTRATOR: ("gdpr", "contact", "review", "events", "activity_leaves"),
    # T-DX-335: el president té part de la cua (altes i canvis); li falten les despeses per
    # aprovar.
    R.PRESIDENT: ("joins", "changes", "activity_leaves"),
    # MAN-91 (ENC-184). «homologations» i «contact» només surten si algú dona el permís al rol.
    R.COURSES_MANAGER: (
        "activity_leaves",
        "review_course",
        "review_activity",
        "waiting_course",
        "waiting_activity",
        "short_course",
        "short_activity",
        "reinforcements",
        "to_close_course",
        "to_close_activity",
        "no_results",
        "homologations",
    ),
    R.INSTRUCTOR: ("coming_sessions", "no_roll", "to_assess", "unsaid"),
    R.EQUIPMENT_MANAGER: ("overdue", "unreturned", "to_prepare", "due_soon", "in_review"),
    R.COMMUNICATIONS_MANAGER: (
        "contact",
        "pages_to_review",
        "page_drafts",
        "news_drafts",
        "newsletter_drafts",
        "scheduled",
    ),
    # Les pàgines que té assignades. Les activitats no: cap permís del rol no en deixa veure la
    # gestió (RN-44, CA-RP-12).
    R.HISTORY_DEPARTMENT: ("page_drafts",),
}
# Les pantalles que cada perfil comença més sovint, a un clic de l'Inici (revisió de la #881): el
# que l'Inici d'abans ja portava en un clic, que la cua (el que espera) no cobreix.
SHORTCUTS = {
    R.SECRETARY: ("administration:members_list", "administration:join_in_person"),
    R.TREASURER: (
        "administration:fees",
        "administration:payments_list",
        "administration:expense_new",
    ),
}


@cache
def sources() -> dict[str, Source]:
    """Les fonts, amb els mòduls d'altres apps carregats quan es fan servir (cap import circular).
    Cada compte llegeix el mateix que la llista de destí: la prova ho comprova."""
    from apps.activities import (
        assessment,
        attendance,
        attention,
        availability,
        closing,
        environment,
        filings,
        leave_requests,
        reinforcement,
    )
    from apps.activities.models import Activity
    from apps.core.models import ErasureRequest
    from apps.equipment import handover, inventory
    from apps.equipment import reviews as gear_reviews
    from apps.equipment.models import EquipmentItem
    from apps.expenses import services as expenses
    from apps.licences import imports as licence_imports
    from apps.members import fees, roster
    from apps.members import licences as record_licences
    from apps.members.member_requests import RESOLVABLE
    from apps.members.models import Member, MemberRequest
    from apps.payments import remittances, return_views, reviews
    from apps.payments.models import PaymentAttempt
    from apps.treasury import reconciliation
    from apps.website import contact, news, newsletter, pages
    from apps.website.models import ContactMessage

    pending = MemberRequest.Status.PENDING
    course, activity = Activity.Kind.COURSE, Activity.Kind.ACTIVITY
    courses, activities = "administration:courses", "administration:activities"  # ENC-143
    return {
        "joins": Source(
            "administration:join_requests",
            ngettext_lazy("alta pendent", "altes pendents", "n"),
            lambda account: MemberRequest.objects.filter(
                kind=MemberRequest.Kind.JOIN, status=pending
            ).count(),
        ),
        "changes": Source(
            "administration:member_requests",
            ngettext_lazy("sol·licitud de canvi o baixa", "sol·licituds de canvi o baixa", "n"),
            lambda account: MemberRequest.objects.filter(
                kind__in=RESOLVABLE, status=pending
            ).count(),
        ),
        "activity_leaves": Source(  # ENC-076 (P-1136 C)
            "administration:leave_requests",
            ngettext_lazy("baixa d'activitat demanada", "baixes d'activitat demanades", "n"),
            leave_requests.pending_count,
        ),
        "homologations": Source(
            "administration:filings",
            ngettext_lazy("homologació pendent", "homologacions pendents", "n"),
            filings.pending_homologations_count,
        ),
        "licences": Source(
            "administration:licences_unconfirmed",
            ngettext_lazy("llicència per confirmar", "llicències per confirmar", "n"),
            licence_imports.to_confirm_count,  # ENC-028: també els registres de la fitxa
        ),
        # ENC-028: només sense LC5; amb LC5, la seva entrada no hi és i compten a «licences»
        "record_licences": Source(
            "administration:licence_bulk_confirm",
            ngettext_lazy(
                "llicència de la fitxa per confirmar",
                "llicències de la fitxa per confirmar",
                "n",
            ),
            lambda account: record_licences.pending_records(account).count(),
        ),
        "contact": Source(
            "administration:website_contact",
            ngettext_lazy("missatge de contacte nou", "missatges de contacte nous", "n"),
            lambda account: (
                contact.visible_to(account).filter(status=ContactMessage.Status.NEW).count()
            ),
            f"?estat={ContactMessage.Status.NEW}",
        ),
        "gdpr": Source(
            "administration:gdpr_requests",
            ngettext_lazy("sol·licitud RGPD pendent", "sol·licituds RGPD pendents", "n"),
            lambda account: ErasureRequest.objects.filter(
                status=ErasureRequest.Status.PENDING
            ).count(),
            "#pendents-titol",
        ),
        "review": Source(
            "administration:payments_list",
            ngettext_lazy("pagament a revisar", "pagaments a revisar", "n"),
            lambda account: (
                PaymentAttempt.objects.filter(status=PaymentAttempt.Status.TO_REVIEW).count()
                + reviews.open_charge_reviews().count()
            ),
            "#pagaments-a-revisar",
        ),
        "events": Source(
            "administration:payments_list",
            ngettext_lazy("notificació sense intent", "notificacions sense intent", "n"),
            lambda account: reviews.open_events().count(),
            "#notificacions-sense-intent",
        ),
        "returns": Source(
            "administration:payments_returns",
            ngettext_lazy("retornat per decidir", "retornats per decidir", "n"),
            lambda account: return_views.pending_returns().count(),
        ),
        "candidates": Source(
            "administration:fees",
            ngettext_lazy("candidat a impagat", "candidats a impagat", "n"),
            fees.unpaid_candidates_count,  # ENC-015: marcar-ho continua sent a mà (P9)
            f"?quota={fees.CANDIDATE}",
        ),
        "unpaid": Source(
            "administration:members_list",
            ngettext_lazy("soci impagat", "socis impagats", "n"),
            roster.unpaid_count,
            f"?estat={Member.Status.UNPAID}",
        ),
        "unreconciled": Source(
            "administration:treasury_reconciliation",
            ngettext_lazy(
                "línia bancària sense conciliar", "línies bancàries sense conciliar", "n"
            ),
            reconciliation.unreconciled_count,
        ),
        "no_invoice": Source(
            "administration:expenses_without_invoice",
            ngettext_lazy("despesa sense factura", "despeses sense factura", "n"),
            lambda account: expenses.without_invoice().count(),
        ),
        "to_send": Source(
            "administration:payments_remittances",
            ngettext_lazy("remesa per enviar", "remeses per enviar", "n"),
            remittances.to_send_count,
        ),
        # MAN-91: responsable de cursos i sortides
        "review_course": Source(
            courses,
            ngettext_lazy(
                "curs amb inscripcions per revisar", "cursos amb inscripcions per revisar", "n"
            ),
            lambda account: attention.count(account, attention.REVIEW, course),
            f"?mostra={attention.REVIEW}",
        ),
        "review_activity": Source(
            activities,
            ngettext_lazy(
                "activitat amb inscripcions per revisar",
                "activitats amb inscripcions per revisar",
                "n",
            ),
            lambda account: attention.count(account, attention.REVIEW, activity),
            f"?mostra={attention.REVIEW}",
        ),
        "waiting_course": Source(
            courses,
            ngettext_lazy(
                "curs amb places i gent en espera", "cursos amb places i gent en espera", "n"
            ),
            lambda account: attention.count(account, attention.WAITING, course),
            f"?mostra={attention.WAITING}",
        ),
        "waiting_activity": Source(
            activities,
            ngettext_lazy(
                "activitat amb places i gent en espera",
                "activitats amb places i gent en espera",
                "n",
            ),
            lambda account: attention.count(account, attention.WAITING, activity),
            f"?mostra={attention.WAITING}",
        ),
        "short_course": Source(
            courses,
            ngettext_lazy(
                "curs amb sessions sense prou instructors",
                "cursos amb sessions sense prou instructors",
                "n",
            ),
            lambda account: attention.count(account, attention.SHORT, course),
            f"?mostra={attention.SHORT}",
        ),
        "short_activity": Source(
            activities,
            ngettext_lazy(
                "activitat amb sessions sense prou instructors",
                "activitats amb sessions sense prou instructors",
                "n",
            ),
            lambda account: attention.count(account, attention.SHORT, activity),
            f"?mostra={attention.SHORT}",
        ),
        "reinforcements": Source(
            "administration:reinforcements",
            ngettext_lazy(
                "curs amb reforços per programar", "cursos amb reforços per programar", "n"
            ),
            reinforcement.to_decide_count,
        ),
        "to_close_course": Source(
            courses,
            ngettext_lazy("curs acabat sense tancar", "cursos acabats sense tancar", "n"),
            lambda account: closing.to_close_count(account, course),
            f"?estat={Activity.Status.DONE}",
        ),
        "to_close_activity": Source(
            activities,
            ngettext_lazy(
                "activitat acabada sense tancar", "activitats acabades sense tancar", "n"
            ),
            lambda account: closing.to_close_count(account, activity),
            f"?estat={Activity.Status.DONE}",
        ),
        "no_results": Source(
            "administration:environment_overview",
            ngettext_lazy(
                "activitat acabada sense resultats ambientals",
                "activitats acabades sense resultats ambientals",
                "n",
            ),
            environment.without_results_count,
            f"?estat={environment.PENDING}",
        ),
        # MAN-91: instructor, només les seves sessions
        "coming_sessions": Source(
            "administration:attendance_sessions",
            ngettext_lazy("sessió teva els propers dies", "sessions teves els propers dies", "n"),
            lambda account: attendance.coming_sessions(account).count(),
            "?estat=properes",
        ),
        "no_roll": Source(
            "administration:attendance_sessions",
            ngettext_lazy("llista per passar", "llistes per passar", "n"),
            attendance.unrecorded_count,
            "?estat=meves-sense-llista",
        ),
        "to_assess": Source(
            "administration:attendance_sessions",
            ngettext_lazy(
                "pràctica amb avaluacions per posar", "pràctiques amb avaluacions per posar", "n"
            ),
            lambda account: assessment.sessions_to_assess(account).count(),
            "?estat=per-avaluar",
        ),
        "unsaid": Source(
            "administration:instructor_availability",
            ngettext_lazy("sessió sense dir si pots", "sessions sense dir si pots", "n"),
            availability.unsaid_count,
            "?estat=sense-dir",
        ),
        # MAN-91: responsable de material
        "overdue": Source(
            "administration:equipment_reviews",
            ngettext_lazy("peça amb la revisió vençuda", "peces amb la revisió vençuda", "n"),
            gear_reviews.overdue_count,
            "?estat=vencudes",
        ),
        "due_soon": Source(
            "administration:equipment_reviews",
            ngettext_lazy(
                "peça amb la revisió a punt de vèncer", "peces amb la revisió a punt de vèncer", "n"
            ),
            gear_reviews.soon_count,
            "?estat=aviat",
        ),
        "unreturned": Source(
            "administration:equipment_assignments",
            ngettext_lazy(
                "activitat amb material sense tornar", "activitats amb material sense tornar", "n"
            ),
            handover.unreturned_count,
            "?estat=no-retornat",
        ),
        "to_prepare": Source(
            "administration:equipment_assignments",
            ngettext_lazy(
                "activitat amb material per preparar", "activitats amb material per preparar", "n"
            ),
            handover.to_prepare_count,
            "?estat=per-preparar",
        ),
        "in_review": Source(
            "administration:equipment_inventory",
            ngettext_lazy("peça en revisió", "peces en revisió", "n"),
            inventory.in_review_count,
            f"?estat={EquipmentItem.Status.IN_REVIEW}",
        ),
        # MAN-91: responsable de comunicació i, només les seves pàgines, Departament d'Història
        "news_drafts": Source(
            "administration:website_news",
            ngettext_lazy("notícia en esborrany", "notícies en esborrany", "n"),
            lambda account: news.drafts().count() if has_perm(account, news.PERMISSION) else 0,
            "?estat=esborrany",
        ),
        "page_drafts": Source(
            "administration:website_pages",
            ngettext_lazy("pàgina per publicar", "pàgines per publicar", "n"),
            lambda account: pages.drafts(account).count(),
            "?estat=esborrany",
        ),
        "pages_to_review": Source(
            "administration:website_pages",
            ngettext_lazy("pàgina per revisar", "pàgines per revisar", "n"),
            pages.to_review_count,
            "?estat=per-revisar",
        ),
        "newsletter_drafts": Source(
            "administration:website_newsletters",
            ngettext_lazy("butlletí per enviar", "butlletins per enviar", "n"),
            lambda account: (
                newsletter.drafts().count() if has_perm(account, newsletter.PERMISSION) else 0
            ),
            "?estat=esborrany",
        ),
        "scheduled": Source(
            "administration:website_pages",
            ngettext_lazy(
                "pàgina amb la publicació programada", "pàgines amb la publicació programada", "n"
            ),
            lambda account: pages.scheduled(account).count(),
            "?estat=programades",
        ),
    }


def work_queue(request) -> WorkQueue:
    """La cua del compte de la petició, amb només les fonts que pot obrir."""
    roles = active_role_codes(request.user)
    keys = [key for role in R if role in roles for key in PROFILES.get(role, ())]
    nav = admin_nav_for(request)
    if not keys or nav is None:
        return WorkQueue((), (), shown=False)
    entries = {entry.name: entry for entry in nav.entries}
    can_open = set(entries)
    registry = sources()
    chosen = [registry[key] for key in dict.fromkeys(keys) if registry[key].route in can_open]
    items = []
    for source in chosen:
        number = source.count(request.user)
        if number:
            items.append(
                Item(reverse(source.route) + source.anchor, number, source.text % {"n": number})
            )
    names = [name for role in R if role in roles for name in SHORTCUTS.get(role, ())]
    return WorkQueue(
        tuple(items),
        tuple(entries[name] for name in dict.fromkeys(names) if name in entries),
        shown=nav.has_access,
    )
