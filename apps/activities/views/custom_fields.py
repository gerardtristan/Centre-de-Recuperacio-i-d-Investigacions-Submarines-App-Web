"""«Catàleg de cursos › Dades pròpies» (ENC-164; RN-M02-71): els camps que el club afegeix als
resultats o a la fitxa d'una activitat. AC6, com la resta del catàleg; el servei el torna a mirar.
Amb `?camp=`, el que s'edita."""

from django.contrib import messages
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.permissions import permission_required

from .. import catalogue, custom_fields
from ..forms import CustomFieldForm
from ..models import CustomField
from ..permissions import CATALOGUE
from .admin_catalogue import _attempt


def _chosen(pk):
    return get_object_or_404(CustomField, pk=int(pk) if pk.isdecimal() else 0)


@never_cache
@permission_required(CATALOGUE, write=True)
@require_http_methods(["GET", "POST"])
def custom_fields_view(request, vista):
    post = request.POST if request.method == "POST" else None
    who = {"by": request.user, "request": request}
    if post is not None and "actiu" in post:
        catalogue.set_active(_chosen(post.get("id", "")), post["actiu"] == "1", **who)
        messages.success(request, _("Desat. Els valors que ja hi ha es continuen veient."))
        return HttpResponseRedirect(request.path, status=303)
    edited = _chosen(request.GET["camp"]) if request.GET.get("camp") else None
    form = CustomFieldForm(post, field=edited)

    def save(data):
        if edited:
            custom_fields.update(edited, **who, **data)
        else:
            custom_fields.create(**who, **data)

    if post is not None and _attempt(
        request, form, save, _("Camp desat. El canvi queda al registre d'activitat.")
    ):
        return HttpResponseRedirect(request.path, status=303)
    fields = CustomField.objects.prefetch_related("outing_types", "subtypes")
    context = {"fields": fields, "form": form, "edited": edited}
    return render(request, "activities/custom_fields.html", context)
