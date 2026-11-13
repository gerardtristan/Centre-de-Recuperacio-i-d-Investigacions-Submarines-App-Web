"""Inscriure's i «Les meves activitats», amb el compte personal (T-M02-11 i T-M02-22; AC2 i AC3;
P-M02-C passos 1 a 5; CA-M02-06, 10, 12 i 13; RN-M02-25).

- **Convidat** (T-M02-14): `/activitats/{id}/inscripcio/` és pública. Sense sessió personal hi
  surt el formulari del convidat, amb límit de peticions per origen i una resposta que no
  revela si l'adreça ja tenia compte o inscripció.
- **Només el propi.** La resta de rutes demanen la sessió de l'àrea personal (el middleware) i
  treballen amb la persona del compte. Una inscripció d'una altra persona, o que no existeix,
  respon «no trobat» i en deixa l'intent al registre, sense dir quin dels dos casos és.
- **Cap dada d'altres persones:** ni noms d'inscrits, ni quanta gent espera davant; de la llista
  d'espera només es mostra la posició pròpia.
- **El pagament no es dona mai per fet des del navegador:** aquí només es veu l'estat. La pantalla
  de pagament és del 05b, que encara no existeix; fins llavors es mostra l'import i el termini.
- Els errors de regla de negoci (activitat tancada, ja inscrit, només per a socis, requisits en
  mode de bloqueig) surten com a missatge, sense desar res.
"""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.accounts import limits
from apps.accounts.security import AREA_PERSONAL, client_ip
from apps.accounts.sessions import session_area_is_valid
from apps.core import audit
from apps.core.charges import euros

from .. import (
    assessment,
    attendance,
    cancellation,
    certificates,
    extensions,
    guests,
    ics,
    public,
    reinforcement,
    waitlist,
)
from .. import enrolment as enrolments
from ..forms import GuestEnrolForm
from ..models import Activity, Enrolment
from . import see_other

S = Enrolment.Status
ACCOUNT = Enrolment.Channel.ACCOUNT
# Amb aquests estats la persona hi va (o hi pot anar): té horari i calendari.
WITH_SCHEDULE = (S.PENDING_PAYMENT, S.CONFIRMED)


def _public_activity(pk):
    try:
        return public.get_activity(pk)
    except public.NotFound:
        raise Http404 from None


def _section_form(activity, person, data=None):
    """Formulari amb les preguntes que hi afegeixen altres mòduls (el 03 hi posarà el material)."""
    fields, owners = {}, {}
    for section in extensions.enrolment_sections():
        for name, field in section.fields(activity, person).items():  # person: None = convidat
            key = f"{section.key}-{name}"
            fields[key] = field
            owners[key] = (section.key, name)
    form = type("EnrolmentForm", (forms.Form,), fields)(data)
    form.owners = owners
    return form


def _answers(form) -> dict:
    answers = {}
    for key, (section, name) in form.owners.items():
        answers.setdefault(section, {})[name] = form.cleaned_data.get(key)
    return answers


@login_not_required
@never_cache
@require_http_methods(["GET", "POST"])
def enrol_view(request, pk):
    """«Inscriure'm». Pàgina pública declarada: amb la sessió de l'àrea personal, la inscripció
    és la del compte; sense, és la d'un convidat (si l'activitat admet no socis). Una sessió
    d'administració no hi compta."""
    shown = _public_activity(pk)
    activity = Activity.objects.get(pk=pk)
    if not session_area_is_valid(request, AREA_PERSONAL):
        return _enrol_as_guest(request, shown, activity)
    return _enrol_with_account(request, shown, activity)


