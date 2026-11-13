"""Participants d'una activitat i llista d'espera, a l'administració (T-M02-12, T-M02-13 i
T-M02-14; AC5, AC8 i AC16; C3; M02-4, «Per objecte»).

- **Participants** (AC8). El que es veu ho decideix `participants.listing`, al servidor, segons
  el permís de qui mira: un instructor (abast «les seves sessions») només hi entra si fa classe a
  l'activitat, i només veu els camps de C3. Fora de l'abast, «no trobat» i registre (CA-M02-16).
- **Inscripció presencial** (AC5; T-M02-14): es busca la persona pel correu; de les trobades
  només se'n mostra el nom i si és sòcia.
- **Cancel·lar una inscripció** (AC17), amb motiu, i **propostes de devolució** (T-M02-15):
  es veuen amb AC17 i les resol el tresorer (AC18). Cap devolució es fa des d'aquí.
- **Llista d'espera a mà** (AC16): canviar l'ordre, amb motiu, i oferir una plaça lliure. El servei
  torna a comprovar el permís, el motiu i les places.
- Una inscripció només s'obre dins de la seva activitat: amb l'identificador d'una altra, «no
  trobat».
"""

from django.core.paginator import Paginator
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.core.charges import euros
from apps.core.permissions import permission_required, require_perm

from .. import cancellation, guests, participants, waitlist
from .. import enrolment as enrolments
from ..forms import (
    DecisionReasonForm,
    DeskEnrolForm,
    DeskSearchForm,
    ReasonForm,
    WaitlistMoveForm,
    WaitlistOfferForm,
)
from ..models import Activity, Enrolment
from ..permissions import (
    ENROL_IN_PERSON,
    MANAGE,
    MESSAGE,
    PARTICIPANTS,
    REFUND_EXECUTE,
    REFUND_PROPOSE,
    REPORTS,
    WAITLIST,
    can,
)
from . import run, see_other

S = Enrolment.Status


def _activity(pk):
    return get_object_or_404(Activity, pk=pk)


@never_cache
@permission_required(PARTICIPANTS)
def participants_view(request, pk):
    activity = _activity(pk)
    # L'abast per objecte es comprova abans que el mètode: fora de les seves sessions, «no trobat»
    # també amb un POST (CA-M02-16).
    listing = participants.listing(activity, viewer=request.user, request=request)
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    context = {
        "activity": activity,
        "listing": listing,
        "registration_open": enrolments.is_open(activity),
        "can_manage": can(request.user, MANAGE, write=False),
        "can_waitlist": not listing.limited and can(request.user, WAITLIST),
        "can_enrol": not listing.limited and can(request.user, ENROL_IN_PERSON),
        "can_cancel": not listing.limited and can(request.user, REFUND_PROPOSE),
        "can_report": can(request.user, REPORTS, activity, write=False),
        "can_message": can(request.user, MESSAGE, activity)
        and activity.status not in ("draft", "cancelled"),
    }
    return render(request, "activities/participants.html", context)


@never_cache
@permission_required(WAITLIST, write=True)
@require_http_methods(["GET", "POST"])
def waitlist_entry_view(request, pk, enrolment_pk):
    """Una persona de la llista d'espera: canviar-ne la posició o oferir-li una plaça."""
    activity = _activity(pk)
    row = get_object_or_404(
        Enrolment.objects.select_related("person"),
        pk=enrolment_pk,
        activity=activity,
        status=S.WAITLISTED,
    )
    last = enrolments.waitlist(activity).count()
    posted = request.POST if request.method == "POST" else None
    action = request.POST.get("accio", "")
    move = WaitlistMoveForm(
        posted if action == "mou" else None,
        initial={"position": row.waitlist_position},
        last=last,
        prefix="mou",
    )
    offer = WaitlistOfferForm(posted if action == "ofereix" else None, prefix="ofereix")
    if action == "mou" and move.is_valid():
        done = run(
            request,
            move,
            lambda: waitlist.move(
                row,
                move.cleaned_data["position"],
                by=request.user,
                reason=move.cleaned_data["reason"],
                request=request,
            ),
            _("Posició canviada."),
        )
        if done:
            return see_other("administration:activity_participants", activity.pk)
    if action == "ofereix" and offer.is_valid():
        done = run(
            request,
            offer,
            lambda: waitlist.offer_to(
                row, by=request.user, reason=offer.cleaned_data["reason"], request=request
            ),
            _("Plaça oferta."),
        )
        if done:
            return see_other("administration:activity_participants", activity.pk)
    context = {
        "activity": activity,
        "row": row,
        "last": last,
        "move": move,
        "offer": offer,
        "free": enrolments.free_places(activity),
        "registration_open": enrolments.is_open(activity),
    }
    return render(request, "activities/waitlist_entry.html", context)


