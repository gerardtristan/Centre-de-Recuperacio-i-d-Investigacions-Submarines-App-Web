"""«Sessions que es repeteixen» d'un curs o d'una sortida (ENC-170, decisió 134; AC7 amb edició, com
«Afegeix una sessió»; sense, «no trobat»).

Dos formularis, sense JavaScript: el de dalt demana la proposta amb un GET, que no desa res, i el de
baix desa les sessions proposades. Com que la proposta és a l'adreça, el que es desa és sempre el
que es veu."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core import dates
from apps.core.permissions import permission_required
from apps.core.quick_add import offer

from .. import series, states
from ..forms import SeriesForm, SeriesRuleForm
from ..permissions import MANAGE
from .admin_activities import _activity, _to_detail
from .admin_places import PLACE


def _save(request, activity, form) -> bool:
    try:
        added = series.add(
            activity, form.moments, by=request.user, request=request, **form.session_data()
        )
    except ValidationError as error:
        form.add_error(None, error)
        return False
    if not added:  # dos clics seguits
        messages.success(request, _("Aquestes sessions ja hi són: no se n'ha afegit cap més."))
        return True
    done = ngettext("%(n)s sessió afegida.", "%(n)s sessions afegides.", len(added))
    messages.success(request, done % {"n": len(added)})
    for text in dates.warnings({timezone.localdate(session.starts_at) for session in added}):
        messages.warning(request, text)
    return True


@never_cache
@permission_required(MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def session_series_view(request, pk):
    activity = _activity(pk)
    if not states.is_editable(activity):
        messages.error(request, _("Aquesta activitat ja no es pot editar."))
        return _to_detail(activity)
    initial = {"weekday": activity.starts_on.weekday(), "first": activity.starts_on}
    rule = SeriesRuleForm(request.GET or None, initial=initial)
    context = {"activity": activity, "rule": rule}
    if rule.is_valid():
        asked = rule.cleaned_data
        days, skipped = series.propose(asked["weekday"], asked["first"], asked["count"])
        form = SeriesForm(
            request.POST if request.method == "POST" else None,
            days=days, starts=asked["starts"], ends=asked["ends"],
        )  # fmt: skip
        if request.method == "POST" and form.is_valid() and _save(request, activity, form):
            return _to_detail(activity)
        offer(request, form, place=PLACE)
        context |= {
            "form": form,
            "hours": asked,
            "skipped": skipped,
            "outside": [d for d in days if not activity.starts_on <= d <= activity.ends_on],
        }
    return render(request, "activities/session_series.html", context)
