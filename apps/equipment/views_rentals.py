"""Llista de lloguer per centre d'una activitat (ENC-006 d; T-M03-10; RN-M03-18; CA-M03-07; MT9).

- Veure-la, generar-la, descarregar-ne el CSV i marcar-la enviada: MT9 per a l'activitat
  (l'instructor, les seves sessions); sense, «no trobat».
- Veure la pàgina no genera res. «Genera la llista» i «Descarrega el CSV» en generen una (el
  contingut no es desa: només l'empremta, qui i quan). Cap nom: número d'inscripció i inicials.
- Si l'activitat s'ha cancel·lat i ja s'havia enviat una llista, o si se n'ha tret material que el
  centre ja té a la llista (MAN-86), la pàgina demana avisar-lo (RN-M03-22). En el segon cas, se li
  pot generar la llista nova encara que hagi quedat buida: en marcar-la enviada, l'avís marxa.
- El CSV és el de `rentals.to_csv`, protegit contra fórmules. La impressió és la del navegador.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import models
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities.models import Activity
from apps.core.permissions import has_perm, request_permissions

from . import rentals
from .models import DiveCentre, EquipmentAssignment, RentalList


def _pk(value) -> int:
    return int(value) if str(value).isdigit() else 0


def _centres(activity):
    """Els centres amb lloguers de l'activitat (els que surten a la llista)."""
    A = EquipmentAssignment.Status
    used = (
        EquipmentAssignment.objects.filter(activity=activity, centre__isnull=False)
        .exclude(status__in=(A.NOT_USED, A.CANCELLED))
        .values("centre_id")
    )  # els mateixos que `costs.rentals_for`
    return DiveCentre.objects.filter(pk__in=used).order_by("name")


@never_cache
@require_http_methods(["GET", "POST"])
def rental_list_view(request, activity_id):
    activity = get_object_or_404(Activity, pk=activity_id)
    perms = request_permissions(request)
    if not has_perm(request.user, rentals.MANAGE, activity, write=True, permissions=perms):
        raise Http404
    centres, to_warn = _centres(activity), rentals.centres_to_warn(activity)
    cancelled = activity.status == Activity.Status.CANCELLED
    if to_warn and not cancelled:
        kept = models.Q(pk__in=centres) | models.Q(pk__in=[centre.pk for centre in to_warn])
        centres = DiveCentre.objects.filter(kept).order_by("name")
    content = None
    post = request.POST
    if "csv" in post or "genera" in post:
        centre = get_object_or_404(centres, pk=_pk(post.get("csv") or post.get("genera")))
        content = rentals.generate(activity, centre, by=request.user)  # torna a comprovar MT9
        if "csv" in post:
            response = HttpResponse(rentals.to_csv(content), content_type="text/csv; charset=utf-8")
            name = f"lloguer-{activity.pk}-{centre.pk}.csv"
            response["Content-Disposition"] = f'attachment; filename="{name}"'
            return response
    elif "enviada" in post:
        row = get_object_or_404(RentalList, pk=_pk(post["enviada"]), activity=activity)
        try:
            rentals.mark_sent(row, by=request.user)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, _("Llista marcada com a enviada."))
        response = redirect("administration:equipment_rental_list", activity.pk)
        response.status_code = 303  # tornar enrere no torna a enviar el formulari
        return response
    context = {
        "activity": activity,
        "centres": centres,
        "content": content,
        "lists": RentalList.objects.filter(activity=activity).select_related(
            "centre", "generated_by", "sent_by"
        ),
        "unsent": {row.pk for row in rentals.unsent(activity)},
        "to_warn": to_warn,
        "cancelled": cancelled,
    }
    return render(request, "equipment/rental_list.html", context)
