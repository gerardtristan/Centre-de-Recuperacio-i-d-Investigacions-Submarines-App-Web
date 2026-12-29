"""ENC-132 (c) (decisió 134, lot G): «Mode consulta» a les pantalles que el compte pot mirar però no
tocar, i quins rols hi poden fer canvis (mai noms de persones).

`{% mode_consulta %}` va sota la capçalera i no diu res si el compte hi pot fer alguna cosa. Amb un
objecte (`{% mode_consulta activity %}`), també compta l'abast: «les seves activitats».

`SCREENS` és l'únic lloc on es diu quins permisos obren i toquen cada pantalla. Una pantalla que no
hi és no porta mai l'etiqueta: les que ningú no pot canviar (informes, registre) i les que només
s'obren amb el permís d'edició. És informació, no el control: cada vista i cada servei tornen a
comprovar el permís."""

from django import template
from django.template.loader import render_to_string
from django.utils.translation import gettext as _

from apps.core import permissions
from apps.core.business_settings import permission_code, section_code
from apps.core.models import Role, RolePermission, Setting
from apps.core.permission_catalog import READ_ONLY_SCOPES
from apps.core.permissions import active_role_codes, has_perm, request_permissions

register = template.Library()

_REQUESTS = "members.requests.view"  # P3a
_PLACES = ("activities.places.view", ("activities.places.manage",))  # AC21, AC22
_CENTRES = ("equipment.centres.manage", ("equipment.centres.manage",))  # MT8
_TYPES = ("settings.section.members", ("settings.edit.members.membership_types",))
_TEXTS = ("core.legal_texts.publish", ("core.legal_texts.publish",))  # M12
_SECTION = "settings.section.{section}"

# Pantalla → (permís que l'obre, permisos que hi fan algun canvi). Un parell de permisos vol dir que
# calen tots dos alhora. Una prova obre cada pantalla sense cap d'aquests permisos i amb tots els
# altres, i falla si encara hi queda un botó: una acció nova s'ha d'afegir aquí.
SCREENS = {
    "legal_texts": _TEXTS,
    "legal_text_detail": _TEXTS,
    "settings_section": (_SECTION, (_SECTION,)),  # i els dels valors de l'apartat: `_codes`
    "setting_detail": (_SECTION, (_SECTION,)),  # i el del valor: `_codes`
    "membership_types": _TYPES,
    "membership_type_edit": _TYPES,
    "member_detail": (
        "members.list",
        (
            "members.edit",
            ("members.list", "members.edit_join_date"),  # P4 sencer: amb dades mínimes, no surt
            "members.requests.resolve_change",
            "members.licence_record.manage",
            "members.card.revoke",
            "members.fees.exempt",
            "members.fees.edit_instalments",
            "licences.declare_existing",
            "licences.documents",
            "core.people.manage",
            "core.gdpr.handle",
            "core.gdpr.register_in_person",
            (
                "members.fees.view",
                "core.charges.record_manual",
            ),  # sense P10, la fitxa no diu quotes
            ("members.fees.view", "payments.resend"),
            "activities.certifications.manage",
        ),
    ),
    "join_requests": (_REQUESTS, ("members.requests.approve_join",)),
    "join_request_detail": (_REQUESTS, ("members.requests.approve_join",)),
    "member_requests": (
        _REQUESTS,
        ("members.requests.resolve_change", "members.requests.cancel_supplement"),
    ),
    "member_request_detail": (
        _REQUESTS,
        (
            "members.requests.resolve_change",
            "members.requests.cancel_supplement",
            "members.fees.generate",
        ),
    ),
    "fees": (
        "members.fees.view",
        ("members.unpaid.mark", "members.fees.generate", "core.charges.record_manual"),
    ),
    "places": _PLACES,
    "place_detail": _PLACES,
    "equipment_centre_prices": _PLACES,
    "person_certifications": (
        "activities.certifications.manage",
        ("activities.certifications.manage",),
    ),
    "activity_environment": (
        "activities.environment.manage",
        ("activities.environment.manage", "activities.manage"),  # AC7 comenta al fil (ENC-146)
    ),
    "activity_participants": (
        "activities.participants.view",
        (
            "activities.enrol_in_person",
            "activities.waitlist.manage",
            "activities.requirements.accept",
            "activities.certifications.manage",
            "core.charges.record_manual",
        ),
    ),
    "equipment_types": (  # ENC-152: tipus (MT8) i cost i preu d'ús (VC-28)
        "equipment.centres.manage",
        ("equipment.centres.manage", "settings.edit.equipment.usage_rates"),
    ),
    "equipment_centres": _CENTRES,
    "equipment_centre": _CENTRES,
    "equipment_activity_assignments": (
        "equipment.participants.view",
        (
            "equipment.assignments.manage",
            "equipment.rentals.adhoc",
            "equipment.rental_lists.manage",
            "equipment.actual_quantities",
            "equipment.centres.manage",  # «Costos i preus» (ENC-151 b)
            "settings.edit.equipment.usage_rates",
        ),
    ),
    "treasury_accounts": ("treasury.view", ("treasury.transfer", "treasury.cash_count")),
    "treasury_movements": ("treasury.view", ("treasury.reverse",)),
    "treasury_reconciliation": (
        "treasury.view",
        ("treasury.reconcile", "treasury.exclude", "core.bank_statement.import"),
    ),
    "treasury_review": (
        "treasury.review",
        ("treasury.review", "treasury.reconcile", "treasury.exclude"),
    ),
    "payments_mandates": (
        "payments.mandates.view",
        (("payments.mandates.view", "payments.mandates.revoke"),),  # amb «Cons.», cap mandat
    ),
    "payments_campaign": ("payments.mandates.view", ("payments.campaign.send",)),
    "licences": (
        "licences.list",
        (
            "licences.file",
            "licences.cancel",
            "licences.declare_existing",
            "licences.import_m01",
            "core.charges.record_manual",
        ),
    ),
    "licence_documents": ("licences.documents", ("licences.documents",)),
    "licences_prices": ("licences.prices", ("licences.prices",)),
    "activity_margin": (
        "expenses.margin.view",
        ("expenses.planned_costs", "expenses.margin.close_activity", "payments.refund"),
    ),
    "grants": ("grants.view", ("grants.calls.manage",)),
    "grant_call": (
        "grants.view",
        ("grants.calls.manage", "grants.eligibility", "grants.applications.prepare"),
    ),
    "grant_application": (
        "grants.view",
        (
            "grants.applications.prepare",
            "grants.applications.resolve",
            "grants.applications.amendments",
            "grants.income",
            "grants.justification",
            "grants.applications.close",
            "grants.applications.undo",
        ),
    ),
    "grant_justification": (
        "grants.justification",
        (("grants.justification", "grants.documents.open"),),  # AJ7 amb edició i AJ12
    ),
}


