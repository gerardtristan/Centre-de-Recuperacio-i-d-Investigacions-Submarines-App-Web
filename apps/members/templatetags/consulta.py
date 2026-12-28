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

# Pantalla → (permís que l'obre, permisos que hi fan algun canvi).
SCREENS = {
    "legal_texts": _TEXTS,
    "legal_text_detail": _TEXTS,
    "settings_section": (_SECTION, (_SECTION,)),  # i els dels valors de l'apartat: `_codes`
    "setting_detail": (_SECTION, (_SECTION, "settings.edit.{key}")),
    "membership_types": _TYPES,
    "membership_type_edit": _TYPES,
    "member_detail": (
        "members.list",
        (
            "members.edit",
            "members.edit_join_date",
            "members.requests.resolve_change",
            "members.licence_record.manage",
            "members.card.revoke",
            "members.fees.exempt",
            "members.fees.edit_instalments",
            "licences.declare_existing",
            "core.people.manage",
            "core.gdpr.handle",
            "core.gdpr.register_in_person",
            "core.charges.record_manual",
            "payments.resend",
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
        ("activities.environment.manage",),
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
    "equipment_types": _CENTRES,
    "equipment_centres": _CENTRES,
    "equipment_centre": _CENTRES,
    "equipment_usage_rates": (
        "settings.section.equipment",
        ("settings.edit.equipment.usage_rates",),
    ),
    "equipment_activity_assignments": (
        "equipment.participants.view",
        (
            "equipment.assignments.manage",
            "equipment.rentals.adhoc",
            "equipment.rental_lists.manage",
            "equipment.actual_quantities",
        ),
    ),
    "treasury_accounts": ("treasury.view", ("treasury.transfer", "treasury.cash_count")),
    "treasury_movements": ("treasury.view", ("treasury.reverse",)),
    "treasury_reconciliation": ("treasury.view", ("treasury.reconcile", "treasury.exclude")),
    "treasury_review": (
        "treasury.review",
        ("treasury.review", "treasury.reconcile", "treasury.exclude"),
    ),
    "payments_mandates": ("payments.mandates.view", ("payments.mandates.revoke",)),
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
    "grant_justification": ("grants.justification", ("grants.justification",)),
}


def _codes(match) -> tuple[str, list[str]] | None:
    """El permís que obre la pantalla de la petició i els que hi fan canvis."""
    if match is None or match.namespace != "administration" or match.url_name not in SCREENS:
        return None
    view, actions = SCREENS[match.url_name]
    actions = [code.format(**match.kwargs) for code in actions]
    if match.url_name == "settings_section":
        keys = Setting.objects.filter(module=match.kwargs["section"]).values_list("key", flat=True)
        if not keys:
            return None  # un apartat sense cap valor: no hi ha res a canviar
        actions += [f"settings.edit.{key}" for key in keys]
    # Un valor sense permís propi només el toca qui té «Sí» a l'apartat.
    return view.format(**match.kwargs), [code for code in actions if code in permissions.CATALOG]


def _who(view, actions, account) -> list[str]:
    """Els rols que, amb la matriu d'ara, obren la pantalla i hi poden fer algun canvi. Els del
    mateix compte no hi surten: si un només ho pot fer en allò que porta, no és aquest cas."""
    held: dict[str, set[str]] = {}
    can: set[str] = set()
    rows = RolePermission.objects.filter(
        permission_code__in=[view, *actions], role__is_management=True
    )
    for role, code, scope in rows.values_list("role__code", "permission_code", "scope"):
        if scope not in permissions.CATALOG[code].allowed_scopes:
            continue  # com el motor: una fila que no val no dona res
        held.setdefault(role, set()).add(code)
        if code in actions and scope not in READ_ONLY_SCOPES:
            can.add(role)
    can = {role for role in can if view in held[role]} - active_role_codes(account)
    return sorted(str(Role.Code(role).label) for role in can)


@register.simple_tag(takes_context=True)
def mode_consulta(context, obj=None):
    request = context.get("request")
    codes = _codes(getattr(request, "resolver_match", None))
    if codes is None:
        return ""
    view, actions = codes
    perms = request_permissions(request)
    if any(has_perm(request.user, c, obj, write=True, permissions=perms) for c in actions):
        return ""
    text = _("Pots mirar aquesta pantalla, però no canviar-hi res.")
    if roles := _who(view, actions, request.user):
        text += " " + _("Hi poden fer canvis: %(roles)s.") % {"roles": ", ".join(roles)}
    return render_to_string("core/_mode_consulta.html", {"text": text})
