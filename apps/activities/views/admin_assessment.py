"""Avaluació, reforç, resultat i certificats a l'administració (T-M02-17, T-M02-18 i T-M02-19;
P-M02-F; AC10a, AC10b, AC11, AC12 i AC13; C3).

- **L'instructor** (qui fa classe; AC10a, AC10b i AC12 amb l'abast «les seves sessions»): el full
  d'avaluació d'una pràctica i la fitxa d'un alumne, on proposa reforç i posa apte o no apte.
  Fora de les seves sessions, «no trobat» i registre (l'abast es comprova abans que el mètode).
  De l'alumne només es veu el nom, el seu progrés i les seves propostes de reforç.
- **El responsable** (AC11 i AC13): resol les propostes de reforç, amb les sessions de cada
  classe, i emet els certificats dels alumnes aptes.
- Les observacions, els motius i les avaluacions no poden portar dades de salut (RN-M02-17): cada
  camp ho diu.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseBadRequest, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.core.charges import euros
from apps.core.permissions import permission_required, require_perm

from .. import assessment, certificates, participants, permissions, reinforcement
from ..forms import (
    AssessmentSheetForm,
    CertificateForm,
    DecisionReasonForm,
    OutcomeForm,
    ReinforcementProposeForm,
    ReinforcementSessionForm,
)
from ..models import Activity, CourseOutcome, Enrolment, ReinforcementRequest, Session
from ..permissions import (
    ASSESSMENT,
    CERTIFICATE,
    MANAGE,
    OUTCOME,
    REINFORCEMENT_DECIDE,
    REINFORCEMENT_PROPOSE,
    can,
)
from . import run, see_other

S = Enrolment.Status


def _course(pk):
    return get_object_or_404(Activity, pk=pk, kind=Activity.Kind.COURSE)


def _session(activity, raw):
    if raw in (None, ""):
        return None
    if not str(raw).isdigit():
        raise Http404
    return get_object_or_404(Session, pk=int(raw), activity=activity)


def _student(activity, enrolment_pk):
    return get_object_or_404(
        Enrolment.objects.select_related("person", "activity__catalogue_entry"),
        pk=enrolment_pk,
        activity=activity,
        status=S.CONFIRMED,
    )


def _sheet_url(activity, session):
    return (
        f"{reverse('administration:activity_assessment', args=[activity.pk])}?sessio={session.pk}"
    )


# --- L'instructor --------------------------------------------------------------------------------


@never_cache
@permission_required(ASSESSMENT)
def assessment_view(request, pk):
    """Sense sessió: les pràctiques que pot avaluar qui mira i els alumnes del curs. Amb sessió:
    el full d'avaluació d'aquella pràctica (el POST el desa)."""
    activity = _course(pk)
    raw = request.POST.get("sessio") if request.method == "POST" else request.GET.get("sessio")
    session = _session(activity, raw)
    # L'abast, abans que el mètode: fora de les seves sessions, «no trobat» i registre.
    permissions.require(
        request.user,
        ASSESSMENT,
        session if session is not None else activity,
        write=request.method == "POST",
        request=request,
    )
    if request.method not in ("GET", "POST"):
        return HttpResponseNotAllowed(["GET", "POST"])
    if session is None:
        if request.method == "POST":
            raise Http404
        return _overview(request, activity)
    rows = assessment.sheet(session, viewer=request.user, request=request)
    form = AssessmentSheetForm(request.POST if request.method == "POST" else None, rows=rows)
    if request.method == "POST" and form.is_valid():
        students = {row.pk: row for row in assessment.students(session)}
        try:
            for enrolment_id, result, notes in form.marks():
                assessment.assess(
                    session,
                    students[enrolment_id],
                    result=result,
                    notes=notes,
                    by=request.user,
                    request=request,
                )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Avaluació desada."))
            response = see_other("administration:activity_assessment", activity.pk)
            response["Location"] = _sheet_url(activity, session)
            return response
    context = {
        "activity": activity,
        "session": session,
        "form": form,
        "rows": form.rows(),
        "can_write": assessment.can_assess_now(session) and can(request.user, ASSESSMENT, session),
    }
    return render(request, "activities/assessment_sheet.html", context)


def _overview(request, activity):
    practices = assessment.practice_sessions(request.user).filter(activity=activity)
    students = [
        {
            "enrolment": row,
            "name": participants.name_of(row.person),
            "outcome": certificates.outcome_of(row),
        }
        for row in Enrolment.objects.filter(activity=activity, status=S.CONFIRMED)
        .select_related("person")
        .order_by("person__last_name", "person__first_name", "id")
    ]
    context = {"activity": activity, "practices": practices, "students": students}
    return render(request, "activities/assessment_overview.html", context)


def _student_context(request, activity, row, propose=None, outcome_form=None):
    outcome = certificates.outcome_of(row)
    return {
        "activity": activity,
        "row": row,
        "name": participants.name_of(row.person),
        "progress": assessment.progress(row),
        "proposals": reinforcement.for_enrolment(row),
        "outcome": outcome,
        "propose": propose or ReinforcementProposeForm(prefix="reforc"),
        "outcome_form": outcome_form or OutcomeForm(prefix="resultat", outcome=outcome),
        "can_propose": can(request.user, REINFORCEMENT_PROPOSE, activity),
        "can_decide_outcome": can(request.user, OUTCOME, activity)
        and not (outcome and outcome.certificate_number),
    }


@never_cache
@permission_required(ASSESSMENT)
def student_view(request, pk, enrolment_pk):
    """La fitxa d'un alumne per a qui li fa classe: progrés, reforç i resultat."""
    activity = _course(pk)
    permissions.require(request.user, ASSESSMENT, activity, write=False, request=request)
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    row = _student(activity, enrolment_pk)
    return render(
        request, "activities/assessment_student.html", _student_context(request, activity, row)
    )


