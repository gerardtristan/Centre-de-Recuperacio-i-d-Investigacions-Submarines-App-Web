"""Ajuts: sol·licitud, elegibilitat i transicions (M09-ajuts-5 a 8; T-M09A-03 i T-M09A-04). Cap
altra app escriu als models de `grants`. Cada servei comprova el permís (AJ1 a AJ13, T-M09-30) i
el de la Junta, només sobre les sol·licituds de què és responsable."""

from datetime import date, timedelta
from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Account
from apps.core import audit, files
from apps.core.models import AccountRole, Person, PrivateFile, Role
from apps.core.permissions import active_role_codes, has_perm
from apps.treasury.models import CostCentre

from .models import (
    ApplicationDocument,
    ApplicationTransition,
    DenialNote,
    GrantApplication,
    GrantCall,
    GrantCallDocument,
)

CALLS = "grants.calls.manage"  # AJ1
ELIGIBILITY = "grants.eligibility"  # AJ2
PREPARE = "grants.applications.prepare"  # AJ4
RESOLVE = "grants.applications.resolve"  # AJ5
CLOSE = "grants.applications.close"  # AJ8
UNDO = "grants.applications.undo"  # AJ9

APPLICATION_CREATED = "grants.application_created"
ELIGIBILITY_REVIEWED = "grants.eligibility_reviewed"
APPLICATION_TRANSITIONED = "grants.application_transitioned"
DOCUMENT_CHANGED = "grants.document_changed"
APPLICATION_COPIED = "grants.application_copied"
CALL_COPIED = "grants.call_copied"
RESPONSIBLE_CHANGED = "grants.responsible_changed"
CALL_CREATED = "grants.call_created"
CALL_CHANGED = "grants.call_changed"

# Qui pot ser responsable d'una sol·licitud (M09-ajuts-4; S-M09A-01): llista de rols, codi.
RESPONSIBLE_ROLES = frozenset({Role.Code.TREASURER, Role.Code.BOARD, Role.Code.ADMINISTRATOR})
S = GrantApplication.Status


class GrantError(ValidationError):
    """A la petició li falta alguna dada o en té alguna que no val."""


class EligibilityNotReviewed(GrantError):
    """RN-M09A-03: sense la revisió d'una persona, la sol·licitud no passa a «en preparació»."""


class InvalidTransition(GrantError):
    """RN-M09A-01: aquest canvi d'estat no és permès."""


class MissingDocuments(GrantError):
    """RN-M09A-02 (CA-M09A-05): falten documents requerits per marcar a punt."""


def require(by, code, obj=None) -> None:
    if not has_perm(by, code, obj, write=True):
        raise Http404


def _check_responsible(person) -> None:
    accounts = Account.objects.filter(person=person, kind=Account.Kind.ADMIN)
    if not any(RESPONSIBLE_ROLES & active_role_codes(account) for account in accounts):
        raise GrantError(_("El responsable ha de tenir el rol de tresorer, junta o administrador."))


def responsible_people():
    """Qui pot ser responsable d'una sol·licitud: persones amb un rol de `RESPONSIBLE_ROLES` en un
    compte d'administrador actiu (la mateixa regla que `_check_responsible`)."""
    return Person.objects.filter(
        pk__in=AccountRole.objects.filter(
            role__code__in=RESPONSIBLE_ROLES,
            role__is_management=True,
            removed_at__isnull=True,
            admin_account__kind=Account.Kind.ADMIN,
            admin_account__status=Account.Status.ACTIVE,
        ).values("admin_account__person_id")
    )


def orphan_applications():
    """Les sol·licituds no tancades el responsable de les quals ja no pot ser-ho (L-M09A-05)."""
    return (
        GrantApplication.objects.exclude(status=S.CLOSED)
        .exclude(responsible__in=responsible_people())
        .select_related("call", "responsible")
        .order_by("pk")
    )


def orphan_rows() -> list[dict]:
    """RN-RP-12 (T-RP-02b): `orphan_applications` per a «Sense responsable». L'enllaç va a la
    pantalla on es canvia (T-M09A-17, P-800)."""
    return [
        {
            "kind": gettext("Sol·licitud d'ajut"),
            "title": str(application.call),
            "status": application.get_status_display(),
            "responsible": str(application.responsible),
            "url": reverse("administration:grant_responsible", args=[application.pk]),
            "link": gettext("Canvia el responsable"),
        }
        for application in orphan_applications()
    ]


