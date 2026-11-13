"""Participants d'una activitat i llista d'espera, a l'administració (T-M02-12, T-M02-13 i
T-M02-14; AC5, AC8 i AC16; C3; M02-4, «Per objecte»).

- **Participants** (AC8). El que es veu ho decideix `participants.listing`, al servidor, segons
  el permís de qui mira: un instructor (abast «les seves sessions») només hi entra si fa classe a
  l'activitat, i només veu els camps de C3. Fora de l'abast, «no trobat» i registre (CA-M02-16).
- **Inscripció presencial** (AC5; T-M02-14): es busca la persona pel correu; de les trobades
  només se'n mostra el nom i si és sòcia.
- **Llista d'espera a mà** (AC16): canviar l'ordre, amb motiu, i oferir una plaça lliure. El servei
  torna a comprovar el permís, el motiu i les places.
- Una inscripció només s'obre dins de la seva activitat: amb l'identificador d'una altra, «no
  trobat».
"""

from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.permissions import permission_required

from .. import enrolment as enrolments
from .. import guests, participants, waitlist
from ..forms import DeskEnrolForm, DeskSearchForm, WaitlistMoveForm, WaitlistOfferForm
from ..models import Activity, Enrolment
from ..permissions import ENROL_IN_PERSON, MANAGE, PARTICIPANTS, WAITLIST, can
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
