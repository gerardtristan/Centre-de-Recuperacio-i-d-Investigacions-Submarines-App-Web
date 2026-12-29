"""Vistes del mòdul 02. Cada ruta declara el seu permís a `apps/activities/permissions.py`."""

from django.contrib import messages
from django.shortcuts import redirect
from django.utils.translation import gettext as _


def see_other(name, *args):
    """Redirecció després d'un POST (303): tornar enrere no torna a enviar el formulari."""
    response = redirect(name, *args)
    response.status_code = 303
    return response


def warn_unsaved(request, form):
    """Una dada pròpia que s'ha desactivat, o que ja no toca, mentre s'omplia (RN-M02-71)."""
    for name in form.unsaved:
        messages.warning(
            request,
            _("«%(name)s» no s'ha desat: aquesta dada ja no s'omple en aquesta activitat.")
            % {"name": name},
        )
