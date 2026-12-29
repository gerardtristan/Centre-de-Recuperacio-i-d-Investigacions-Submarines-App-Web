"""El participant respon el preu que puja (ENC-151 b; `price_rises`). Dues portes, i cap més: el
seu compte, només amb una assignació seva, o l'enllaç de convidat obert en aquest navegador, només
amb el material del càrrec de l'enllaç. Qualsevol altra, «no trobat». La resposta porta el preu que
es va veure: si ha tornat a canviar, no es desa res."""

from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.html import format_html_join
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.core import guest_links

from . import price_rises, rental_charges
from .models import EquipmentAssignment


def _answer(request, row, by, back):
    answers = {"accepta": True, "no_llogo": False}
    accept, cents = answers.get(request.POST.get("resposta")), request.GET.get("preu", "")
    if accept is None or not cents.isdecimal() or not rental_charges.enabled():
        raise Http404
    try:
        text = price_rises.answer(row, accept=accept, cents=int(cents), by=by, request=request)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, text)
    response = redirect(back)
    response.status_code = 303
    return response


@never_cache
@require_POST
def price_answer_view(request, pk):
    person = getattr(request.user, "person_id", None)
    row = get_object_or_404(EquipmentAssignment, pk=pk, enrolment__person=person)
    return _answer(request, row, request.user, "activities:mine")


@login_not_required
@never_cache
@require_POST
def guest_price_answer_view(request):
    link = guest_links.for_request(request)
    if link is None:
        return redirect("core:guest")
    row = get_object_or_404(EquipmentAssignment, charge=link.charge, enrolment__person=link.person)
    return _answer(request, row, guest_links.actor(link), "core:guest")


def guest_block(request, link) -> str:
    """El que surt a la pàgina del convidat (`guest_links.register_page_block`)."""
    rows = price_rises.waiting().filter(charge=link.charge)
    url = reverse("equipment:guest_price_answer")
    template = "equipment/_canvi_preu.html"
    return format_html_join(
        "",
        "{}",
        (
            (render_to_string(template, {"canvi": card}, request),)
            for card in price_rises.cards(rows, lambda _row: url)
        ),
    )
