"""Pantalles dels ajuts a l'administració. Calendari (T-M09A-05; HU-M09A-03; AJ3): el mes que es
tria (amb el mes anterior i el següent) i, a sota, totes les dates a partir d'avui. Sense AJ3,
«no trobat».

Justificació d'una sol·licitud (T-M09A-10c; P-M09A-F, pas 3; AJ7): els paquets generats, amb els
totals i les excloses; generar-ne un (AJ7 i AJ12), descarregar-lo (vista `private_file`, AJ12) i
enviar-lo (la versió 1 la justifica; les següents, amb un requeriment obert). Els serveis
(`package.py`) tornen a comprovar-ho tot.

Responsable d'una sol·licitud (T-M09A-17; P-800, RN-RP-12; AJ4 sobre la sol·licitud): triar-ne
un altre entre qui pot ser-ho, amb una nota opcional. Sense AJ4 (o, la Junta, si no és seva),
«no trobat». `services.change_responsible` ho torna a comprovar.

Ajuts i convocatòries (T-M09A-18; P-M09A-A, pas 1; AJ3 per veure-les, AJ1 per crear-les, editar-les
i copiar-les a l'edició següent). Sense el permís, «no trobat»; `services.save_call` i
`services.copy_call` ho tornen a comprovar.

Sol·licituds (T-M09A-19; P-M09A-A pas 2, B i C): crear-ne una des de la convocatòria (AJ4), la
revisió de l'elegibilitat (AJ2) i la fitxa (AJ3) amb l'estat, la història, els documents i els
canvis fins a «presentada» (AJ4; la Junta, només les seves). Els serveis ho tornen a comprovar i
responen «no trobat» sense el permís.

Després de presentar-la (T-M09A-20; P-M09A-E a G; AJ6, AJ8, AJ9 i AJ13): tancar-la des de
«denegada» o «justificada», desfer l'últim canvi (administrador), copiar-la a una altra
convocatòria, els requeriments d'esmena, la pròrroga i l'ingrés. Concedir-la o denegar-la amb la
resolució (T-M09A-20b; AJ5), que es desa xifrada i només obren AJ12 (P-1040). Sense el permís (o,
la Junta, si no és seva), «no trobat» abans de mirar el formulari.

Despeses lligades (ENC-009 a3; D-35; AJ7): la fitxa les llista (AJ7, també en consulta) i el
tresorer i l'administrador en lliguen i en donen de baixa (AJ7 per escriure; la Junta només les
consulta). `justification` torna a comprovar el permís, l'estat i els límits. Amb C5 (tresorer i
junta), l'enllaç a la factura i al comprovant de cada despesa lligada (ENC-032)."""

import datetime
from uuid import uuid4

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import F
from django.http import Http404, HttpResponseBase
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core import audit, files
from apps.core.charges import euros
from apps.core.permission_catalog import SCOPE_OWN_APPLICATIONS
from apps.core.permissions import has_perm, request_permissions, require_perm
from apps.core.quick_add import DEPARTMENT, offer
from apps.core.views.audit import GRANT_ENTRIES
from apps.expenses.documents import OPEN_DOCUMENTS

from . import income, justification, package, requirements, services
from .calendar import calendar, closing
from .forms import (
    AnswerForm,
    ApplicationForm,
    CallForm,
    CopyForm,
    DenyForm,
    DueForm,
    EligibilityForm,
    ExpenseLinkForm,
    ExtensionForm,
    GrantForm,
    IncomeForm,
    LinkRequirementForm,
    ReasonForm,
    RequirementForm,
    SubmitForm,
    UndoForm,
)
from .justification import JUSTIFY
from .models import (
    ApplicationDocument,
    GrantApplication,
    GrantCall,
    GrantExpenseLink,
    GrantRequirement,
)

VIEW = "grants.view"  # AJ3
ACCESS_DENIED = "grants.access_denied"
S = GrantApplication.Status
LABELS = dict(S.choices)


def _require(request, code, obj=None, *, write=False) -> str:
    """Sense el permís, «no trobat», i l'intent queda al registre (CA-M09A-13)."""
    try:
        return require_perm(request, code, obj, write=write)
    except Http404:
        details = {"permission": code}
        audit.record(
            ACCESS_DENIED, actor=request.user, target=obj, details=details, request=request
        )
        raise


