"""Cua de feina de l'Inici d'administració (fase C del mapa de funcions per perfil; P-1121 A,
19/12/2026; T-DX-334). Cada perfil veu les coses que li toca atendre, com a xifres que porten a la
llista on s'atenen. Una xifra surt només si el compte pot obrir la pantalla de destí (el mateix
criteri que el menú: `AdminNav.entries`), i la pantalla torna a comprovar el permís. Només xifres:
cap nom ni import. Una xifra a 0 no surt.

Cada perfil és un rol (`PROFILES`): el compte veu la unió de les fonts dels seus rols actius. Un
rol sense perfil (encara) conserva l'Inici d'abans, amb les entrades del menú en targetes. Els
perfils de `COMPLETE` ja tenen la cua sencera i l'Inici deixa de repetir-los el menú."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache

from django.urls import reverse
from django.utils.translation import ngettext_lazy

from apps.accounts.navigation import Entry, admin_nav_for
from apps.core.models import Role
from apps.core.permissions import active_role_codes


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
    replaces_menu: bool  # l'Inici no repeteix el menú en targetes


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
        "receipts",
        "returns",
        "candidates",
        "unpaid",
        "unreconciled",
        "no_invoice",
        "to_send",
        "activity_leaves",
    ),
    # T-DX-346 (MAN-33): el RGPD té termini legal, per això va primer. Conserva les targetes del
    # menú: la seva cua encara no és sencera (no és a COMPLETE).
    R.ADMINISTRATOR: ("gdpr", "contact", "review", "events", "receipts", "activity_leaves"),
    # T-DX-335: el president té part de la cua (altes i canvis); li falten les despeses per
    # aprovar: no és a COMPLETE. La web no té cua encara: els missatges de contacte són de la
    # secretaria (WP5) i les pàgines en esborrany són un inventari, no una cosa per atendre.
    R.PRESIDENT: ("joins", "changes", "activity_leaves"),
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
# Un compte només perd les targetes del menú si TOTS els seus rols tenen la cua sencera: un rol
# sense cua (material, cursos…) continua necessitant-les.
COMPLETE = frozenset({R.SECRETARY, R.TREASURER})


@cache
def sources() -> dict[str, Source]:
    """Les fonts, amb els mòduls d'altres apps carregats quan es fan servir (cap import circular).
    Cada compte llegeix el mateix que la llista de destí: la prova ho comprova."""
    from apps.activities import filings, leave_requests
    from apps.core.models import ErasureRequest
    from apps.expenses import services as expenses
    from apps.licences import imports as licence_imports
    from apps.members import fees, roster
    from apps.members import licences as record_licences
    from apps.members.member_requests import RESOLVABLE
    from apps.members.models import Member, MemberRequest
    from apps.payments import payment_admin_views, remittances, return_views, reviews
    from apps.payments.models import PaymentAttempt
    from apps.treasury import reconciliation
    from apps.website import contact
    from apps.website.models import ContactMessage

    pending = MemberRequest.Status.PENDING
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
        "receipts": Source(
            "administration:payments_list",
            ngettext_lazy("transferència sense rebut", "transferències sense rebut", "n"),
            lambda account: payment_admin_views.transfers_without_receipt().count(),
            "#transferencies-sense-rebut",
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
    }


def work_queue(request) -> WorkQueue:
    """La cua del compte de la petició, amb només les fonts que pot obrir."""
    roles = active_role_codes(request.user)
    keys = [key for role in R if role in roles for key in PROFILES.get(role, ())]
    nav = admin_nav_for(request)
    if not keys or nav is None:
        return WorkQueue((), (), shown=False, replaces_menu=False)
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
        shown=bool(chosen),
        replaces_menu=bool(chosen) and roles <= COMPLETE,
    )
