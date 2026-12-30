"""«Disponibilitat» dels instructors (ENC-171 (a); `availability.py`). Un instructor només hi veu i
hi canvia la seva; qui gestiona activitats (AC7 amb edició), la de tots. Si no, «no trobat»."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core.models import Person

from .. import availability, sessions
from ..calendar import person_name, session_title
from ..forms import AvailabilityForm
from ..models import Activity
from . import see_other

PERSON = "administration:instructor_availability_person"
SAID = {
    availability.CAN: gettext_lazy("Pot"),
    availability.CANNOT: gettext_lazy("No pot"),
    availability.UNSAID: gettext_lazy("No ho ha dit"),
}


@never_cache
@require_GET
def index_view(request):
    """Amb AC7, la llista d'instructors; un instructor, directament la seva."""
    if not availability.manages(request.user):
        if not availability.can_use(request.user, request.user.person):
            raise Http404
        return see_other(PERSON, request.user.person_id)
    people = sessions.instructor_people().order_by("first_name", "last_name", "pk")
    rows = [{"pk": p.pk, "name": person_name(p)} for p in people]
    return render(request, "activities/availability_list.html", {"rows": rows})


@never_cache
@require_http_methods(["GET", "POST"])
def person_view(request, pk):
    person = get_object_or_404(Person, pk=pk)
    if not availability.can_use(request.user, person):
        raise Http404
    own = request.user.person_id == person.pk
    form = AvailabilityForm(request.POST or None, own=own)
    if request.method == "POST" and form.is_valid():
        try:
            availability.add(person, by=request.user, request=request, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Desat."))
            return see_other(PERSON, person.pk)
    manages = availability.manages(request.user)
    lessons = [
        {
            "title": session_title(session),
            "starts_at": session.starts_at,
            "ends_at": session.ends_at,
            "said": said,
            "label": SAID[said],
        }
        for session, said in availability.said(person).items()
        if manages or session.activity.status != Activity.Status.DRAFT  # com al calendari
    ]
    context = {
        "form": form,
        "own": own,
        "manages": manages,
        "name": person_name(person),
        "rows": availability.rows_of(person),
        "lessons": lessons,
    }
    return render(request, "activities/availability.html", context)


@never_cache
@require_POST
def remove_view(request, pk):
    person = availability.remove(pk, by=request.user, request=request)
    messages.success(request, _("Esborrat."))
    return see_other(PERSON, person.pk)
