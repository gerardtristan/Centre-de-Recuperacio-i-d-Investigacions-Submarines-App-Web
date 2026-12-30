"""Administració: afegir, treure i ordenar les dreceres de l'inici (ENC-154). Només POST amb CSRF, i
sense JavaScript: tornen un 303 i un missatge. Sense permís propi: cada compte només toca les seves,
i una que no ho és respon «no trobat»."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.permissions import request_permissions

from . import shortcuts
from .models import Shortcut
from .sessions import safe_next

STEPS = {"up": -1, "down": 1}


def _back(request):
    url = safe_next(request, request.POST.get("next")) or reverse("administration:home")
    return HttpResponseRedirect(url, status=303)


def _pks(request) -> list[int]:
    sent = request.POST.getlist("id")
    if not sent or not all(pk.isdecimal() and len(pk) < 19 for pk in sent):  # hi cap en un bigint
        raise Http404
    return [int(pk) for pk in sent]


@require_POST
def add_view(request):
    form = shortcuts.ShortcutForm(request)
    try:
        if not form.is_valid():
            raise ValidationError([e for errors in form.errors.values() for e in errors])
        shortcuts.add(request.user, **form.cleaned_data)
    except ValidationError as error:
        for message in error.messages:
            messages.error(request, message)
    else:
        messages.success(request, _("Fet: hem desat la drecera."))
    return _back(request)


@require_POST
def remove_view(request):
    get_object_or_404(Shortcut, pk=_pks(request)[0], account=request.user).delete()
    messages.success(request, _("Fet: hem tret la drecera."))
    return _back(request)


@require_POST
def order_view(request):
    """L'ordre sencer de les que surten (`id` repetit) o un sol `id` amb `move`."""
    pks, step = _pks(request), STEPS.get(request.POST.get("move"))
    if step:
        shortcuts.move(request.user, request_permissions(request), pks[0], step)
    else:
        shortcuts.reorder(request.user, pks)
    messages.success(request, _("Fet: hem desat l'ordre de les dreceres."))
    return _back(request)