def _codes(match) -> tuple[str, list[tuple[str, ...]]] | None:
    """El permís que obre la pantalla de la petició i els grups de permisos que hi fan canvis."""
    if match is None or match.namespace != "administration" or match.url_name not in SCREENS:
        return None
    view, actions = SCREENS[match.url_name]
    groups = [(action,) if isinstance(action, str) else action for action in actions]
    if view == _SECTION:
        section, key = match.kwargs["section"], match.kwargs.get("key")
        keys = Setting.objects.filter(module=section).values_list("key", flat=True)
        if not keys:
            return None  # un apartat sense cap valor: no hi ha res a canviar
        view = section_code(section)
        # Un valor sense permís propi al catàleg només el toca qui té «Sí» a l'apartat.
        own = {permission_code(k) for k in ([key] if key else keys)}
        groups = [(view,), *((code,) for code in sorted(own) if code in permissions.CATALOG)]
    return view, groups


def _who(view, groups, account) -> list[str]:
    """Els rols que, amb la matriu d'ara, obren la pantalla i hi poden fer algun canvi. Els del
    mateix compte no hi surten: si un només ho pot fer en allò que porta, no és aquest cas."""
    wanted = {code: permissions.CATALOG[code] for code in {view, *(c for g in groups for c in g)}}
    cells = [
        (role, code, scope)
        for role, code, scope in RolePermission.objects.filter(
            permission_code__in=wanted, role__is_management=True
        ).values_list("role__code", "permission_code", "scope")
        # Com el motor: una fila que no val, o d'un permís protegit, no dona res.
        if scope in wanted[code].allowed_scopes and not wanted[code].protected
    ]
    cells += [
        (role, code, scope)
        for code, permission in wanted.items()
        if permission.protected
        for role, scope in permission.initial.items()
    ]
    opens = {role for role, code, _scope in cells if code == view}
    edits = {(role, code) for role, code, scope in cells if scope not in READ_ONLY_SCOPES}
    can = {role for role in opens if any(all((role, c) in edits for c in g) for g in groups)}
    return sorted(str(Role.Code(role).label) for role in can - active_role_codes(account))


@register.simple_tag(takes_context=True)
def mode_consulta(context, obj=None):
    request = context.get("request")
    codes = _codes(getattr(request, "resolver_match", None))
    if codes is None:
        return ""
    view, groups = codes
    perms = request_permissions(request)

    def holds(code):
        return has_perm(request.user, code, obj, write=True, permissions=perms)

    if any(all(map(holds, group)) for group in groups):
        return ""
    text = _("Pots mirar aquesta pantalla, però no canviar-hi res.")
    if roles := _who(view, groups, request.user):
        text += " " + _("Hi poden fer canvis: %(roles)s.") % {"roles": ", ".join(roles)}
    return render_to_string("core/_mode_consulta.html", {"text": text})
