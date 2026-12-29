"""Consulta del registre d'activitat (T-M01-07b; HU-14, CA-14.3, checklist C8).

- M6 (`core.audit.view`) hi veu totes les entrades; P20 (`members.audit.view`), només les de
  dades de socis: accions «members.*» (decisió del responsable, 05/11/2026) i, des de la 072
  (Q-079), els canvis de perfil de la persona d'un soci; AJ11 (`grants.audit.view`, ENC-032),
  només les dels ajuts: accions «grants.*». Amb P20 i AJ11, les dues parts; sense cap dels tres,
  «no trobat». L'abast s'aplica a la consulta abans de cap filtre ni pàgina.
- Només lectura: l'únic formulari és la barra comuna dels llistats (ENC-121), i el POST només porta
  el text buscat. Es busca pel nom de l'acció i pel compte, que surten a totes les files, i dins de
  l'abast. Mai pels valors, el motiu, l'adreça IP ni el nom de la persona.
- Els valors dels camps amb permís de camp (C1, C2) surten emmascarats si el lector no té
  aquell permís; l'adreça IP només la veu qui té M6 (decisions del 05/11/2026).
"""

import re
import unicodedata
from datetime import datetime, time, timedelta

from django import forms
from django.apps import apps
from django.core.exceptions import FieldDoesNotExist
from django.db.models import Q
from django.http import Http404
from django.utils import timezone
from django.utils.text import capfirst
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .. import business_settings, consents, permission_matrix
from ..audit_labels import ACTION_LABELS
from ..charges import euros
from ..listing import Listing, ListingForm, by_label, fold, matches, words_of
from ..models import AuditEntry, Person, Setting
from ..permissions import has_perm, request_permissions

ALL_ENTRIES = "core.audit.view"  # M6
MEMBER_ENTRIES = "members.audit.view"  # P20
GRANT_ENTRIES = "grants.audit.view"  # AJ11
MEMBER_ACTION_PREFIX = "members."
GRANT_ACTION_PREFIX = "grants."
HIDDEN = _("ocult")


def action_label(action: str) -> str:
    return ACTION_LABELS.get(action, action)


def target_label(target_type: str) -> str:
    """«core.setting» → «Ajust», amb el nom del model; un tipus desconegut, tal com és."""
    try:
        return capfirst(apps.get_model(target_type)._meta.verbose_name)
    except (LookupError, ValueError):
        return target_type


# Camps del registre que no són cap camp del model de l'objecte: d'on surten els noms.
_CHOICES_FROM = {
    ("accounts.account", "role"): ("core.role", "code"),
    ("licences.licence", "refund"): ("licences.licencerefundproposal", "status"),
    ("website.page", "publish"): ("website.scheduledaction", "status"),
    ("website.page", "retire"): ("website.scheduledaction", "status"),
}


# ENC-044 i ENC-050: com es llegeixen els camps del registre que no són cap camp del model de
# l'objecte, o que hi són sense nom.
_FIELD_LABELS = {
    "allocations": _("Repartiment entre activitats (cèntims)"),
    "charges": _("Càrrecs"),
    "documents": _("Documents"),
    "editor": _("Compte que pot editar la pàgina"),
    "includes_first_licence": _("Inclou la primera llicència"),
    "material_cost_cents": _("Cost de material previst"),  # fins a l'ENC-149
    "name": _("Nom"),
    "number": _("Número"),
    "permission": _("Permís"),
    "price_member_cents": _("Preu de soci"),
    "price_non_member_cents": _("Preu no soci"),
    "price_version": _("Versió del preu"),
    "programme_blocks": _("Blocs del programa"),
    "publish": _("Publicació programada"),
    "refund": _("Devolució"),
    "reinforcement_price_cents": _("Preu del reforç"),
    "retire": _("Retirada programada"),
    "revision": _("Revisió"),
    "role": _("Rol"),
    "settlement": _("Liquidació"),
    "status": _("Estat"),
    "usual_centre": _("Centre habitual"),
    "version": _("Versió"),
}
_CENTS = re.compile(r" (\(cèntims\)|en cèntims)$")  # l'import surt en euros


def _model_field(target_type: str, field: str):
    try:
        return apps.get_model(target_type)._meta.get_field(field)
    except (LookupError, ValueError, FieldDoesNotExist):
        return None


