"""«Ajustos › Calendari del club» (ENC-170, decisió 134): els festius i els dies que el club tanca,
afegits d'un en un o amb una llista enganxada. «Cons.» a `settings.section.calendar` ho veu i «Sí»
ho edita; el servei ho torna a comprovar i deixa l'intent al registre (RN-RP-22)."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .. import club_calendar
from ..models import ClubDay
from ..permissions import permission_required

ADD, ADD_LIST, REMOVE = "afegeix", "llista", "treu"


class _KindForm(forms.Form):
    kind = forms.ChoiceField(label=gettext_lazy("Tipus"), choices=ClubDay.Kind.choices)
    yearly = forms.BooleanField(label=gettext_lazy("Es repeteix cada any"), required=False)


class DayForm(_KindForm):
    date = forms.DateField(
        label=gettext_lazy("Data"),
        input_formats=["%Y-%m-%d", "%d/%m/%Y"],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    name = forms.CharField(label=gettext_lazy("Nom"), max_length=club_calendar.NAME_LENGTH)
    field_order = ("date", "name")


class ListForm(_KindForm):
    text = forms.CharField(
        label=gettext_lazy("Llista de dies"),
        max_length=20_000,
        widget=forms.Textarea(attrs={"rows": 6}),
        help_text=gettext_lazy(
            "Un dia per línia: la data i el nom. Per exemple, 26/03/2027 Divendres Sant."
        ),
    )
    field_order = ("text",)


def _act(request, action, form) -> bool:
    """Fa el que s'ha demanat; amb un error, queda al formulari i no es desa res."""
    who = {"by": request.user, "request": request}
    if action == REMOVE:
        pk = request.POST.get("dia", "")
        day = club_calendar.remove(int(pk) if pk.isdecimal() and len(pk) < 19 else 0, **who)
        messages.success(request, _("«%(name)s» ja no és al calendari.") % {"name": day.name})
        return True
    if not form.is_valid():
        return False
    data = form.cleaned_data
    options = {"kind": data["kind"], "yearly": data["yearly"], **who}
    try:
        if action == ADD:
            days = club_calendar.add([(data["date"], data["name"])], **options)
        else:
            days = club_calendar.add_list(data["text"], **options)
    except ValidationError as error:
        form.add_error("date" if action == ADD else "text", error.messages)
        return False
    done = ngettext("%(n)s dia afegit.", "%(n)s dies afegits.", len(days)) % {"n": len(days)}
    messages.success(request, done)
    return True


@never_cache
@permission_required(club_calendar.PERMISSION)
@require_http_methods(["GET", "POST"])
def club_calendar_view(request, section):
    action = request.POST.get("accio") if request.method == "POST" else None
    if action not in (None, ADD, ADD_LIST, REMOVE):
        raise Http404
    day_form = DayForm(request.POST if action == ADD else None, prefix="dia")
    list_form = ListForm(request.POST if action == ADD_LIST else None, prefix="llista")
    if request.method == "POST":
        club_calendar.require_edit(request.user, request)
        if _act(request, action, list_form if action == ADD_LIST else day_form):
            return HttpResponseRedirect(request.path, status=303)
    context = {
        "days": ClubDay.objects.order_by("-yearly", "-date__year", "date"),
        "day_form": day_form,
        "list_form": list_form,
        "can_edit": club_calendar.can_edit(request.user),
    }
    return render(request, "core/club_calendar.html", context)
