"""Consulta del registre d'activitat (T-M01-07b; HU-14, CA-14.3, checklist C8).

- M6 (`core.audit.view`) hi veu totes les entrades; P20 (`members.audit.view`), només les de
  dades de socis: accions «members.*» (decisió del responsable, 05/11/2026) i, des de la 072
  (Q-079), els canvis de perfil de la persona d'un soci; AJ11 (`grants.audit.view`, ENC-032),
  només les dels ajuts: accions «grants.*». Amb P20 i AJ11, les dues parts; sense cap dels tres,
  «no trobat». L'abast s'aplica a la consulta abans de cap filtre ni pàgina.
- Només lectura: només GET; l'únic formulari és el dels filtres, amb GET.
- Els valors dels camps amb permís de camp (C1, C2) surten emmascarats si el lector no té
  aquell permís; l'adreça IP només la veu qui té M6 (decisions del 05/11/2026).
"""

import re
from datetime import datetime, time, timedelta

from django import forms
from django.apps import apps
from django.core.exceptions import FieldDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.utils.text import capfirst
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .. import business_settings, consents, permission_matrix
from ..audit import Action as A
from ..charges import euros
from ..models import AuditEntry, Person, Setting
from ..permissions import has_perm, request_permissions

ALL_ENTRIES = "core.audit.view"  # M6
MEMBER_ENTRIES = "members.audit.view"  # P20
GRANT_ENTRIES = "grants.audit.view"  # AJ11
MEMBER_ACTION_PREFIX = "members."
GRANT_ACTION_PREFIX = "grants."
PER_PAGE = 50
HIDDEN = _("ocult")

