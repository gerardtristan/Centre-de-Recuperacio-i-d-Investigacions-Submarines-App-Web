"""Llistat i detall públics de les activitats (T-M02-08b; RN-M02-24, 25 i 45; CA-M02-05 i 48).

Rutes públiques declarades (`login_not_required`, RN-40): només llegeixen `public.py`, que no
dona cap dada personal ni les notes, el centre habitual, la còpia estàndard o el cost de material.
Una activitat que no és pública és «no trobat». Els enllaços «Inscriu-te» porten a la inscripció
del soci (àrea personal) o a la del convidat, que tornen a comprovar-ho tot.

A qui ha entrat, la fitxa li diu abans del botó quins requisits li falten (P0-4 de l'auditoria de
disseny; P-987 A), amb el mateix servei que la inscripció (`requirements.check`): en mode «avisa»
el botó hi és amb l'avís; en mode «bloqueja», no. Al soci no se li ofereix «sense ser soci».

Qui hi té plaça hi veu «Com va» (ENC-172) en lloc del botó: només la persona del compte personal,
com a l'inici; el representant d'un menor, no. Amb sessió, la pàgina no es desa enlloc.
"""

from django.contrib.auth.decorators import login_not_required
from django.http import Http404
from django.shortcuts import render
from django.utils.cache import add_never_cache_headers
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_GET

from apps.members.services import is_member
from apps.members.templatetags.member_notices import payable_enrolments, session_person

from .. import public, requirements, saved
from ..journey import activity_journeys
from ..models import Activity

KINDS = (("", _("Totes")), *Activity.Kind.choices)


@login_not_required
@require_GET
def public_list_view(request):
    kind = Activity.Kind.read(request.GET.get("classe", ""))
    context = {"activities": public.public_list(kind=kind), "kind": kind, "kinds": KINDS}
    own = session_person({"user": request.user})
    if own:  # ENC-167: les que té guardades, només a ella
        context["saved"] = saved.saved_pks(own)
    response = render(request, "activities/public_list.html", context)
    if own:
        add_never_cache_headers(response)
    return response


@login_not_required
@require_GET
def public_detail_view(request, pk):
    try:
        activity = public.get_activity(pk)
    except public.NotFound as error:
        raise Http404 from error
    context = {"activity": activity}
    person = getattr(request.user, "person", None)
    if person is not None and activity.registration_open:
        context["check"] = requirements.check(Activity.objects.get(pk=pk), person)
        context["member"] = is_member(person)
    if own := session_person({"user": request.user}):
        found = activity_journeys(own, activity=pk, payable=payable_enrolments(own))
        context["saved"] = saved.saved_pks(own)  # ENC-167
        context["journeys"] = [journey | {"titol": ""} for journey in found]  # «Com va»
    response = render(request, "activities/public_detail.html", context)
    if request.user.is_authenticated:  # dades d'una persona en una adreça pública
        add_never_cache_headers(response)
    return response
