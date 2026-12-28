"""Informes operatius (T-M02-24b): ocupació de les activitats i horari per imprimir (AC20) i
participants d'una activitat (AC8; P-1080 B, decisió 130), amb les descàrregues en CSV.

Els serveis (`reports.py`) comproven el permís i l'abast (l'instructor, només les activitats on fa
classe; fora, «no trobat» i registre) i decideixen què es veu (C3). Les pàgines s'imprimeixen o es
desen com a PDF des del navegador (decisió 079). El CSV dels participants porta noms: es baixa
amb un POST i queda al registre; el de l'ocupació només porta recomptes (GET).
"""

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.core.charges import can_record_manual_payment, euros
from apps.core.permissions import has_perm, permission_required, request_permissions
from apps.members import non_members, roster
from apps.members.permissions import P24, P25

from .. import guardians, reports, requirement_acceptance
from ..models import Activity, Enrolment
from ..permissions import (
    CERTIFICATIONS,
    ENROL_IN_PERSON,
    PARTICIPANT_CARD,
    PARTICIPANTS,
    REPORTS,
    REQUIREMENTS_ACCEPT,
    can,
    responsible_for,
)
from .participant_manage import actions as manage_actions


def _csv(content: bytes, name: str) -> HttpResponse:
    response = HttpResponse(content, content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response


def _amount(cents: int) -> str:
    return format_html(
        '<span class="import">{}</span>', euros(cents)
    )  # no es parteix en dues línies


@never_cache
@permission_required(REPORTS)
@require_GET
def occupancy_view(request):
    if request.GET.get("format") == "csv":
        return _csv(reports.occupancy_csv(viewer=request.user), "ocupacio-activitats.csv")
    perms = request_permissions(request)
    rows = [  # «Participants», només amb AC8 sobre l'activitat; la pantalla ho torna a comprovar
        (row, has_perm(request.user, PARTICIPANTS, row.activity, permissions=perms))
        for row in reports.occupancy(viewer=request.user)
    ]
    names = has_perm(request.user, PARTICIPANTS, permissions=perms)
    return render(request, "activities/reports.html", {"rows": rows, "names": names})


@never_cache
@permission_required(PARTICIPANTS)
@require_http_methods(["GET", "POST"])
def participants_view(request, pk):
    activity = get_object_or_404(Activity, pk=pk)
    if request.method == "POST":
        content = reports.participants_csv(activity, viewer=request.user, request=request)
        return _csv(content, f"participants-activitat-{activity.pk}.csv")
    headers, rows, member_ids, enrolments = reports.participants_table(
        activity, viewer=request.user, request=request
    )
    # A la pantalla, el preu en euros (B18); el CSV el deixa en cèntims, per fer-hi càlculs.
    if (cents := _("Preu (cèntims)")) in headers:
        i = headers.index(cents)
        headers = [*headers[:i], _("Preu"), *headers[i + 1 :]]
        rows = [[*c[:i], "—" if c[i] is None else _amount(c[i]), *c[i + 1 :]] for c in rows]
    # Cada cel·la amb la seva capçalera: a 390 px la taula es llegeix per targetes (data-etiqueta).
    rows = [list(zip(headers, cells, strict=True)) for cells in rows]
    # El nom obre la fitxa resumida amb AC32 en aquesta activitat (P-1137 C) o «Socis: llista».
    perms = request_permissions(request)
    linked = has_perm(request.user, roster.LIST, permissions=perms) or has_perm(
        request.user, PARTICIPANT_CARD, activity, permissions=perms
    )
    links = [
        linked
        and pk
        and reverse("administration:activity_participant_card", args=[activity.pk, e.pk])
        for pk, e in zip(member_ids, enrolments, strict=True)
    ]  # R18-03: el nom obre la fitxa resumida (diàleg); el servei torna a comprovar el permís
    # ENC-138: el de qui no és soci, la seva fitxa, amb P24 o, amb P25, si l'activitat és seva
    reachable = has_perm(request.user, P24, permissions=perms) or (
        has_perm(request.user, P25, permissions=perms) and responsible_for(request.user, activity)
    )
    file_urls = [
        reverse("administration:non_member_detail", args=[e.person_id])
        if reachable and not member_pk and non_members.has_file(request, e.person)
        else None
        for member_pk, e in zip(member_ids, enrolments, strict=True)
    ]
    # R18-08 (RN-M02-65; AC30): «Accepta els requisits», només amb el permís i a qui li'n falten.
    # Amagar el botó no és el control: la pantalla i el servei tornen a comprovar AC30.
    accept = can(request.user, REQUIREMENTS_ACCEPT, activity)
    accept_urls = [
        reverse("administration:activity_accept_requirements", args=[activity.pk, e.pk])
        if accept and requirement_acceptance.needs_acceptance(e)
        else None
        for e in enrolments
    ]
    # ENC-005: «Gestiona», només si el compte hi pot fer alguna cosa (la pantalla ho torna a mirar)
    manage_urls = [
        reverse("administration:activity_participant_manage", args=[activity.pk, e.pk])
        if manage_actions(request.user, activity, e)
        else None
        for e in enrolments
    ]
    # ENC-025: el representant que falta, només a qui el pot registrar (AC5) des de «Gestiona».
    desk = can(request.user, ENROL_IN_PERSON, activity)
    unguarded = [desk and e.status in Enrolment.LIVE and guardians.missing(e) for e in enrolments]
    # ENC-054 (RN-M02-69): «Falta l'autorització», per a tothom qui veu la llista; cap edat ni data
    unauthorised = [guardians.unauthorised(e) for e in enrolments]
    # ENC-027: el pagament a mà del càrrec (M14); la ruta i el servei ho tornen a comprovar
    pay_urls = [
        reverse("administration:treasury_manual_payment", args=[e.charge_id])
        if e.charge and can_record_manual_payment(request.user, e.charge, permissions=perms)
        else None
        for e in enrolments
    ]
    # ENC-045: «Titulacions…», només amb AC29 d'edició i d'un soci (P-572, opció A; les d'un no soci
    # s'obren des de la seva fitxa, ENC-138), mai de qui ho mira; la pantalla ho torna a comprovar.
    certify = has_perm(request.user, CERTIFICATIONS, write=True, permissions=perms)
    cert_urls = [
        reverse("administration:person_certifications", args=[e.person_id])
        if certify and member_pk and e.person_id != request.user.person_id
        else None
        for member_pk, e in zip(member_ids, enrolments, strict=True)
    ]
    actions = (accept_urls, manage_urls, pay_urls, cert_urls)
    context = {
        "activity": activity,
        "headers": headers,
        "rows": list(zip(rows, links, file_urls, *actions, unguarded, unauthorised, strict=True)),
        "has_actions": any(map(any, actions)),
        "reports_link": has_perm(request.user, REPORTS, permissions=perms),
    }
    return render(request, "activities/report_participants.html", context)


@never_cache
@permission_required(PARTICIPANTS)
@require_GET
def participant_card_view(request, pk, enrolment_pk):
    """R18-03 (P-1114): la fitxa resumida d'un participant. Amb HTMX, només el diàleg; sense, la
    pàgina sencera (el mateix permís i la mateixa vista: el diàleg no és cap control)."""
    activity = get_object_or_404(Activity, pk=pk)
    card = reports.participant_card(activity, enrolment_pk, viewer=request.user, request=request)
    context = {"activity": activity, "card": card}
    if request.headers.get("HX-Request"):
        return render(request, "activities/_participant_card.html", context)
    return render(request, "activities/participant_card.html", context)


@never_cache
@permission_required(REPORTS)
@require_GET
def schedule_view(request, pk):
    activity = get_object_or_404(Activity, pk=pk)
    data = reports.schedule(activity, viewer=request.user, request=request)
    return render(
        request, "activities/report_schedule.html", {"activity": activity, "schedule": data}
    )
