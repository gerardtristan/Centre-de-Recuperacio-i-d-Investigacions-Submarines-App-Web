"""Inscriure's i «Les meves activitats», amb el compte personal (T-M02-11 i T-M02-22; AC2 i AC3;
P-M02-C passos 1 a 5; CA-M02-06, 10, 12 i 13; RN-M02-25).

- **Només el propi.** Totes aquestes rutes demanen la sessió de l'àrea personal (el middleware) i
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
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core import audit
from apps.core.charges import euros

from .. import enrolment as enrolments
from .. import extensions, ics, public, waitlist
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
        for name, field in section.fields(activity, person).items():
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


@never_cache
@require_http_methods(["GET", "POST"])
def enrol_view(request, pk):
    """«Inscriure'm» amb el compte personal: què et correspon i confirmar."""
    shown = _public_activity(pk)
    activity = Activity.objects.get(pk=pk)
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
        "sessions": activity.sessions.filter(cancelled=False) if activity.kind == "course" else (),
        "blocks": activity.programme_blocks.all() if activity.kind == "outing" else (),
        "offer_open": (
            enrolment.status == S.OFFERED
            and enrolment.offer_expires_at is not None
            and enrolment.offer_expires_at > now
        ),
        "warning_lines": enrolment.requirements_warning.splitlines(),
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
    body = ics.build(activity, activity.sessions.all())
    response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="activitat-{activity.pk}.ics"'
    return response
