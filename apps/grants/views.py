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
responen «no trobat» sense el permís."""

import datetime

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import F
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core.charges import euros
from apps.core.permission_catalog import SCOPE_OWN_APPLICATIONS
from apps.core.permissions import has_perm, request_permissions, require_perm

from . import package, services
from .calendar import calendar
from .forms import ApplicationForm, CallForm, EligibilityForm, SubmitForm
from .justification import JUSTIFY
from .models import ApplicationDocument, GrantApplication, GrantCall, GrantRequirement

VIEW = "grants.view"  # AJ3
S = GrantApplication.Status
LABELS = dict(S.choices)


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
    require_perm(request, VIEW)
    today = timezone.localdate()
    first = _month(request.GET.get("mes"), today)
    last = _shift(first, 1) - datetime.timedelta(days=1)
    context = {
        "month": first,
        "previous": _shift(first, -1),
        "next": _shift(first, 1),
        "events": calendar(first, last),
        "upcoming": calendar(today, datetime.date.max),  # totes les dates a partir d'avui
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
    try:
        requirement = _open_requirement(application, request.POST.get("requeriment"))
        if action == "build":
            package.build_package(application, request.user, requirement=requirement)
            messages.success(request, _("Paquet generat."))
        elif action == "send":
            chosen = get_object_or_404(application.packages, pk=request.POST.get("paquet") or None)
            sent_on = datetime.date.fromisoformat(request.POST.get("enviat", ""))
            done = package.submit_package_version(
                application, chosen, sent_on=sent_on, by=request.user, requirement=requirement
            )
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
    require_perm(request, JUSTIFY)
    application = get_object_or_404(GrantApplication.objects.select_related("call"), pk=pk)
    if request.method == "POST":
        _post_justification(request, application)
        return redirect("administration:grant_justification", application.pk)
    sent = {s.package_id: s for s in application.submissions.all()}
    packages = [
        {
            "package": item,
            "included": euros(item.totals["included_cents"]),
            "submission": sent.get(item.pk),
        }
        for item in application.packages.order_by("-pk")
    ]
    context = {
        "application": application,
        "packages": packages,
        "requirements": application.requirements.filter(answered_on__isnull=True),
        "can_build": has_perm(request.user, JUSTIFY, write=True, permissions=perms)
        and has_perm(request.user, package.OPEN_DOCUMENTS, permissions=perms),
        "can_open": has_perm(request.user, package.OPEN_DOCUMENTS, permissions=perms),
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
    if not has_perm(request.user, services.PREPARE, application, write=True):
        raise Http404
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
    require_perm(request, VIEW)
    calls = GrantCall.objects.prefetch_related("applications").order_by(
        F("closes_on").desc(nulls_last=True), "-pk"
    )
    context = {
        "calls": calls,
        "can_edit": has_perm(request.user, services.CALLS, write=True, permissions=perms),
    }
    return render(request, "grants/grants.html", context)


@never_cache
@require_GET
def call_view(request, pk):
    """La fitxa d'una convocatòria: les dades, els documents que demana i les sol·licituds."""
    perms = request_permissions(request)
    require_perm(request, VIEW)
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
    require_perm(request, services.ELIGIBILITY, write=True)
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
    require_perm(request, services.CALLS, write=True)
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
    require_perm(request, services.CALLS, write=True)
    call = get_object_or_404(GrantCall, pk=pk)
    copy = services.copy_call(call, by=request.user)
    messages.success(request, _("Convocatòria copiada. Posa-hi les dates de l'edició nova."))
    return redirect("administration:grant_call_edit", copy.pk)


@never_cache
@require_http_methods(["GET", "POST"])
def application_new_view(request, pk):
    """P-M09A-A, pas 2 (AJ4): la Junta només en pot crear de què sigui responsable."""
    scope = require_perm(request, services.PREPARE, write=True)
    call = get_object_or_404(GrantCall, pk=pk)
    people = services.responsible_people()
    if scope == SCOPE_OWN_APPLICATIONS:
        people = people.filter(pk=request.user.person_id)
    form = ApplicationForm(request.POST or None, people=people)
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
    """Les accions de la fitxa. Els serveis comproven el permís (AJ4 sobre la sol·licitud) i
    responen «no trobat» sense."""
    action = request.POST.get("action")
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
    raise Http404


@never_cache
@require_http_methods(["GET", "POST"])
def application_view(request, pk):
    """La fitxa d'una sol·licitud (AJ3): l'estat, la història, els documents requerits i els
    canvis d'estat fins a «presentada» (AJ4)."""
    perms = request_permissions(request)
    require_perm(request, VIEW)
    application = get_object_or_404(
        GrantApplication.objects.select_related("call", "responsible", "department"), pk=pk
    )
    submit_form = None
    if request.method == "POST":
        try:
            submit_form = _post_application(request, application)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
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
    }
    return render(request, "grants/application.html", context)