@never_cache
@permission_required(ENROL_IN_PERSON, write=True)
@require_http_methods(["GET", "POST"])
def desk_enrol_view(request, pk):
    """Inscripció presencial (AC5): primer es busca la persona pel correu; després es tria una de
    les trobades o se'n crea una. El servei torna a comprovar el permís i les regles."""
    activity = _activity(pk)
    context = {"activity": activity, "registration_open": enrolments.is_open(activity)}
    template = "activities/desk_enrol.html"
    step = request.POST.get("pas", "")
    search = DeskSearchForm(request.POST if step else None)
    if request.method != "POST" or not search.is_valid():
        return render(request, template, {**context, "search": search})
    email = search.cleaned_data["email"]
    candidates = guests.find_people(email)
    form = DeskEnrolForm(request.POST if step == "inscriu" else None, candidates=candidates)
    if step == "inscriu" and form.is_valid():
        data = form.cleaned_data
        done = run(
            request,
            form,
            lambda: guests.enrol_desk(
                activity,
                by=request.user,
                person=form.chosen(),
                first_name=data["first_name"],
                last_name=data["last_name"],
                email=email,
                accepts_privacy=data["accept_privacy"],
                is_adult=data["is_adult"],
                request=request,
            ),
            lambda row: _("Inscripció feta: %(status)s.") % {"status": row.get_status_display()},
        )
        if done:
            return see_other("administration:activity_participants", activity.pk)
    rows = [
        {"person": person, "member": not guests.needs_adult_declaration(person)}
        for person in candidates
    ]
    context.update(search=search, form=form, email=email, rows=rows, searched=True)
    return render(request, template, context)


@never_cache
@permission_required(REFUND_PROPOSE, write=True)
@require_http_methods(["GET", "POST"])
def enrolment_cancel_view(request, pk, enrolment_pk):
    """El club cancel·la una inscripció viva, amb motiu (AC17). Si estava pagada, queda una
    proposta de devolució per al tresorer."""
    activity = _activity(pk)
    row = get_object_or_404(
        Enrolment.objects.select_related("person", "charge"),
        pk=enrolment_pk,
        activity=activity,
        status__in=Enrolment.LIVE,
    )
    form = ReasonForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        done = run(
            request,
            form,
            lambda: cancellation.cancel_enrolment(
                row, actor=request.user, reason=form.cleaned_data["reason"], request=request
            ),
            lambda proposal: (
                _("Inscripció cancel·lada. Hi ha una proposta de devolució.")
                if proposal is not None
                else _("Inscripció cancel·lada.")
            ),
        )
        if done:
            if can(request.user, PARTICIPANTS, activity, write=False):
                return see_other("administration:activity_participants", activity.pk)
            return see_other("administration:home")
    context = {
        "activity": activity,
        "row": row,
        "form": form,
        "paid": row.charge is not None and row.charge.status == "paid",
        "back": can(request.user, PARTICIPANTS, activity, write=False),
    }
    return render(request, "activities/enrolment_cancel.html", context)


PROPOSAL_FILTERS = (
    ("", _("Totes")),
    ("proposed", _("Per resoldre")),
    ("rejected", _("Rebutjades")),
    ("done", _("Fetes")),
)


@never_cache
@permission_required(REFUND_PROPOSE)
@require_GET
def refund_proposals_view(request):
    """Propostes de devolució (AC17 per veure-les; AC18 per resoldre-les)."""
    status = request.GET.get("estat", "proposed")
    if status not in {key for key, _label in PROPOSAL_FILTERS}:
        status = ""
    rows = cancellation.proposals()
    if status:
        rows = rows.filter(status=status)
    page = Paginator(rows, 25).get_page(request.GET.get("pagina"))
    context = {
        "page": page,
        "rows": [_proposal_row(proposal) for proposal in page],
        "status": status,
        "filters": PROPOSAL_FILTERS,
    }
    return render(request, "activities/refund_proposals.html", context)


def _proposal_row(proposal) -> dict:
    person = proposal.enrolment.person
    return {
        "proposal": proposal,
        "activity": proposal.enrolment.activity,
        "name": f"{person.first_name} {person.last_name}".strip(),
        "amount": euros(proposal.amount_cents),
    }


@never_cache
def refund_proposal_view(request, pk):
    """Una proposta: es veu amb AC17 i es rebutja, amb motiu, amb AC18 (el permís es comprova
    abans que el mètode). Fer la devolució és del 05b."""
    if request.method == "POST":
        require_perm(request, REFUND_EXECUTE, write=True)
    else:
        require_perm(request, REFUND_PROPOSE)
    if request.method not in ("GET", "POST"):
        return HttpResponseNotAllowed(["GET", "POST"])
    proposal = get_object_or_404(cancellation.proposals(), pk=pk)
    form = DecisionReasonForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        done = run(
            request,
            form,
            lambda: cancellation.reject_proposal(
                proposal, by=request.user, reason=form.cleaned_data["reason"], request=request
            ),
            _("Proposta rebutjada. Queda al registre d'activitat amb el motiu."),
        )
        if done:
            return see_other("administration:refund_proposal", proposal.pk)
    context = {
        **_proposal_row(proposal),
        "form": form,
        "can_decide": proposal.status == "proposed" and can(request.user, REFUND_EXECUTE),
    }
    return render(request, "activities/refund_proposal.html", context)
