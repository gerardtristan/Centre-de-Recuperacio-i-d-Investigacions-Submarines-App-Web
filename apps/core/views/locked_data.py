"""Administració: consulta de dades bloquejades (T-M00-04; M13 `core.locked_data.view`, protegit;
decisió 028; spec 00, CA-19.3 i RN-91). Peça de la 00 sense wireframe propi: fa servir els
patrons de les sol·licituds RGPD (`design-system.md`, §6.7).

- Sense M13, «no trobat», també abans de comprovar el mètode. M13 és protegit: el tenen el
  tresorer i l'administrador i no s'edita des de la matriu.
- La llista només mostra la referència i la data del bloqueig.
- Les dades només surten a la resposta d'un POST amb un motiu, que queda al registre d'activitat
  amb qui i quan. Un GET no mostra res. Sense memòria cau (`never_cache`): tornar enrere no les
  torna a mostrar sense una consulta nova.
- El PDF d'una factura (P-1045 B, decisió 128) surt per un POST propi, que torna a comprovar M13 i
  el motiu i deixa la seva entrada al registre.
"""

from django import forms
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils.http import content_disposition_header
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .. import locked_data
from ..permissions import has_perm, permission_required


class ConsultForm(forms.Form):
    reason = forms.CharField(
        label=gettext_lazy("Motiu de la consulta"),
        help_text=gettext_lazy(
            "Obligatori. Per a quina obligació legal les consultes (per exemple, una inspecció, "
            "un requeriment legal o una reclamació). Queda al registre d'activitat amb el teu "
            "compte."
        ),
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={"required": gettext_lazy("Escriu el motiu de la consulta.")},
    )


# Decisió 115: l'enllaç als missatges de contacte bloquejats (WP11; la 00 no importa el 07).
CONTACT_BLOCKED_PERMISSION = "website.contact_blocked.view"


@never_cache
@permission_required(locked_data.PERMISSION)
@require_GET
def locked_data_list_view(request):
    context = {
        "items": locked_data.locked_people()[:200],
        "contact_blocked": has_perm(request.user, CONTACT_BLOCKED_PERMISSION),
    }
    return render(request, "core/locked_data_list.html", context)


@never_cache
@permission_required(locked_data.PERMISSION)
@require_http_methods(["GET", "POST"])
def locked_data_detail_view(request, pk):
    item = get_object_or_404(locked_data.locked_people(), pk=pk)
    form = ConsultForm(request.POST if request.method == "POST" else None)
    result = None
    if request.method == "POST" and form.is_valid():
        try:
            result = locked_data.consult(
                item, by=request.user, reason=form.cleaned_data["reason"], request=request
            )
        except ValidationError as exc:
            form.add_error("reason", exc)
    return _render_detail(request, item, form, result)


def _render_detail(request, item, form, result=None):
    return render(
        request,
        "core/locked_data_detail.html",
        {"item": item, "form": form, "result": result},
    )


@never_cache
@permission_required(locked_data.PERMISSION)
@require_POST
def locked_data_file_view(request, pk, file_id):
    item = get_object_or_404(locked_data.locked_people(), pk=pk)
    form = ConsultForm(request.POST)
    if not form.is_valid():
        return _render_detail(request, item, form)
    file, content = locked_data.open_file(
        item, file_id, by=request.user, reason=form.cleaned_data["reason"], request=request
    )
    response = HttpResponse(content, content_type=file.content_type)
    response["Content-Disposition"] = content_disposition_header(True, file.download_name)
    return response