# Accions en paraules (P1-2b). shortcut: les que no hi són surten amb la clau; s'hi afegeixen a
# mesura que surtin al registre, o cada mòdul hi registrarà les seves si en calen moltes més.
ACTION_LABELS = {
    A.LOGIN_SUCCEEDED: _("Ha entrat"),
    A.LOGIN_FAILED: _("Entrada fallida"),
    A.ACCOUNT_LOCKED: _("Compte bloquejat per intents"),
    A.IP_BLOCKED: _("Adreça bloquejada per intents"),
    A.LOGOUT: _("Ha sortit"),
    A.TOTP_ENROLLED: _("Ha activat el doble factor"),
    A.TOTP_RESET: _("Doble factor restablert"),
    A.TOTP_DISABLED: _("Doble factor desactivat"),
    A.RESET_NOTICE: _("Avís de restabliment enviat"),
    A.RECOVERY_CODE_USED: _("Ha fet servir un codi de recuperació"),
    A.EMAIL_VERIFIED: _("Correu verificat"),
    A.LOGIN_EMAIL_CHANGED: _("Correu d'entrada canviat"),
    A.EMAIL_LINK_SENT: _("Enllaç d'entrada enviat"),
    A.EMAIL_LINK_LIMITED: _("Enllaç d'entrada limitat"),
    A.PASSWORD_RESET: _("Contrasenya restablerta"),
    A.PASSWORD_RESET_BY_ADMIN: _("Contrasenya restablerta per un administrador"),
    A.PASSWORD_CHANGED: _("Contrasenya canviada"),
    A.ROLE_ASSIGNED: _("Rol assignat"),
    A.ROLE_REMOVED: _("Rol retirat"),
    A.PERMISSION_CHANGED: _("Permís canviat"),
    A.ADMIN_ACCOUNT_DISABLED: _("Compte d'administrador desactivat"),
    A.ADMIN_ACCOUNT_CREATED: _("Compte d'administrador creat"),
    A.ADMIN_ACCOUNT_ACTIVATED: _("Compte d'administrador activat en el primer accés"),
    A.FILE_URL_ISSUED: _("Enllaç a un fitxer"),
    A.FILE_DELETED: _("Fitxer esborrat"),
    A.FILE_OPENED: _("Fitxer obert"),
    A.FILE_MOVED: _("Fitxer mogut"),
    A.EMAIL_LIMIT_ALERT: _("Avís del límit diari de correus"),
    A.CLUBER_PREVIEW: _("Importació de Cluber: vista prèvia"),
    A.CLUBER_IMPORT_CONFIRMED: _("Importació de Cluber confirmada"),
    A.BANK_STATEMENT_PREVIEW: _("Extracte del banc: vista prèvia"),
    A.BANK_STATEMENT_CONFIRMED: _("Extracte del banc confirmat"),
    A.BANK_STATEMENT_UNDONE: _("Extracte del banc desfet"),
    A.JOIN_REQUEST_CREATED: _("Sol·licitud d'alta"),
    A.JOIN_REQUEST_LIMITED: _("Sol·licitud d'alta limitada"),
    A.MEMBERS_EXPORTED: _("Llista de socis exportada"),
    A.PROFILE_UPDATED: _("Perfil actualitzat pel soci"),
    A.ERASURE_REQUESTED: _("Esborrat de dades demanat"),
    A.ERASURE_APPROVED: _("Esborrat de dades aprovat"),
    A.ERASURE_REJECTED: _("Esborrat de dades rebutjat"),
    A.ERASURE_EXECUTED: _("Dades esborrades"),
    A.ERASURE_OWN_REJECTED: _("Esborrat propi rebutjat"),
    A.EXPORT_REQUESTED: _("Còpia de les dades demanada"),
    A.ACCOUNT_DISABLED_BY_ERASURE: _("Compte desactivat per l'esborrat"),
    A.PERSONAL_AREA_NOT_FOUND: _("Accés a una fitxa d'un altre soci"),
    "persons.updated": _("Dades de la persona canviades"),
    "members.member_created": _("Soci creat"),
    "members.status_changed": _("Estat del soci canviat"),
    "members.type_changed": _("Tipus de soci canviat"),
    "members.join_request.approved": _("Alta aprovada"),
    "members.join_request.rejected": _("Alta rebutjada"),
    "members.card.issued": _("Carnet emès"),
    "members.card.revoked": _("Carnet revocat"),
    "members.fee.generated": _("Quota generada"),
    "charges.created": _("Càrrec creat"),
    "charges.status_changed": _("Estat del càrrec canviat"),
    "settings.changed": _("Ajust canviat"),
    "settings.change_denied": _("Canvi d'ajust denegat"),
    # AJ11 (ENC-032): les dels ajuts, per a qui només veu aquesta part.
    "grants.call_created": _("Convocatòria d'ajut creada"),
    "grants.call_changed": _("Convocatòria d'ajut canviada"),
    "grants.call_copied": _("Convocatòria d'ajut copiada"),
    "grants.eligibility_reviewed": _("Elegibilitat d'un ajut revisada"),
    "grants.application_created": _("Sol·licitud d'ajut creada"),
    "grants.application_copied": _("Sol·licitud d'ajut copiada"),
    "grants.application_transitioned": _("Estat d'una sol·licitud d'ajut canviat"),
    "grants.document_changed": _("Document d'una sol·licitud d'ajut canviat"),
    "grants.responsible_changed": _("Responsable d'un ajut canviat"),
    "grants.expense_linked": _("Despesa lligada a un ajut"),
    "grants.expense_unlinked": _("Despesa donada de baixa d'un ajut"),
    "grants.requirement_recorded": _("Requeriment d'un ajut apuntat"),
    "grants.requirement_answered": _("Requeriment d'un ajut contestat"),
    "grants.requirement_due_changed": _("Termini d'un requeriment canviat"),
    "grants.justification_extension_set": _("Pròrroga de la justificació apuntada"),
    "grants.package_built": _("Paquet de justificació generat"),
    "grants.package_sent": _("Paquet de justificació enviat"),
    "grants.reminder_sent": _("Avís d'un ajut enviat"),
    "website.page_review_requested": _("Revisió d'una pàgina demanada"),
    "website.page_published": _("Pàgina publicada"),
    "website.page_retired": _("Pàgina retirada"),
    "website.page_recovered": _("Pàgina recuperada"),
    "website.page_details_changed": _("Títol o adreça d'una pàgina canviats"),
    "website.subscribers_exported": _("Llista de subscriptors exportada"),
    "website.newsletter_moved": _("Butlletí canviat a l'adreça nova del compte"),
    "website.chrome_saved": _("Menú i peu de la web desats"),
}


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


