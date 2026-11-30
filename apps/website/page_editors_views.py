"""Pantalla «Qui edita aquesta pàgina» (T-M07-26b-2; addenda 106, 059; RN-RP-06): els comptes amb
WP1a o WP1b «per pàgina» que la tenen assignada. Només l'administrador (`core.accounts.manage`);
la resta, «no trobat». Un GET amb l'acció i el compte només mostra el resum; desar és un POST amb
CSRF, nota, casella de revisió i un codi TOTP nou (el patró de `core/views/roles.py`)."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.accounts.security import AREA_ADMIN, WRONG_CODE, confirm_code
from apps.core.permissions import require_perm
from apps.core.views.roles import CODE_USED, ConfirmForm

from . import page_editors
from .models import Page

ASSIGN, REMOVE = "assign", "remove"


class EditorForm(ConfirmForm):
    action = forms.ChoiceField(
        choices=[(ASSIGN, ASSIGN), (REMOVE, REMOVE)], widget=forms.HiddenInput
    )
    account = forms.IntegerField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Aquí no s'envia cap correu d'avís (el text comú de la nota el promet).
        self.fields["note"].help_text = gettext_lazy(
            "Obligatòria. Queda al registre d'activitat: no hi escriguis dades personals de ningú."
        )


def _change(data, page, candidates, current):
    """(assignar?, compte) si té sentit; si no, None."""
    action, pk = data.get("action"), data.get("account")
    pool = candidates if action == ASSIGN else current if action == REMOVE else []
    account = next((a for a in pool if str(a.pk) == pk), None)
    return (action == ASSIGN, account) if account else None


@never_cache
@require_http_methods(["GET", "POST"])
def page_editors_view(request, pk):
    require_perm(request, page_editors.MANAGE)
    page = get_object_or_404(Page, pk=pk)
    current = list(page_editors.editors(page))
    candidates = [a for a in page_editors.candidates() if a not in current]
    posted = request.method == "POST"
    initial = {key: request.GET.get(key) for key in ("action", "account")}
    form = EditorForm(request.POST) if posted else EditorForm(initial=initial)
    change = _change(request.POST if posted else initial, page, candidates, current)
    if posted and change is None:
        form.add_error(None, _("Aquest canvi no es pot fer."))
    elif posted and form.is_valid():
        error = confirm_code(request, request.user, AREA_ADMIN, form.cleaned_data["code"])
        if error is not None:
            form.add_error("code" if error == WRONG_CODE else None, error)
        else:
            assign, account = change
            service = page_editors.assign if assign else page_editors.remove
            try:
                service(page, account, by=request.user, note=form.cleaned_data["note"])
            except ValidationError as exc:
                form.add_error(None, [*exc.messages, CODE_USED])
            else:
                messages.success(request, _("Canvi desat."))
                return redirect("administration:website_page_editors", page.pk)
    context = {"page": page, "current": current, "candidates": candidates, "change": change,
               "form": form}  # fmt: skip
    return render(request, "website/admin/page_editors.html", context)