def _enrol_with_account(request, shown, activity):
    person = request.user.person
    existing = enrolments.live_enrolment(activity, person)
    if existing is not None:
        return see_other("activities:my_detail", existing.pk)
    context = {"activity": shown, "open": enrolments.is_open(activity)}
    try:
        quote = enrolments.quote(activity, person)
    except enrolments.NonMembersNotAllowed as error:
        return render(
            request,
            "activities/enrol.html",
            {**context, "members_only": error.messages[0]},
        )
    form = _section_form(activity, person, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            row = enrolments.enrol(
                activity,
                person,
                channel=ACCOUNT,
                actor=request.user,
                answers=_answers(form),
                request=request,
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            if row.status == S.WAITLISTED:
                messages.success(request, _("T'hem apuntat a la llista d'espera."))
            elif row.status == S.CONFIRMED:
                messages.success(request, _("Inscripció confirmada."))
            else:
                messages.success(request, _("Inscripció feta. Queda pendent de pagament."))
            return see_other("activities:my_detail", row.pk)
    free = enrolments.free_places(activity)
    context.update(
        form=form,
        quote=quote,
        blocked=quote.requirements.blocking,
        warnings=() if quote.requirements.blocking else quote.requirements.warnings,
        will_wait=free == 0 or enrolments.waitlist(activity).exists(),
        payment_hours=activity.payment_window_hours,
    )
    return render(request, "activities/enrol.html", context)


# --- Sense compte: el convidat (T-M02-14 i T-M02-34) --------------------------------------------

SENT_KEY = "activities_guest_enrolment_sent"


def _enrol_as_guest(request, shown, activity):
    """Formulari públic del convidat. La resposta després d'enviar és sempre la mateixa: no diu
    si l'adreça ja tenia un compte o una inscripció."""
    login_url = f"{reverse('accounts:login')}?next={request.path}"
    context = {"activity": shown, "open": enrolments.is_open(activity), "login_url": login_url}
    template = "activities/enrol_guest.html"
    if request.method == "GET" and request.session.get(SENT_KEY) == activity.pk:
        del request.session[SENT_KEY]
        return render(request, template, {**context, "sent": True})
    if not context["open"]:
        return render(request, template, context)
    if not activity.open_to_non_members:
        return render(request, template, {**context, "members_only": True})
    texts = guests.current_texts()
    if texts is None:
        return render(request, template, {**context, "unavailable": True}, status=503)
    sections = _section_form(activity, None, request.POST if request.method == "POST" else None)
    form = GuestEnrolForm(request.POST if request.method == "POST" else None)
    status = 200
    if request.method == "POST" and form.is_valid() and sections.is_valid():
        data = form.cleaned_data
        with transaction.atomic():
            if limits.start_guest_enrolment(client_ip(request)) is None:
                form.add_error(
                    None, _("S'han enviat massa inscripcions seguides. Torna-ho a provar més tard.")
                )
                status = 429
            else:
                try:
                    guests.enrol_guest(
                        activity,
                        first_name=data["first_name"],
                        last_name=data["last_name"],
                        email=data["email"],
                        accepts_privacy=data["accept_privacy"],
                        is_adult=data["is_adult"],
                        answers=_answers(sections),
                        request=request,
                    )
                except ValidationError as error:
                    form.add_error(None, error)
        if not form.errors:
            request.session[SENT_KEY] = activity.pk
            return see_other("activities:enrol", activity.pk)
    context.update(
        form=form,
        sections=sections,
        privacy=texts[guests.PRIVACY_KIND],
        free=activity.price_non_member_cents == 0,
        price=euros(activity.price_non_member_cents),
        will_wait=enrolments.free_places(activity) == 0 or enrolments.waitlist(activity).exists(),
    )
    return render(request, template, context, status=status)


def _row(enrolment) -> dict:
    activity = enrolment.activity
    return {
        "enrolment": enrolment,
        "activity": activity,
        "price": euros(enrolment.price_cents),
        "free": enrolment.price_cents == 0,
        "has_schedule": enrolment.status in WITH_SCHEDULE,
    }


def _own(request):
    return Enrolment.objects.filter(person=request.user.person).select_related("activity", "charge")


def _own_enrolment(request, pk) -> Enrolment:
    enrolment = _own(request).filter(pk=pk).first()
    if enrolment is None:
        audit.record(
            audit.Action.PERSONAL_AREA_NOT_FOUND,
            actor=request.user,
            target=Enrolment.objects.filter(pk=pk).first(),
            details={"object": "activities.enrolment", "id": pk},
            request=request,
        )
        raise Http404
    return enrolment


@never_cache
@require_GET
def my_activities_view(request):
    """Les meves activitats: les inscripcions pròpies, de la més recent a la més antiga."""
    rows = [_row(e) for e in _own(request).order_by("-activity__starts_on", "-id")]
    return render(request, "activities/my_activities.html", {"rows": rows})


@never_cache
@require_GET
def my_activity_view(request, pk):
    enrolment = _own_enrolment(request, pk)
    activity = enrolment.activity
    now = timezone.now()
    sections = extensions.detail_sections(
        activity, place="personal", viewer=request.user, person=request.user.person
    )
    context = {
        **_row(enrolment),
        "sessions": assessment.own_sessions(enrolment).filter(cancelled=False)
        if activity.kind == "course"
        else (),
        "blocks": activity.programme_blocks.all() if activity.kind == "outing" else (),
        "offer_open": (
            enrolment.status == S.OFFERED
            and enrolment.offer_expires_at is not None
            and enrolment.offer_expires_at > now
        ),
        "warning_lines": enrolment.requirements_warning.splitlines(),
        "can_cancel": cancellation.can_cancel_own(enrolment, now),
        # «El meu progrés» (HU-M02-14): només d'un curs i només el propi.
        "progress": assessment.progress(enrolment) if activity.kind == "course" else (),
        "reinforcements": [
            {
                "proposal": proposal,
                "price": euros(proposal.price_cents or 0),
                "sessions": enrolment.reinforcement_sessions.filter(cancelled=False),
            }
            for proposal in reinforcement.for_enrolment(enrolment).filter(status="confirmed")
        ],
        "outcome": certificates.outcome_of(enrolment),
        "attended": [
            item["dates"]
            for item in attendance.attendance_for(request.user.person)
            if item["activity"].pk == activity.pk
        ],
        "live": enrolment.status in Enrolment.LIVE,
        "sections": sections,
        "public": activity.status in public.PUBLIC_STATUSES,
    }
    return render(request, "activities/my_activity.html", context)


@never_cache
@require_POST
def my_offer_view(request, pk):
    """Acceptar o rebutjar una plaça oferta (RN-M02-09)."""
    enrolment = _own_enrolment(request, pk)
    accept = request.POST.get("resposta") == "accepta"
    try:
        if accept:
            row = waitlist.accept_offer(enrolment, actor=request.user, request=request)
        else:
            row = waitlist.decline_offer(enrolment, actor=request.user, request=request)
    except ValidationError as error:
        messages.error(request, error.messages[0])
        return see_other("activities:my_detail", enrolment.pk)
    if not accept:
        messages.success(request, _("Has rebutjat la plaça. L'oferim a la persona següent."))
    elif row.status == S.CONFIRMED:
        messages.success(request, _("Plaça acceptada. Inscripció confirmada."))
    else:
        messages.success(request, _("Plaça acceptada. Queda pendent de pagament."))
    return see_other("activities:my_detail", enrolment.pk)


@never_cache
@require_GET
def my_calendar_view(request, pk):
    """L'horari per al calendari (RN-M02-25): només la pròpia activitat i les seves sessions, cap
    dada de cap persona."""
    enrolment = _own_enrolment(request, pk)
    if enrolment.status not in WITH_SCHEDULE:
        raise Http404
    activity = enrolment.activity
    body = ics.build(activity, assessment.own_sessions(enrolment))
    response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="activitat-{activity.pk}.ics"'
    return response


@never_cache
@require_http_methods(["GET", "POST"])
def my_cancel_view(request, pk):
    """Cancel·lar la pròpia inscripció (AC4; RN-M02-12): només abans de la data límit. No es
    demana cap motiu escrit. Si ja estava pagada, el que es crea és una proposta de devolució:
    aquí no es torna cap diner."""
    enrolment = _own_enrolment(request, pk)
    if not cancellation.can_cancel_own(enrolment):
        messages.error(
            request,
            _("Aquesta inscripció ja no es pot cancel·lar des d'aquí. Parla amb el club."),
        )
        return see_other("activities:my_detail", enrolment.pk)
    if request.method == "POST":
        try:
            proposal = cancellation.cancel_enrolment(enrolment, actor=request.user, request=request)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            if proposal is not None:
                messages.success(
                    request,
                    _(
                        "Inscripció cancel·lada. Hem obert una proposta de devolució, que "
                        "revisarà el tresorer."
                    ),
                )
            else:
                messages.success(request, _("Inscripció cancel·lada."))
        return see_other("activities:my_detail", enrolment.pk)
    context = {
        **_row(enrolment),
        "paid": enrolment.charge is not None and enrolment.charge.status == "paid",
    }
    return render(request, "activities/my_cancel.html", context)


@never_cache
@require_GET
def my_certificate_view(request, pk):
    """El certificat del club d'un curs propi (AC3; RN-M02-16): una pàgina per imprimir o desar
    com a PDF des del navegador. Sense certificat emès, «no trobat»."""
    enrolment = _own_enrolment(request, pk)
    data = certificates.certificate(enrolment)
    if data is None:
        raise Http404
    return render(
        request, "activities/my_certificate.html", {"certificate": data, "enrolment": enrolment}
    )