def _field_label(target_type: str, field: str, settings) -> str:
    """«status» → «Estat»: el nom del camp del model o de l'ajust. Sense nom, el camp tal com és."""
    if target_type == "core.setting":
        return business_settings.setting_label(field) if field in settings else field
    if field.startswith("consent:"):
        kind = consents.LABELS.get(field.removeprefix("consent:"))
        return _("Consentiment: %(kind)s") % {"kind": kind} if kind else field
    name = getattr(_model_field(target_type, field), "verbose_name", None)
    if not name or name == field.replace("_", " "):  # sense nom, Django hi posa el del camp
        name = _FIELD_LABELS.get(field, name)
    if not name:
        return field
    return capfirst(_CENTS.sub("", str(name)) if field.endswith("_cents") else name)


def _choices(target_type: str, field: str) -> dict:
    """ENC-038: els noms dels codis que guarda l'entrada (`choices` del model o abasts de la
    matriu). Buit si no en té: el valor surt tal com es va desar."""
    if field == "permission":
        return permission_matrix.SCOPE_LABELS
    if field.startswith("consent:"):
        source = ("core.consent", "action")
    else:
        source = _CHOICES_FROM.get((target_type, field), (target_type, field))
    return dict(getattr(_model_field(*source), "flatchoices", ()))


def _value(value, target_type: str, field: str, settings):
    """Un valor del registre, tal com es llegeix: noms, euros i llistes (ENC-038 i ENC-044). El
    que no se sap interpretar surt tal com es va desar."""
    if isinstance(value, bool):
        return _("Sí") if value else _("No")
    if value is not None and target_type == "core.setting" and field in settings:
        return business_settings.display_value(settings[field], value)
    if isinstance(value, dict):
        parts = []
        for name, inner in value.items():
            shown = _value(inner, target_type, name, settings)
            label = _field_label(target_type, name, settings)
            parts.append(f"{label}: {'—' if shown in (None, '') else shown}")
        return "; ".join(parts)
    if isinstance(value, list):
        return ", ".join(str(_value(v, target_type, field, settings)) for v in value) or None
    if isinstance(value, int) and field.endswith("_cents"):
        return euros(value)
    return _choices(target_type, field).get(value, value) if isinstance(value, str) else value


# Camps amb permís de camp: el valor només el veu qui té el permís (C1, C2).
_FIELD_PERMISSIONS = {
    "birth_date": "members.field.birth_date",
    "address": "members.field.identity",
    "id_document_type": "members.field.identity",
    "id_document_number": "members.field.identity",
    # Representant d'un menor en una sol·licitud d'alta (068): com el document del soci (C2).
    # Avui cap entrada no els porta; si la T-M01-14 o la T-M01-22 els registren, ja surten ocults.
    "guardian_first_name": "members.field.identity",
    "guardian_last_name": "members.field.identity",
    "guardian_id_document_type": "members.field.identity",
    "guardian_id_document_number": "members.field.identity",
    "guardian_email": "members.field.identity",  # T-M01-41
    "guardian_phone": "members.field.identity",
}


def _field_permission(field: str) -> str | None:
    if field.startswith("consent:"):  # consentiments d'altres (C2)
        return "members.field.identity"
    return _FIELD_PERMISSIONS.get(field)


class AuditFilterForm(ListingForm):
    action = forms.ChoiceField(label=_("Acció"), required=False)
    target_type = forms.ChoiceField(label=_("Tipus d'objecte"), required=False)
    target_id = forms.CharField(
        label=_("Identificador de l'objecte"), required=False, max_length=64
    )

    def __init__(self, request, *, visible):
        super().__init__(request, search_label=_("Acció o compte"), date_label=_("Data"))
        # Només els valors que el lector ja pot veure: un valor manipulat és «opció no vàlida».
        for name, label in (("action", action_label), ("target_type", target_label)):
            values = visible.exclude(**{name: ""}).order_by(name).values_list(name, flat=True)
            choices = [(v, label(v)) for v in values.distinct()]
            # Pel nom, que és el que es llegeix (ENC-046); NFKD: «Últims» va amb la U.
            choices.sort(key=lambda c: unicodedata.normalize("NFKD", str(c[1])).casefold())
            self.fields[name].choices = [("", _("Totes"))] + choices