def _month(value: str, today: datetime.date) -> datetime.date:
    """`AAAA-MM` → el primer dia del mes; qualsevol altra cosa, el mes d'avui."""
    try:
        return datetime.datetime.strptime(value or "", "%Y-%m").date()
    except ValueError:
        return today.replace(day=1)


def _shift(first: datetime.date, months: int) -> datetime.date:
    month = first.month - 1 + months
    return first.replace(year=first.year + month // 12, month=month % 12 + 1)


@never_cache
@require_GET
def calendar_view(request):
    _require(request, VIEW)
    today = timezone.localdate()
    first = _month(request.GET.get("mes"), today)
    last = _shift(first, 1) - datetime.timedelta(days=1)
    notice = request.GET.get("tram") == "avis"  # ENC-129: les que compta el dashboard
    context = {
        "notice": notice,
        "month": first,
        "previous": _shift(first, -1),
        "next": _shift(first, 1),
        "events": calendar(first, last),
        # Totes les dates a partir d'avui, o només les del tram d'avís.
        "upcoming": closing(today) if notice else calendar(today, datetime.date.max),
        # L-M09A-01: sense tancament no té cap data; surt a part, com a oberta.
        "open_calls": GrantCall.objects.filter(closes_on=None)
        .exclude(opens_on__gt=today)
        .order_by("body", "name", "pk"),
        "orphans": services.orphan_applications(),  # L-M09A-05
    }
    return render(request, "grants/calendar.html", context)


def _open_requirement(application, raw):
    if not raw:
        return None
    return get_object_or_404(
        GrantRequirement, pk=raw, application=application, answered_on__isnull=True
    )


def _post_justification(request, application):
    action = request.POST.get("action")
    empty = request.POST.get("sense_despeses") == "1"  # ENC-037: la confirmació del paquet buit
    try:
        requirement = _open_requirement(application, request.POST.get("requeriment"))
        if action == "build":
            package.build_package(
                application, request.user, requirement=requirement, confirmed_empty=empty
            )
            messages.success(request, _("Paquet generat."))
        elif action == "send":
            chosen = get_object_or_404(application.packages, pk=request.POST.get("paquet") or None)
            sent_on = datetime.date.fromisoformat(request.POST.get("enviat", ""))
            done = package.submit_package_version(
                application, chosen, sent_on=sent_on, by=request.user, requirement=requirement,
                confirmed_empty=empty,
            )  # fmt: skip
            messages.success(request, _("Versió %(n)s enviada.") % {"n": done.version})
        else:
            raise Http404
    except ValueError:
        messages.error(request, _("Escriu la data d'enviament."))
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))


@never_cache
@require_http_methods(["GET", "POST"])
def justification_view(request, pk):
    perms = request_permissions(request)
    _require(request, JUSTIFY)
    application = get_object_or_404(GrantApplication.objects.select_related("call"), pk=pk)
    if request.method == "POST":
        _post_justification(request, application)
        return redirect("administration:grant_justification", application.pk)
    sent = {s.package_id: s for s in application.submissions.all()}
    granted = application.amount_granted_cents
    state = package.current_state(application)
    packages = [
        {
            "package": item,
            "included": euros(item.totals["included_cents"]),
            # L-M09A-03: es compara amb el concedit, no amb el demanat.
            "percent": item.totals["included_cents"] * 100 / granted if granted else None,
            "submission": sent.get(item.pk),
            # MAN-77: `files` tampoc no en deixa obrir el ZIP (`package.can_download`).
            "changes": [] if item.pk in sent else package.changes_since(item, state),
        }
        for item in application.packages.select_related("file").order_by("-pk")
    ]
    context = {
        "application": application,
        "packages": packages,
        "granted": euros(granted) if granted else "",
        "requirements": application.requirements.filter(answered_on__isnull=True),
        "can_build": has_perm(request.user, JUSTIFY, write=True, permissions=perms)
        and has_perm(request.user, package.OPEN_DOCUMENTS, permissions=perms),
        "can_open": has_perm(request.user, package.OPEN_DOCUMENTS, permissions=perms),
        "would_be_empty": package.would_be_empty(application),
        "today": timezone.localdate(),
    }
    return render(request, "grants/justification.html", context)