@transaction.atomic
def change_responsible(application, person, *, by, note: str = "") -> bool:
    """T-M09A-17 (P-800, RN-RP-12): canvia el responsable d'una sol·licitud no tancada. AJ4 sobre
    la sol·licitud (la Junta, només les seves); el nou ha de poder ser-ho. Queda al registre amb
    el valor anterior. Torna si ha canviat."""
    locked = GrantApplication.objects.select_for_update().get(pk=application.pk)
    require(by, PREPARE, locked)  # sobre la fila bloquejada: una còpia antiga no dona AJ4
    if locked.status == S.CLOSED:
        raise GrantError(_("Una sol·licitud tancada ja no canvia de responsable."))
    _check_responsible(person)
    if locked.responsible_id == person.pk:
        return False
    old = locked.responsible_id
    locked.responsible = person
    locked.save(update_fields=["responsible"])
    audit.record(
        RESPONSIBLE_CHANGED,
        actor=by,
        target=locked,
        field="responsible",
        old=old,
        new=person.pk,
        reason=note.strip(),
    )
    application.responsible = person
    return True


def _move(application, to_status, *, reason, by) -> None:
    """Un canvi d'estat: la transició (només INSERT), l'estat i el registre (RN-M09A-16)."""
    old = application.status
    ApplicationTransition.objects.create(
        application=application, from_status=old, to_status=to_status, reason=reason, actor=by
    )
    application.status = to_status
    application.save()
    audit.record(
        APPLICATION_TRANSITIONED,
        actor=by,
        target=application,
        field="status",
        old=old,
        new=to_status,
        reason=reason,
    )


@transaction.atomic
def create_application(
    call: GrantCall,
    *,
    responsible,
    department,
    by,
    cost_centre=None,
    amount_requested_cents=None,
) -> GrantApplication:
    """P-M09A-A, pas 2: sol·licitud «detectada» amb els documents requerits de la convocatòria."""
    application = GrantApplication(
        call=call,
        responsible=responsible,
        department=department,
        cost_centre=cost_centre,
        amount_requested_cents=amount_requested_cents,
        created_by=by,
    )
    require(by, PREPARE, application)
    _check_responsible(responsible)
    if amount_requested_cents is not None and (
        isinstance(amount_requested_cents, bool)
        or not isinstance(amount_requested_cents, int)
        or amount_requested_cents < 0
    ):
        raise GrantError(_("L'import ha de ser un enter de cèntims, zero o més."))
    if not department.active or (
        cost_centre is not None
        and not CostCentre.selectable().filter(pk=cost_centre.pk, department=department).exists()
    ):
        raise GrantError(_("Tria un departament actiu i un centre de cost seu."))
    application.save()
    ApplicationDocument.objects.bulk_create(
        ApplicationDocument(application=application, name=document.name)
        for document in call.documents.all()
    )
    audit.record(
        APPLICATION_CREATED,
        actor=by,
        target=application,
        details={"call": call.pk, "department": department.name},
    )
    return application


@transaction.atomic
def review_eligibility(call: GrantCall, *, status: str, notes: str, by) -> GrantCall:
    """P-M09A-B (RN-M09A-03, CA-M09A-04): una persona marca la convocatòria elegible o no, amb
    notes. Si no ho és, les sol·licituds detectades o en preparació es tanquen amb el motiu."""
    require(by, ELIGIBILITY)
    notes = (notes or "").strip()
    if status not in (GrantCall.Eligibility.ELIGIBLE, GrantCall.Eligibility.NOT_ELIGIBLE):
        raise GrantError(_("L'elegibilitat és «elegible» o «no elegible»."))
    if not notes:
        raise GrantError(_("Escriu per què és o no és elegible."))
    call = GrantCall.objects.select_for_update().get(pk=call.pk)
    old = call.eligibility_status
    call.eligibility_status, call.eligibility_notes = status, notes
    call.eligibility_reviewed_by, call.eligibility_reviewed_at = by, timezone.now()
    call.save()
    audit.record(
        ELIGIBILITY_REVIEWED,
        actor=by,
        target=call,
        field="eligibility_status",
        old=old,
        new=status,
        reason=notes,
    )
    if status == GrantCall.Eligibility.NOT_ELIGIBLE:
        reason = f"{_('No elegible')}: {notes}"
        for application in call.applications.select_for_update().filter(
            status__in=[S.DETECTED, S.PREPARING]
        ):
            application.closed_reason = reason
            _move(application, S.CLOSED, reason=reason, by=by)
    return call


