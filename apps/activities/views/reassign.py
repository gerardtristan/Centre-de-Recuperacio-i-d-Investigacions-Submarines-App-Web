"""«Canvia qui la dona» (ENC-165 (b); `reassign.py`), des del dia del calendari. AC7 amb edició;
sense, «no trobat». Obrir-la no desa res: ho fa el POST de «Confirma els canvis», tot o res."""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.models import Person
from apps.core.permissions import permission_required

from .. import reassign
from ..calendar import person_name, session_title
from ..models import Activity, Session
from ..permissions import MANAGE


def _id(value) -> int | None:
    value = value or ""
    return int(value) if value.isdecimal() and len(value) < 19 else None


def _choices(post) -> dict:
    """Només les sessions on s'ha triat algú; el que no és de la llista ho rebutja el servei. Una
    sessió surt tantes vegades com instructors li falten (el quadrant)."""
    found = {}
    for raw in post.getlist("sessio"):
        people = [_id(value) for value in post.getlist(f"instructor-{raw}") if value]
        if _id(raw) is not None and people:
            found[_id(raw)] = (post.get(f"versio-{raw}", ""), people)
    return found


def _told(rows, absent, *, enrolled=True) -> str:
    if all(session.activity.status == Activity.Status.DRAFT for session in rows):
        return _("És un esborrany: no s'avisa ningú.")
    if absent:
        text = _("S'avisarà %(name)s, qui triïs i les persones inscrites.")
        text %= {"name": person_name(absent)}
    elif not enrolled:
        text = _("S'avisarà qui triïs. Les persones inscrites, no.")
    else:
        text = _("S'avisarà qui triïs i les persones inscrites.")
    if any(session.activity.status == Activity.Status.DRAFT for session in rows):
        text += " " + _("Dels esborranys, ningú.")
    return text


def _row(session, free, proposed, choices, seat="") -> dict:
    chosen = proposed and proposed.pk
    if choices is not None:  # torna amb un error: el que s'havia triat, si encara es pot
        chosen = next(iter(choices.get(session.pk, (None, ()))[1]), None)
    start = timezone.localtime(session.starts_at)
    return {
        "id": session.pk,
        "hora": f"{start:%H:%M}",
        "data": start.date(),
        "titol": session_title(session),
        "lloc": seat,
        "actual": ", ".join(sorted(person_name(p) for p in session.instructors.all())),
        "versio": reassign.version(session),
        "propostes": [{"id": p.pk, "nom": person_name(p)} for p in free],
        "proposat": chosen,
        "motiu": _("Cap altre instructor que compleixi els requisits és lliure a aquesta hora."),
    }


@permission_required(MANAGE, write=True)
@never_cache
@require_http_methods(["GET", "POST"])
def reassign_view(request, pk):
    session = get_object_or_404(Session.objects.select_related("activity"), pk=pk)
    day = timezone.localdate(session.starts_at)
    day_url = f"{reverse('administration:activity_calendar_day')}?data={day:%Y-%m-%d}"
    if not reassign.can_change(session):
        messages.error(
            request, _("Aquesta sessió ja s'ha fet o s'ha cancel·lat: no s'hi pot canviar res.")
        )
        return redirect(day_url)
    teachers = list(session.instructors.order_by("first_name", "last_name", "pk"))
    absent = Person.objects.filter(pk=_id(request.GET.get("falta"))).first()
    if request.method == "GET" and absent is None and len(teachers) == 1:
        absent = teachers[0]
    choices, error = None, ""
    if request.method == "POST":
        choices = _choices(request.POST)
        try:
            done = reassign.confirm(choices, absent=absent, by=request.user, request=request)
        except ValidationError as problem:
            error = " ".join(problem.messages)
        else:
            text = ngettext(
                "Fet: ha canviat qui dona %(n)s sessió.",
                "Fet: ha canviat qui dona %(n)s sessions.",
                len(done),
            )
            text = text % {"n": len(done)} if done else _("Aquests canvis ja hi són.")
            messages.success(request, text)
            return redirect(day_url)
    context = {"day": day, "day_url": day_url}
    if absent is None and len(teachers) > 1:
        here = reverse("administration:session_reassign", args=[session.pk])
        context |= {"session_title": session_title(session), "error": error}
        context["who"] = [(person_name(p), f"{here}?falta={p.pk}") for p in teachers]
        return render(request, "activities/session_reassign.html", context)
    if absent:
        rows = reassign.pending(day, absent)
    else:
        rows = Session.objects.filter(pk=session.pk, instructors=None)
    rows = rows.select_related("activity", "place").prefetch_related("instructors")
    rows = list(rows.order_by("starts_at", "pk"))
    query = f"?falta={absent.pk}" if absent else ""
    context["reassigna"] = {
        "accio_url": reverse("administration:session_reassign", args=[session.pk]) + query,
        "cancel_url": day_url,
        # Només el nom de qui dona alguna sessió d'aquest dia, no el de qualsevol persona.
        "falta": person_name(absent) if absent and rows else "",
        "error": error,
        "avisats": _told(rows, absent) if rows else "",
        "sessions": [_row(*proposal, choices) for proposal in reassign.propose(rows)],
    }
    return render(request, "activities/session_reassign.html", context)