class ResponsibleForm(forms.Form):
    responsible = forms.ModelChoiceField(
        label=gettext_lazy("Persona responsable"),
        queryset=services.responsible_people().none(),
        help_text=gettext_lazy("Qui té el rol de tresorer, junta o administrador."),
    )
    note = forms.CharField(
        label=gettext_lazy("Nota (opcional)"),
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text=gettext_lazy("Queda al registre d'activitat. No hi escriguis dades personals."),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["responsible"].queryset = services.responsible_people().order_by(
            "first_name", "last_name", "pk"
        )


@never_cache
@require_http_methods(["GET", "POST"])
def responsible_view(request, pk):
    application = get_object_or_404(
        GrantApplication.objects.select_related("call", "responsible"), pk=pk
    )
    _require(request, services.PREPARE, application, write=True)
    valid = services.responsible_people().filter(pk=application.responsible_id).exists()
    form = ResponsibleForm(
        request.POST or None, initial={"responsible": application.responsible_id if valid else None}
    )
    if request.method == "POST" and form.is_valid():
        try:
            changed = services.change_responsible(
                application,
                form.cleaned_data["responsible"],
                by=request.user,
                note=form.cleaned_data["note"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            if changed:
                messages.success(request, _("Responsable canviat."))
            else:
                messages.info(request, _("No s'ha canviat res: ja n'era el responsable."))
            if not has_perm(request.user, services.PREPARE, application, write=True):
                # La Junta que la traspassa ja no hi té AJ4: la mateixa adreça seria «no trobat».
                return redirect("administration:grants_calendar")
            return redirect("administration:grant_responsible", application.pk)
    context = {"application": application, "form": form, "valid": valid}
    return render(request, "grants/responsible.html", context)


@never_cache
@require_GET
def grants_view(request):
    """Les convocatòries, de la que tanca més tard a la que no té tancament, amb les seves
    sol·licituds i l'estat de cadascuna (AJ3)."""
    perms = request_permissions(request)
    _require(request, VIEW)
    calls = GrantCall.objects.prefetch_related("applications").order_by(
        F("closes_on").desc(nulls_last=True), "-pk"
    )
    context = {
        "calls": calls,
        "can_edit": has_perm(request.user, services.CALLS, write=True, permissions=perms),
        "can_audit": has_perm(request.user, GRANT_ENTRIES, permissions=perms),  # AJ11
    }
    return render(request, "grants/grants.html", context)


@never_cache
@require_GET
def call_view(request, pk):
    """La fitxa d'una convocatòria: les dades, els documents que demana i les sol·licituds."""
    perms = request_permissions(request)
    _require(request, VIEW)
    call = get_object_or_404(GrantCall.objects.select_related("previous_edition"), pk=pk)
    can_review = has_perm(request.user, services.ELIGIBILITY, write=True, permissions=perms)
    context = {
        "call": call,
        "max_amount": None if call.max_amount_cents is None else euros(call.max_amount_cents),
        "applications": call.applications.order_by("pk"),
        "can_edit": has_perm(request.user, services.CALLS, write=True, permissions=perms),
        "can_apply": has_perm(request.user, services.PREPARE, write=True, permissions=perms),
        "eligibility_form": EligibilityForm() if can_review else None,
    }
    return render(request, "grants/call.html", context)


@require_POST
def call_eligibility_view(request, pk):
    """P-M09A-B (AJ2): una persona marca la convocatòria elegible o no, amb les notes."""
    _require(request, services.ELIGIBILITY, write=True)
    call = get_object_or_404(GrantCall, pk=pk)
    form = EligibilityForm(request.POST)
    if form.is_valid():
        services.review_eligibility(call, **form.cleaned_data, by=request.user)
        messages.success(request, _("Elegibilitat revisada."))
    else:
        messages.error(request, _("Tria el resultat i escriu les notes de la revisió."))
    return redirect("administration:grant_call", call.pk)


@never_cache
@require_http_methods(["GET", "POST"])
def call_form_view(request, pk=None):
    _require(request, services.CALLS, write=True)
    call = get_object_or_404(GrantCall, pk=pk) if pk else GrantCall()
    form = CallForm(request.POST or None, instance=call)
    if request.method == "POST" and form.is_valid():
        try:
            documents = form.document_names()
            call = services.save_call(form.instance, documents=documents, by=request.user)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Convocatòria desada."))
            return redirect("administration:grant_call", call.pk)
    return render(request, "grants/call_form.html", {"form": form, "call": call})


@require_POST
def call_copy_view(request, pk):
    """RN-M09A-14: la convocatòria de l'edició següent, sense dates; s'obre per posar-les-hi."""
    _require(request, services.CALLS, write=True)
    call = get_object_or_404(GrantCall, pk=pk)
    copy = services.copy_call(call, by=request.user)
    messages.success(request, _("Convocatòria copiada. Posa-hi les dates de l'edició nova."))
    return redirect("administration:grant_call_edit", copy.pk)


@never_cache
@require_http_methods(["GET", "POST"])
def application_new_view(request, pk):
    """P-M09A-A, pas 2 (AJ4): la Junta només en pot crear de què sigui responsable."""
    scope = _require(request, services.PREPARE, write=True)
    call = get_object_or_404(GrantCall, pk=pk)
    people = services.responsible_people()
    if scope == SCOPE_OWN_APPLICATIONS:
        people = people.filter(pk=request.user.person_id)
    form = ApplicationForm(request.POST or None, people=people)
    offer(request, form, department=DEPARTMENT)
    if request.method == "POST" and form.is_valid():
        try:
            application = services.create_application(call, **form.cleaned_data, by=request.user)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Sol·licitud creada."))
            return redirect("administration:grant_application", application.pk)
    return render(request, "grants/application_new.html", {"form": form, "call": call})


def _post_application(request, application):
    """Les accions de la fitxa. Sense el permís sobre la sol·licitud, «no trobat», i l'intent queda
    al registre (CA-M09A-13; ENC-098); els serveis el tornen a comprovar."""
    action = request.POST.get("action")
    if action in ("ready", "add_document"):
        _require(request, services.PREPARE, application, write=True)
    elif action in ("prepare", "close", "submit"):
        code = services.PERMISSION_FROM.get(application.status, services.PREPARE)
        _require(request, code, application, write=True)
    if action == "ready":
        document = get_object_or_404(
            ApplicationDocument, pk=request.POST.get("document") or None, application=application
        )
        ready = request.POST.get("ready") == "1"
        services.set_document_ready(document, ready=ready, by=request.user)
        return None
    if action == "add_document":
        services.add_document(application, name=request.POST.get("name", ""), by=request.user)
        return None
    if action == "prepare":
        services.transition(application, S.PREPARING, by=request.user)
        return None
    if action == "close":
        reason = request.POST.get("reason", "")
        services.transition(application, S.CLOSED, by=request.user, reason=reason)
        return None
    if action == "submit":
        form = SubmitForm(request.POST)
        if form.is_valid():
            services.transition(application, S.SUBMITTED, by=request.user, **form.cleaned_data)
            return None
        return form
    return _post_after_submission(request, application, action)


# T-M09A-20: el permís de cada acció, comprovat abans del formulari.
AFTER_SUBMISSION = {
    "finish": services.CLOSE,  # AJ8
    "undo": services.UNDO,  # AJ9
    "copy": services.PREPARE,  # AJ4: la còpia té el mateix responsable
    "requirement": requirements.AMENDMENTS,  # AJ13
    "answer": requirements.AMENDMENTS,
    "due": requirements.AMENDMENTS,
    "extension": requirements.AMENDMENTS,
    "income": income.INCOME,  # AJ6
    "grant": services.RESOLVE,  # AJ5 (T-M09A-20b)
    "deny": services.RESOLVE,
    "link": JUSTIFY,  # AJ7 (ENC-009 a3): la Junta només el té en consulta
    "unlink": JUSTIFY,
}


DONE = {
    "finish": gettext_lazy("Sol·licitud tancada."),
    "undo": gettext_lazy("Canvi d'estat desfet."),
    "requirement": gettext_lazy("Requeriment registrat."),
    "answer": gettext_lazy("Requeriment respost."),
    "due": gettext_lazy("Data límit canviada."),
    "extension": gettext_lazy("Pròrroga desada."),
    "income": gettext_lazy("Ingrés registrat."),
    "grant": gettext_lazy("Sol·licitud concedida."),
    "deny": gettext_lazy("Sol·licitud denegada."),
    "link": gettext_lazy("Despesa lligada a l'ajut."),
    "unlink": gettext_lazy("Despesa donada de baixa de l'ajut."),
}


def _cleaned(form):
    if not form.is_valid():
        raise ValidationError(
            [f"{form[name].label}: {' '.join(errors)}" for name, errors in form.errors.items()]
        )
    return form.cleaned_data


def _post_after_submission(request, application, action):
    if action not in AFTER_SUBMISSION:
        raise Http404
    by = request.user
    _require(request, AFTER_SUBMISSION[action], application, write=True)
    data = request.POST
    if action == "finish":
        services.transition(application, S.CLOSED, by=by, **_cleaned(ReasonForm(data)))
    elif action == "undo":
        services.undo_last_transition(application, by=by, **_cleaned(UndoForm(data)))
    elif action == "copy":
        if not application.denial_notes.exists():
            raise ValidationError(_("Només es copia una sol·licitud denegada."))
        target = _cleaned(CopyForm(data, application=application))["call"]
        copy = services.copy_application(application, target, by=by)
        messages.success(request, _("Sol·licitud copiada. Revisa-la abans de preparar-la."))
        return redirect("administration:grant_application", copy.pk)
    elif action == "requirement":
        requirements.record_requirement(application, **_cleaned(RequirementForm(data)), by=by)
    elif action in ("answer", "due"):
        requirement = get_object_or_404(
            GrantRequirement, pk=data.get("requeriment") or None, application=application
        )
        if action == "answer":
            requirements.answer_requirement(requirement, **_cleaned(AnswerForm(data)), by=by)
        else:
            requirements.change_requirement_due_on(requirement, **_cleaned(DueForm(data)), by=by)
    elif action == "extension":
        requirements.set_justification_extension(
            application, **_cleaned(ExtensionForm(data)), by=by
        )
    elif action in ("grant", "deny"):
        form = (GrantForm if action == "grant" else DenyForm)(data, request.FILES)
        fields = _cleaned(form)
        uploaded = fields.pop("resolution")
        to_status = S.GRANTED if action == "grant" else S.DENIED
        done = services.resolve(application, to_status, uploaded=uploaded, by=by, **fields)
        if getattr(done, "granted_over_requested", False):  # CA-M09A-07: un avís, no un bloqueig
            messages.warning(request, _("L'import concedit és més alt que el demanat."))
    elif action == "link":
        fields = _cleaned(ExpenseLinkForm(data, application=application))
        justification.link_expense(
            application,
            fields["expense"],
            fields["amount_cents"],
            by=by,
            requirement=fields["requirement"],
        )
    elif action == "unlink":
        link = get_object_or_404(
            GrantExpenseLink, pk=data.get("enllac") or None, application=application
        )
        fields = _cleaned(LinkRequirementForm(data, application=application))
        justification.unlink_expense(link, by=by, requirement=fields["requirement"])
    else:
        income.record_grant_income(application, **_cleaned(IncomeForm(data)), by=by)
    messages.success(request, DONE[action])
    return None


@never_cache
@require_http_methods(["GET", "POST"])
def application_view(request, pk):
    """La fitxa d'una sol·licitud (AJ3): l'estat, la història, els documents requerits i els
    canvis d'estat fins a «presentada» (AJ4)."""
    perms = request_permissions(request)
    _require(request, VIEW)
    application = get_object_or_404(
        GrantApplication.objects.select_related(
            "call", "responsible", "department", "resolution_file"
        ),
        pk=pk,
    )
    submit_form = None
    if request.method == "POST":
        try:
            submit_form = _post_application(request, application)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        if isinstance(submit_form, HttpResponseBase):
            return submit_form
        if submit_form is None:
            return redirect("administration:grant_application", application.pk)
        messages.error(request, _("Falten dades per presentar-la."))
    user = request.user
    can_prepare = has_perm(user, services.PREPARE, application, write=True, permissions=perms)
    context = {
        "application": application,
        "call": application.call,
        "documents": application.documents.all(),
        "transitions": [
            {"item": item, "from": LABELS[item.from_status], "to": LABELS[item.to_status]}
            for item in application.transitions.select_related("actor__person")
        ],
        "denial_notes": services.denial_notes_for(application),
        "amounts": {
            name: euros(value)
            for name in ("amount_requested_cents", "amount_granted_cents")
            if (value := getattr(application, name)) is not None
        },
        "can_prepare": can_prepare,
        "editable": can_prepare and application.status in services.EDITABLE_DOCUMENTS,
        "submit_form": submit_form or SubmitForm(),
        "can_justify": has_perm(user, JUSTIFY, permissions=perms),
        "today": timezone.localdate(),
        **_after_submission_context(user, application, perms),
    }
    offer(request, context["income_form"], department=DEPARTMENT)
    return render(request, "grants/application.html", context)


def _after_submission_context(user, application, perms):
    """T-M09A-20: què es veu i quines accions es mostren. Amagar-les no és cap control: cada POST
    torna a comprovar el permís (`AFTER_SUBMISSION`) i els serveis, l'estat."""

    def can(code):
        return has_perm(user, code, application, write=True, permissions=perms)

    status = application.status
    submitted = status in requirements.WITH_REQUIREMENTS
    granted = status in (S.GRANTED, S.JUSTIFIED)
    can_amend = submitted and can(requirements.AMENDMENTS)
    can_link = granted and can(JUSTIFY)
    links = []
    # C5 (051): el tresorer i la junta. L'enllaç és un ajut; `files.can_access` ho torna a mirar.
    can_open = has_perm(user, OPEN_DOCUMENTS, permissions=perms)
    if has_perm(user, JUSTIFY, permissions=perms):  # AJ7, també en consulta (la Junta)
        links = [
            {
                "item": item,
                "amount": euros(item.amount_cents),
                "files": [
                    (label, file)
                    for label, file in (
                        (_("Factura"), item.expense.invoice_file),
                        (_("Comprovant del banc"), item.expense.payment_proof_file),
                    )
                    if can_open and file and not file.deleted_at and not item.removed_at
                ],
                # RN-M09-31: tots els d'una despesa es destrueixen alhora.
                "destroyed": any(
                    file and file.deleted_at
                    for file in (item.expense.invoice_file, item.expense.payment_proof_file)
                ),
                "unlink_form": LinkRequirementForm(
                    application=application, auto_id=f"baixa-{item.pk}-%s"
                ),
            }
            for item in application.expense_links.select_related(
                "expense__supplier", "expense__invoice_file", "expense__payment_proof_file"
            )
        ]
    return {
        "expense_links": links,
        "can_open_documents": can_open,
        "can_link": can_link,
        "link_form": ExpenseLinkForm(application=application, auto_id="lliga-%s")
        if can_link
        else None,
        "requirements": [
            {
                "item": item,
                "answer_form": AnswerForm(auto_id=f"resposta-{item.pk}-%s"),
                "due_form": DueForm(auto_id=f"termini-{item.pk}-%s"),
            }
            for item in application.requirements.select_related("responsible")
        ],
        "incomes": [
            {"item": item, "amount": euros(item.amount_cents)}
            for item in application.incomes.select_related(
                "movement__reversal", "department"
            ).order_by("pk")
        ],
        "can_finish": status in (S.DENIED, S.JUSTIFIED) and can(services.CLOSE),
        "can_undo": application.transitions.exists() and can(services.UNDO),
        "can_copy": application.denial_notes.exists() and can(services.PREPARE),
        "can_amend": can_amend,
        "can_extend": can_amend and granted,
        "can_income": granted and can(income.INCOME),
        "can_resolve": status == S.SUBMITTED and can(services.RESOLVE),
        # P-1040 A: la resolució l'obren AJ12 (tresorer i junta); el servidor ho torna a mirar.
        "can_open_resolution": application.resolution_file is not None
        and files.can_access(user, application.resolution_file),
        "own_denial_notes": application.denial_notes.order_by("-pk"),
        "grant_form": GrantForm(auto_id="concedida-%s"),
        "deny_form": DenyForm(auto_id="denegada-%s"),
        "reason_form": ReasonForm(auto_id="tanca-%s"),
        "undo_form": UndoForm(auto_id="desfes-%s"),
        "copy_form": CopyForm(application=application, auto_id="copia-%s"),
        "requirement_form": RequirementForm(auto_id="requeriment-%s"),
        "extension_form": ExtensionForm(auto_id="prorroga-%s"),
        "income_form": IncomeForm(auto_id="ingres-%s", initial={"key": uuid4()}),
    }