# RN-M09A-01. Justificada (paquet, T-M09A-10) s'afegeix amb la seva tasca.
TRANSITIONS = {
    S.DETECTED: {S.PREPARING, S.CLOSED},
    S.PREPARING: {S.SUBMITTED, S.CLOSED},
    S.SUBMITTED: {S.GRANTED, S.DENIED},
    S.DENIED: {S.CLOSED},
    S.JUSTIFIED: {S.CLOSED},
}
# El permís de cada canvi, segons d'on surt (M09-ajuts-4).
PERMISSION_FROM = {S.SUBMITTED: RESOLVE, S.DENIED: CLOSE, S.JUSTIFIED: CLOSE}
EDITABLE_DOCUMENTS = (S.DETECTED, S.PREPARING)


def _date(value, label):
    if not isinstance(value, date):
        raise GrantError(_("Cal %(field)s.") % {"field": label})
    return value


@transaction.atomic
def transition(application, to_status, *, by, reason="", **data) -> GrantApplication:
    """`grants.transition` (M09-8). Presentar demana `submitted_on`, `submission_ref`,
    `amount_requested_cents` i tots els documents a punt; concedir, `amount_granted_cents`,
    `resolved_on` i `resolution_file`; denegar, la resolució i l'observació (`improvements` i
    el motiu); tancar sense presentar-la, el motiu."""
    application = (
        GrantApplication.objects.select_for_update().select_related("call").get(pk=application.pk)
    )
    old, reason = application.status, (reason or "").strip()
    require(by, PERMISSION_FROM.get(old, PREPARE), application)
    if to_status not in TRANSITIONS.get(old, ()):
        raise InvalidTransition(_("Aquest canvi d'estat no és permès."))
    call = application.call
    if to_status == S.PREPARING:
        if call.eligibility_status == GrantCall.Eligibility.PENDING:
            raise EligibilityNotReviewed(_("Primer cal revisar l'elegibilitat de la convocatòria."))
        if call.eligibility_status == GrantCall.Eligibility.NOT_ELIGIBLE:
            raise InvalidTransition(_("La convocatòria no és elegible."))
    elif to_status == S.SUBMITTED:
        _submit(application, call, data)
    elif to_status in (S.GRANTED, S.DENIED):
        _resolve(application, to_status, reason, data, by)
    elif old in EDITABLE_DOCUMENTS:  # tancar sense presentar-la
        if not reason:
            raise GrantError(_("Escriu per què no es presenta."))
        application.closed_reason = reason
    _move(application, to_status, reason=reason, by=by)
    return application


def _submit(application, call, data) -> None:
    submitted_on = _date(data.get("submitted_on"), _("la data de presentació"))
    ref = (data.get("submission_ref") or "").strip()
    amount = data.get("amount_requested_cents")
    if not ref or len(ref) > 60:
        raise GrantError(_("Cal el número de registre d'entrada (60 caràcters com a màxim)."))
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise GrantError(_("Cal l'import demanat, en cèntims."))
    missing = [d.name for d in application.documents.all() if not d.ready]
    if missing:
        raise MissingDocuments(
            _("Falten documents per marcar a punt: %(names)s.") % {"names": ", ".join(missing)}
        )
    application.submitted_on, application.submission_ref = submitted_on, ref
    application.amount_requested_cents = amount
    # RN-M09A-05: amb el termini publicat, es calcula; si no, la que escrigui el responsable.
    if call.max_resolution_days:
        application.expected_response_on = submitted_on + timedelta(days=call.max_resolution_days)
    elif data.get("expected_response_on") is not None:
        application.expected_response_on = _date(
            data["expected_response_on"], _("la data prevista de resposta")
        )


def _resolve(application, to_status, reason, data, by) -> None:
    """P-M09A-E (RN-M09A-08 i 13; CA-M09A-07): la data i la resolució sempre; concedida, amb
    l'import; denegada, amb una observació (motiu i què millorar)."""
    resolved_on = _date(data.get("resolved_on"), _("la data de la resolució"))
    if data.get("resolution_file") is None:
        raise GrantError(_("Cal la resolució de l'organisme."))
    application.resolved_on, application.resolution_file = resolved_on, data["resolution_file"]
    if to_status == S.GRANTED:
        amount = data.get("amount_granted_cents")
        if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
            raise GrantError(_("Cal l'import concedit, en cèntims."))
        application.amount_granted_cents = amount
        # RN-M09A-08: més del demanat és un avís, no un bloqueig.
        application.granted_over_requested = amount > application.amount_requested_cents
        return
    improvements = (data.get("improvements") or "").strip()
    if not reason or not improvements:
        raise GrantError(_("Una denegació porta el motiu i què caldria millorar."))
    DenialNote.objects.create(
        application=application,
        reason=reason,
        resolved_on=resolved_on,
        improvements=improvements,
        recorded_by=by,
    )