# ENC-044: com es llegeixen els camps del registre que no són cap camp del model de l'objecte.
_FIELD_LABELS = {
    "allocations": _("Repartiment entre activitats (cèntims)"),
    "charges": _("Càrrecs"),
    "documents": _("Documents"),
    "editor": _("Compte que pot editar la pàgina"),
    "includes_first_licence": _("Inclou la primera llicència"),
    "name": _("Nom"),
    "permission": _("Permís"),
    "price_member_cents": _("Preu de soci"),
    "price_non_member_cents": _("Preu de no soci"),
    "price_version": _("Versió del preu"),
    "programme_blocks": _("Blocs del programa"),
    "publish": _("Publicació programada"),
    "refund": _("Devolució"),
    "reinforcement_price_cents": _("Preu del reforç"),
    "retire": _("Retirada programada"),
    "revision": _("Revisió"),
    "role": _("Rol"),
    "settlement": _("Liquidació"),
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
    name = name or _FIELD_LABELS.get(field)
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


class AuditFilterForm(forms.Form):
    date_from = forms.DateField(
        label=_("Des del dia"), required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    date_to = forms.DateField(
        label=_("Fins al dia"), required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    account = forms.CharField(
        label=_("Compte"),
        required=False,
        max_length=254,
        help_text=_("Nom d'usuari o correu d'entrada, complet."),
    )
    action = forms.ChoiceField(label=_("Acció"), required=False)
    target_type = forms.ChoiceField(label=_("Tipus d'objecte"), required=False)
    target_id = forms.CharField(
        label=_("Identificador de l'objecte"), required=False, max_length=64
    )

    def __init__(self, data, *, visible):
        super().__init__(data)
        # Només els valors que el lector ja pot veure: un valor manipulat és «opció no vàlida».
        for name, label in (("action", action_label), ("target_type", target_label)):
            values = visible.exclude(**{name: ""}).order_by(name).values_list(name, flat=True)
            choices = [(v, label(v)) for v in values.distinct()]
            self.fields[name].choices = [("", _("Totes"))] + choices

    def clean(self):
        data = super().clean()
        start, end = data.get("date_from"), data.get("date_to")
        if start and end and start > end:
            self.add_error("date_to", _("Ha de ser igual o posterior a «Des del dia»."))
        return data


def _start_of(day):
    # Dies de calendari a l'hora local, calculats aquí i no a la base de dades.
    return timezone.make_aware(datetime.combine(day, time.min))


def _filter(entries, data):
    if data.get("date_from"):
        entries = entries.filter(created_at__gte=_start_of(data["date_from"]))
    if data.get("date_to"):
        entries = entries.filter(created_at__lt=_start_of(data["date_to"] + timedelta(days=1)))
    if data.get("account"):
        entries = entries.filter(actor_account__login__iexact=data["account"].strip())
    if data.get("action"):
        entries = entries.filter(action=data["action"])
    if data.get("target_type"):
        entries = entries.filter(target_type=data["target_type"])
    if data.get("target_id"):
        entries = entries.filter(target_id=data["target_id"].strip())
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
        "field": _field_label(entry.target_type, entry.field, settings),
        "old": HIDDEN if hidden and entry.old_value is not None else old,
        "new": HIDDEN if hidden and entry.new_value is not None else new,
        "ip": entry.ip_address if show_ip else None,
    }


@never_cache
@require_GET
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

    form = AuditFilterForm(request.GET or None, visible=visible)
    data = {}
    if form.is_bound:
        form.is_valid()  # els camps vàlids filtren; els no vàlids surten com a error i no filtren
        data = form.cleaned_data
    entries = _filter(visible, data).select_related("actor_account", "actor_person")
    page = Paginator(entries.order_by("-created_at", "-id"), PER_PAGE).get_page(
        request.GET.get("pagina")
    )
    settings = Setting.objects.in_bulk({e.field for e in page}, field_name="key")
    rows = [_row(e, perms=perms, user=user, show_ip=show_ip, settings=settings) for e in page]
    context = {
        "form": form,
        "page": page,
        "rows": rows,
        "show_ip": show_ip,
        "members": members,
        "grants": grants,
    }
    return render(request, "core/audit_log.html", context)