@never_cache
@permission_required(REINFORCEMENT_PROPOSE, write=True)
def reinforcement_propose_view(request, pk, enrolment_pk):
    activity = _course(pk)
    permissions.require(request.user, REINFORCEMENT_PROPOSE, activity, request=request)
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    row = _student(activity, enrolment_pk)
    form = ReinforcementProposeForm(request.POST, prefix="reforc")
    if form.is_valid() and run(
        request,
        form,
        lambda: reinforcement.propose(
            row,
            by=request.user,
            classes=form.cleaned_data["classes"],
            reason=form.cleaned_data["reason"],
            request=request,
        ),
        _("Proposta de reforç enviada al responsable."),
    ):
        return see_other("administration:assessment_student", activity.pk, row.pk)
    context = _student_context(request, activity, row, propose=form)
    return render(request, "activities/assessment_student.html", context)


@never_cache
@permission_required(OUTCOME, write=True)
def outcome_view(request, pk, enrolment_pk):
    activity = _course(pk)
    permissions.require(request.user, OUTCOME, activity, request=request)
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    row = _student(activity, enrolment_pk)
    form = OutcomeForm(request.POST, prefix="resultat")
    if form.is_valid() and run(
        request,
        form,
        lambda: certificates.record_outcome(
            row,
            result=form.cleaned_data["result"],
            reason=form.cleaned_data["reason"],
            by=request.user,
            request=request,
        ),
        _("Resultat desat."),
    ):
        return see_other("administration:assessment_student", activity.pk, row.pk)
    context = _student_context(request, activity, row, outcome_form=form)
    return render(request, "activities/assessment_student.html", context)


# --- El responsable: propostes de reforç (AC11) --------------------------------------------------


@never_cache
@permission_required(REINFORCEMENT_DECIDE)
@require_GET
def reinforcement_list_view(request):
    rows = [
        {
            "proposal": proposal,
            "activity": proposal.enrolment.activity,
            "name": participants.name_of(proposal.enrolment.person),
        }
        for proposal in reinforcement.open_proposals()
    ]
    return render(request, "activities/reinforcement_list.html", {"rows": rows})