@transaction.atomic
def resolve(application, to_status, *, uploaded, by, reason="", **data) -> GrantApplication:
    """P-M09A-E des de la pantalla (T-M09A-20b): desa la resolució pujada, xifrada
    (`GRANT_RESOLUTION`; l'obren AJ12, P-1040), i marca la sol·licitud concedida o denegada amb
    `transition`. Primer AJ5 sobre la sol·licitud i el tipus i la mida del fitxer; si el canvi
    d'estat falla, la fila del fitxer es desfà i la tasca diària n'esborra el contingut
    (`files.purge_orphan_files`, carpeta `ajuts/`)."""
    require(by, RESOLVE, application)
    if to_status not in (S.GRANTED, S.DENIED):
        raise InvalidTransition(_("Aquest canvi d'estat no és permès."))
    content_type = files.validate_upload(uploaded)  # torna amb el fitxer al començament
    resolution = files.store(
        uploaded.read(),
        owner=by.person,
        kind=PrivateFile.Kind.GRANT_RESOLUTION,
        content_type=content_type,
        # L'extensió ja l'ha comprovada `validate_upload`; el nom el posa el codi.
        download_name=f"resolucio-ajut-{application.pk}{Path(uploaded.name).suffix.lower()}",
    )
    return transition(
        application, to_status, by=by, reason=reason, resolution_file=resolution, **data
    )


@transaction.atomic
def undo_last_transition(application, *, reason, by) -> GrantApplication:
    """AJ9 (RN-M09A-01): l'administrador desfà l'última transició amb motiu; queda com una
    transició nova. Les dades que s'hi havien posat no s'esborren."""
    require(by, UNDO)
    reason = (reason or "").strip()
    if not reason:
        raise GrantError(_("Per desfer un canvi d'estat cal escriure'n el motiu."))
    application = GrantApplication.objects.select_for_update().get(pk=application.pk)
    last = application.transitions.order_by("pk").last()
    if last is None:
        raise InvalidTransition(_("Aquesta sol·licitud no té cap canvi d'estat per desfer."))
    _move(application, last.from_status, reason=reason, by=by)
    return application


def _editable_document(document, by) -> ApplicationDocument:
    document = (
        ApplicationDocument.objects.select_for_update()
        .select_related("application")
        .get(pk=document.pk)
    )
    require(by, PREPARE, document.application)
    if document.application.status not in EDITABLE_DOCUMENTS:
        raise GrantError(_("Els documents es preparen abans de presentar la sol·licitud."))
    return document


@transaction.atomic
def set_document_ready(document, *, ready: bool, by) -> ApplicationDocument:
    """P-M09A-C, pas 1: marcar un document a punt (o treure-li la marca), al registre."""
    document = _editable_document(document, by)
    old, document.ready, document.uploaded_by = document.ready, bool(ready), by
    document.save()
    audit.record(
        DOCUMENT_CHANGED, actor=by, target=document, field="ready", old=old, new=document.ready
    )
    return document


@transaction.atomic
def add_document(application, *, name: str, by) -> ApplicationDocument:
    """Un document que no era a la convocatòria."""
    application = GrantApplication.objects.select_for_update().get(pk=application.pk)
    require(by, PREPARE, application)
    if application.status not in EDITABLE_DOCUMENTS:
        raise GrantError(_("Els documents es preparen abans de presentar la sol·licitud."))
    name = (name or "").strip()
    if not name or len(name) > 200:
        raise GrantError(_("Cal el nom del document (200 caràcters com a màxim)."))
    try:
        with transaction.atomic():
            document = ApplicationDocument.objects.create(application=application, name=name)
    except IntegrityError as error:
        raise GrantError(_("La sol·licitud ja té un document amb aquest nom.")) from error
    audit.record(DOCUMENT_CHANGED, actor=by, target=document, field="name", new=name)
    return document