def _start_of(day):
    # Dies de calendari a l'hora local, calculats aquí i no a la base de dades.
    return timezone.make_aware(datetime.combine(day, time.min))


def _filter(entries, data, actions):
    if data.get("des_de"):
        entries = entries.filter(created_at__gte=_start_of(data["des_de"]))
    if data.get("fins_a"):
        entries = entries.filter(created_at__lt=_start_of(data["fins_a"] + timedelta(days=1)))
    if data.get("action"):
        entries = entries.filter(action=data["action"])
    if data.get("target_type"):
        entries = entries.filter(target_type=data["target_type"])
    if data.get("target_id"):
        entries = entries.filter(target_id=data["target_id"].strip())
    if data.get("q"):
        # El nom de l'acció es mira aquí: a la consulta, cada paraula repetiria tots els noms.
        names = [(code, fold(label)) for code, label in actions]
        found = Q() if words_of(data["q"]) else Q(pk__in=[])
        for word in words_of(data["q"]):
            codes = [code for code, name in names if fold(word) in name]
            found &= Q(action__in=codes) | matches(word, "actor_account__login")
        entries = entries.filter(found)
    return entries


# Q-079, opció 1 (072): P20 també veu els canvis de perfil de la persona d'un soci, fets per la
# secretaria (`persons.updated`, T-M01-15b) o pel soci (`persons.profile_updated`, T-M01-16). Els
# camps protegits continuen ocults sense el permís de camp (`_row`).
PROFILE_ACTIONS = ("persons.updated", "persons.profile_updated")


def _member_profile_changes():
    people = Person.objects.filter(member__isnull=False).values_list("pk", flat=True)
    return Q(
        action__in=PROFILE_ACTIONS,
        target_type="core.person",
        target_id__in=[str(pk) for pk in people],
    )


def _row(entry, *, perms, user, show_ip, settings):
    code = _field_permission(entry.field)
    hidden = code is not None and not has_perm(user, code, permissions=perms)
    old, new = (
        _value(value, entry.target_type, entry.field, settings)
        for value in (entry.old_value, entry.new_value)
    )
    return {
        "entry": entry,
        "action": action_label(entry.action),
        "target": target_label(entry.target_type),
        # ENC-164: un camp que és una dada del club porta el nom que tenia aquell dia.
        "field": entry.details.get("field_label")
        or _field_label(entry.target_type, entry.field, settings),
        "old": HIDDEN if hidden and entry.old_value is not None else old,
        "new": HIDDEN if hidden and entry.new_value is not None else new,
        "ip": entry.ip_address if show_ip else None,
    }


@never_cache
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-121)
def audit_log_view(request):
    perms = request_permissions(request)
    user = request.user
    show_ip = has_perm(user, ALL_ENTRIES, permissions=perms)
    members = has_perm(user, MEMBER_ENTRIES, permissions=perms)
    grants = has_perm(user, GRANT_ENTRIES, permissions=perms)
    if show_ip:
        visible = AuditEntry.objects.all()
    elif members or grants:
        part = Q(action__startswith=GRANT_ACTION_PREFIX) if grants else Q()
        if members:
            part |= Q(action__startswith=MEMBER_ACTION_PREFIX) | _member_profile_changes()
        visible = AuditEntry.objects.filter(part)
    else:
        raise Http404

    form = AuditFilterForm(request, visible=visible)
    # El nom que es llegeix a la taula, només de les accions que el lector ja veu.
    actions = form.fields["action"].choices[1:]
    entries = _filter(visible, form.filters, actions)
    listing = Listing(
        request,
        form,
        entries.select_related("actor_account", "actor_person"),
        orders={"data": ["created_at"], "accio": [by_label("action", actions), "created_at"]},
        default="-data",
    )
    page = listing.page
    settings = Setting.objects.in_bulk({e.field for e in page}, field_name="key")
    rows = [_row(e, perms=perms, user=user, show_ip=show_ip, settings=settings) for e in page]
    context = {
        "rows": rows,
        "show_ip": show_ip,
        "members": members,
        "grants": grants,
    }
    return listing.render("core/audit_log.html", context)