@never_cache
@permission_required(REINFORCEMENT_DECIDE, write=True)
@require_http_methods(["GET", "POST"])
def reinforcement_decide_view(request, pk):
    proposal = get_object_or_404(
        ReinforcementRequest.objects.select_related(
            "enrolment__activity__catalogue_entry", "enrolment__person", "proposed_by__person"
        ),
        pk=pk,
    )
    activity = proposal.enrolment.activity
    posted = request.POST if request.method == "POST" else None
    action = request.POST.get("accio", "")
    is_open = proposal.status == ReinforcementRequest.Status.PROPOSED
    forms = [
        ReinforcementSessionForm(posted if action == "confirma" else None, prefix=f"classe{n}")
        for n in range(proposal.classes)
    ]
    reject = DecisionReasonForm(posted if action == "rebutja" else None, prefix="rebutja")
    if is_open and action == "confirma" and all([form.is_valid() for form in forms]):
        if run(
            request,
            forms[0],
            lambda: reinforcement.confirm(
                proposal,
                by=request.user,
                sessions_data=[form.cleaned_data for form in forms],
                request=request,
            ),
            _("Reforç confirmat. L'alumne ha rebut l'avís amb les dates i el preu."),
        ):
            return see_other("administration:reinforcement_proposals")
    if is_open and action == "rebutja" and reject.is_valid():
        if run(
            request,
            reject,
            lambda: reinforcement.reject(
                proposal, by=request.user, reason=reject.cleaned_data["reason"], request=request
            ),
            _("Proposta de reforç rebutjada."),
        ):
            return see_other("administration:reinforcement_proposals")
    price = reinforcement.price_for(activity)
    context = {
        "proposal": proposal,
        "activity": activity,
        "name": participants.name_of(proposal.enrolment.person),
        "forms": forms,
        "reject": reject,
        "is_open": is_open,
        "price": euros(price) if price is not None else "",
        "no_price": price is None,
    }
    return render(request, "activities/reinforcement_decide.html", context)


# --- El responsable: certificats (AC13) ----------------------------------------------------------


@never_cache
@permission_required(CERTIFICATE)
@require_http_methods(["GET", "POST"])
def certificates_view(request, pk):
    """Els alumnes confirmats d'un curs amb el seu resultat. El POST emet el certificat d'un
    alumne apte."""
    activity = _course(pk)
    form = CertificateForm(
        request.POST if request.method == "POST" else None,
        needs_level=certificates.needs_level(activity),
        default=certificates.default_level(activity),
    )
    if request.method == "POST":
        require_perm(request, CERTIFICATE, write=True)
        raw = request.POST.get("inscripcio", "")
        if not raw.isdigit():
            return HttpResponseBadRequest(_("Falta la inscripció."))
        row = _student(activity, int(raw))
        if form.is_valid() and run(
            request,
            form,
            lambda: certificates.issue(
                row, by=request.user, level=form.cleaned_data.get("level"), request=request
            ),
            lambda outcome: (
                _("Certificat emès: %(number)s.") % {"number": outcome.certificate_number}
            ),
        ):
            return see_other("administration:activity_certificates", activity.pk)
    outcomes = {
        o.enrolment_id: o for o in CourseOutcome.objects.filter(enrolment__activity=activity)
    }
    rows = [
        {
            "enrolment": row,
            "name": participants.name_of(row.person),
            "outcome": outcomes.get(row.pk),
        }
        for row in Enrolment.objects.filter(activity=activity, status=S.CONFIRMED)
        .select_related("person")
        .order_by("person__last_name", "person__first_name", "id")
    ]
    context = {
        "activity": activity,
        "rows": rows,
        "form": form,
        "can_issue": can(request.user, CERTIFICATE),
        "back_to_sheet": can(request.user, MANAGE, write=False),
    }
    return render(request, "activities/certificates.html", context)