@transaction.atomic
def copy_application(application, call, *, by) -> GrantApplication:
    """P-M09A-G (RN-M09A-14, CA-M09A-11): una sol·licitud nova «detectada» a `call`, amb el
    mateix responsable, departament, centre de cost, import i documents (sense els fitxers ni la
    marca «a punt»). Les observacions de la denegació es veuen per `copied_from`."""
    source = GrantApplication.objects.get(pk=application.pk)
    copy = GrantApplication(
        call=call,
        responsible=source.responsible,
        department=source.department,
        cost_centre=source.cost_centre,
        amount_requested_cents=source.amount_requested_cents,
        copied_from=source,
        created_by=by,
    )
    require(by, PREPARE, copy)
    _check_responsible(copy.responsible)
    copy.save()
    ApplicationDocument.objects.bulk_create(
        ApplicationDocument(application=copy, name=document.name)
        for document in source.documents.all()
    )
    audit.record(APPLICATION_COPIED, actor=by, target=copy, details={"copied_from": source.pk})
    return copy


def denial_notes_for(application):
    """Les observacions de les denegacions de què ve una còpia, de la més recent a la primera."""
    notes, source = [], application.copied_from
    while source is not None:
        notes.extend(source.denial_notes.order_by("-pk"))
        source = source.copied_from
    return notes


# Els camps que es donen d'alta i s'editen des de la pantalla (P-M09A-A, pas 1). La còpia de les
# bases (`rules_file`) no: cap tipus de fitxer privat no la guarda encara (T-M09A-18, D2).
CALL_FIELDS = (
    "body",
    "name",
    "edition_label",
    "opens_on",
    "closes_on",
    "max_amount_cents",
    "rules_url",
    "eligibility_requirements",
    "max_resolution_days",
    "eligible_expenses_from",
    "eligible_expenses_to",
    "justification_due_on",
    "justification_format",
    "amendment_term_days",
    "accepts_masked_proofs",
)


@transaction.atomic
def save_call(call: GrantCall, *, documents, by) -> GrantCall:
    """P-M09A-A, pas 1 (AJ1): desa una convocatòria nova o editada i els seus documents requerits
    (un per línia, sense repetir-ne cap). Les sol·licituds que ja hi ha no canvien de documents.
    Cada camp que canvia queda al registre amb el valor anterior (RN-M09A-16)."""
    require(by, CALLS)
    names = list(dict.fromkeys(name.strip() for name in documents if name.strip()))
    if any(len(name) > 200 for name in names):
        raise GrantError(_("Cada document, 200 caràcters com a màxim."))
    before = GrantCall.objects.select_for_update().get(pk=call.pk) if call.pk else None
    if before is None:
        call.created_by = by
    call.full_clean(exclude=["rules_file", "previous_edition", "created_by"])
    call.save()
    old_names = list(call.documents.values_list("name", flat=True))
    if names != old_names:
        call.documents.all().delete()
        GrantCallDocument.objects.bulk_create(
            GrantCallDocument(call=call, name=name, order=order) for order, name in enumerate(names)
        )
    if before is None:
        audit.record(CALL_CREATED, actor=by, target=call, details={"documents": names})
        return call
    changes = {f: (getattr(before, f), getattr(call, f)) for f in CALL_FIELDS}
    audit.record_changes(
        CALL_CHANGED, actor=by, target=call, changes={**changes, "documents": (old_names, names)}
    )
    return call


# Les dates no es copien a l'edició següent (RN-M09A-14), ni la revisió de l'elegibilitat.
_NOT_COPIED = {
    "id",
    "opens_on",
    "closes_on",
    "eligible_expenses_from",
    "eligible_expenses_to",
    "justification_due_on",
    "eligibility_status",
    "eligibility_reviewed_by",
    "eligibility_reviewed_at",
    "eligibility_notes",
    "previous_edition",
    "created_by",
    "created_at",
}


@transaction.atomic
def copy_call(call, *, by) -> GrantCall:
    """RN-M09A-14: la convocatòria de l'edició següent, amb tot excepte les dates; l'elegibilitat
    torna a «pendent de revisar», perquè les bases poden haver canviat."""
    require(by, CALLS)
    fields = {
        f.attname: getattr(call, f.attname)
        for f in GrantCall._meta.concrete_fields
        if f.name not in _NOT_COPIED
    }
    copy = GrantCall.objects.create(**fields, previous_edition=call, created_by=by)
    GrantCallDocument.objects.bulk_create(
        GrantCallDocument(call=copy, name=d.name, order=d.order) for d in call.documents.all()
    )
    audit.record(CALL_COPIED, actor=by, target=copy, details={"previous_edition": call.pk})
    return copy
