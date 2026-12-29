"""«Les meves activitats» i el calendari d'una inscripció (T-M02-22b; C16; RN-M02-25 i 45).

Àrea personal (sessió obligatòria): només les inscripcions de la persona del compte. El calendari
`.ics` és d'una inscripció seva (si no, «no trobat») i no porta mai cap persona (`ics.build`).
El certificat (T-M02-22c) és la mateixa pàgina per imprimir que la de l'administració (T-M02-19b),
només d'una inscripció seva amb el certificat emès (si no, «no trobat»).
Els blocs d'altres mòduls (el material del 03) surten amb `extensions.detail_sections`.
«El meu progrés» (T-M02-17c; HU-M02-14) és d'una inscripció seva a un curs amb pràctiques:
només el resultat i l'observació de les seves pràctiques (`assessment.progress`).
Una plaça oferta (ENC-005 (b); C-28): «Accepta la plaça» o «No la vull», només d'una inscripció
seva; el servei torna a comprovar el titular, l'estat i el termini (`deadlines`).
"""

from itertools import groupby

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.payments import checkout

from .. import (
    assessment,
    attendance,
    certificates,
    deadlines,
    extensions,
    ics,
    member_cancellation,
)
from ..models import Activity, Enrolment, Session
from . import see_other


def _person(request):
    person = getattr(request.user, "person", None)
    if person is None:
        raise Http404
    return person


def _own_sessions(enrolment):
    """Les sessions d'una inscripció (RN-M02-25): les del grup i els reforços d'aquest alumne, mai
    els d'un altre (T-M02-18)."""
    return enrolment.activity.sessions.filter(
        Q(reinforcement_for=None) | Q(reinforcement_for=enrolment)
    ).select_related("place")


def _agenda(person):
    """L'horari de «Les meves activitats» (C16; T-DX-112, Horario): les properes sessions no
    cancel·lades de les inscripcions amb plaça (no la llista d'espera), per dia (data local)."""
    live = Enrolment.objects.filter(person=person, status__in=Enrolment.OCCUPYING)
    sessions = (
        Session.objects.filter(
            activity__enrolments__in=live, cancelled=False, ends_at__gte=timezone.now()
        )
        .filter(Q(reinforcement_for=None) | Q(reinforcement_for__in=live))
        .select_related("activity", "place")
        .order_by("starts_at")
        .distinct()
    )
    by_day = groupby(sessions, key=lambda s: timezone.localtime(s.starts_at).date())
    return [(day, list(items)) for day, items in by_day]


@never_cache
@require_GET
def my_activities_view(request):
    person = _person(request)
    rows = []
    enrolments = list(
        Enrolment.objects.filter(person=person)
        .select_related("activity__place", "charge")
        .prefetch_related("reinforcement_requests__charge")
        .order_by("-activity__starts_on", "-pk")
    )
    reviews = checkout.under_review([row.charge_id for row in enrolments if row.charge_id])
    live = {row.activity_id for row in enrolments if row.status in Enrolment.LIVE}
    for row in enrolments:
        found = []
        # Els blocs són de la persona i l'activitat: si s'hi va tornar a inscriure, un sol cop.
        if row.status in Enrolment.LIVE or row.activity_id not in live:
            found = extensions.detail_sections(
                row.activity, place=extensions.PLACE_PERSONAL, viewer=request.user, person=person
            )
        sections = [
            render_to_string(section.template_name, {**data, "activity": row.activity}, request)
            for section, data in found
        ]
        guest = row.channel == Enrolment.Channel.GUEST
        leave = None if guest else member_cancellation.route(row)
        rows.append(
            {
                "enrolment": row,
                "live": row.status in Enrolment.LIVE,
                "review": reviews.get(row.charge_id),  # MAN-65: «No tornis a pagar»
                "certificate": certificates.certificate(row),
                "progress": _has_practices(row),
                # R18-10 (RN-M02-67): cancel·lar o demanar la baixa; un convidat, cap de les dues.
                "leave": leave,
                "request": row.leave_requests.order_by("pk").last(),  # ENC-076: l'última
                "sections": sections,
            }
        )
    context = {
        "rows": rows,
        "attended": attendance.attendance_for(person),
        "agenda": _agenda(person),
    }
    return render(request, "activities/my_activities.html", context)


def _has_practices(row) -> bool:
    return (
        row.activity.kind == Activity.Kind.COURSE
        and row.status in Enrolment.LIVE
        and Session.objects.filter(
            activity_id=row.activity_id, is_practice=True, cancelled=False
        ).exists()
    )


@never_cache
@require_POST
def offer_answer_view(request, pk):
    """ENC-005 (b): la persona respon la plaça que li han ofert."""
    row = get_object_or_404(Enrolment, pk=pk, person=_person(request))
    action = request.POST.get("accio")
    if action not in ("accepta", "rebutja"):
        raise Http404
    accept = action == "accepta"
    try:
        if accept:
            deadlines.accept_offer(row, actor=request.user, request=request)
        else:
            deadlines.decline_offer(row, actor=request.user, request=request)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    else:
        messages.success(
            request,
            _("Plaça acceptada.") if accept else _("D'acord: la plaça passa a una altra persona."),
        )
    return see_other("activities:mine")


@never_cache
@require_GET
def enrolment_progress_view(request, pk):
    """«El meu progrés» d'una inscripció seva (si no, «no trobat»); cap dada d'altres alumnes."""
    row = get_object_or_404(
        Enrolment.objects.select_related("activity"), pk=pk, person=_person(request)
    )
    if not _has_practices(row):
        raise Http404
    context = {"activity": row.activity, "rows": assessment.progress(row)}
    return render(request, "activities/my_progress.html", context)


@never_cache
@require_GET
def enrolment_calendar_view(request, pk):
    row = get_object_or_404(
        Enrolment.objects.select_related("activity__place"),
        pk=pk, person=_person(request), status__in=Enrolment.LIVE,
    )  # fmt: skip
    activity = row.activity
    body = ics.build(activity, _own_sessions(row))
    response = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="activitat-{activity.pk}.ics"'
    return response


@never_cache
@require_GET
def enrolment_certificate_view(request, pk):
    row = get_object_or_404(
        Enrolment.objects.select_related("person", "activity"), pk=pk, person=_person(request)
    )
    data = certificates.certificate(row)
    if data is None:
        raise Http404
    context = {"certificate": data, "activity": row.activity, "personal": True}
    return render(request, "activities/certificate.html", context)
