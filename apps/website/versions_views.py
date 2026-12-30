"""Versions d'una pàgina a l'administració (T-M07-22, decisió 106; RN-M07-16, 17 i 25; CA-M07-26 i
33): comparar dues versions o una amb l'esborrany, programar o anul·lar una publicació o una
retirada, i retirar o recuperar la pàgina. Tot demana WP1 (fa de WP1b fins a la T-M07-26) i els
serveis ho tornen a comprovar."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import capfirst
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.core import dates

from . import editor, link_map, pages, schedule
from .models import Page, ScheduledAction

VERSIONS = "administration:website_page_versions"
DRAFT = "esborrany"


class ScheduleForm(forms.Form):
    action = forms.ChoiceField(label=gettext_lazy("Acció"), choices=ScheduledAction.Action.choices)
    run_at = forms.DateTimeField(
        label=gettext_lazy("Dia i hora"), help_text=gettext_lazy("Hora de Barcelona."),
        widget=dates.DateTimeInput(gettext_lazy("Dia i hora"), format="%Y-%m-%dT%H:%M"),
    )  # fmt: skip


def _page(request, pk) -> Page:
    page = get_object_or_404(Page, pk=pk)
    pages.require(request.user, page)  # «no trobat» també fora de l'abast (CA-M07-29)
    return page


def _content(page, choice: str) -> tuple:
    """(Els blocs, l'aspecte); una versió que no hi és, `(None, {})`."""
    if choice == DRAFT:
        return editor.editing_blocks(page), pages.draft_look(page)
    version = page.versions.filter(number=choice).first() if choice.isdigit() else None
    return (version.blocks, version.look) if version else (None, {})


def _look_rows(old: dict, new: dict) -> list[tuple]:
    """El que ha canviat de l'aspecte (ENC-177). D'una versió d'abans que s'hi desés, res."""

    def text(field, value):
        return f"{capfirst(field.verbose_name)}: {dict(field.choices)[value]}"

    fields = [Page._meta.get_field(name) for name in pages.LOOK if name in old and name in new]
    return [
        ("changed", text(field, old[field.name]), text(field, new[field.name]))
        for field in fields
        if old[field.name] != new[field.name]
    ]


def _versions(request, page, form=None):
    versions = list(page.versions.order_by("-number"))
    a = request.GET.get("a") or (str(versions[0].number) if versions else "")
    b = request.GET.get("b") or DRAFT
    (old, old_look), (new, new_look) = _content(page, a), _content(page, b)
    rows = None
    if old is not None and new is not None:
        rows = [*_look_rows(old_look, new_look), *schedule.compare(old, new)]
    can_publish = pages.can_publish(request.user, page)  # WP1b (T-M07-26)
    retirable = can_publish and page.status == Page.Status.PUBLISHED
    context = {
        "page": page,
        "versions": versions,
        "a": a,
        "b": b,
        "rows": rows,
        "scheduled": page.scheduled.select_related("created_by").order_by("-run_at")[:20],
        "form": form or ScheduleForm(),
        "can_publish": can_publish,
        # ENC-176: abans de retirar-la, des d'on hi porten.
        "leading": link_map.leading_to(page, request.user) if retirable else [],
    }
    return render(request, "website/admin/page_versions.html", context, status=400 if form else 200)


@never_cache
@require_GET
def versions_view(request, pk):
    return _versions(request, _page(request, pk))


def _done(request, page, call, success: str, warnings=()):
    try:
        call()
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, success)
        for text in warnings:
            messages.warning(request, text)
    return redirect(VERSIONS, page.pk)


@never_cache
@require_POST
def schedule_view(request, pk):
    page = _page(request, pk)
    form = ScheduleForm(request.POST)
    if not form.is_valid():
        return _versions(request, page, form)
    data = form.cleaned_data
    warnings = dates.warnings({timezone.localdate(data["run_at"])}) + dates.midnights(
        form, "run_at"
    )
    return _done(request, page, lambda: schedule.schedule(
        page, data["action"], data["run_at"], request.user),
        _("Acció programada."), warnings)  # fmt: skip


@never_cache
@require_POST
def cancel_view(request, pk, item):
    page = _page(request, pk)
    scheduled = get_object_or_404(ScheduledAction, pk=item, page=page)
    return _done(request, page, lambda: schedule.cancel(scheduled, request.user),
                 _("Acció anul·lada."))  # fmt: skip


@never_cache
@require_POST
def retire_view(request, pk):
    page = _page(request, pk)
    leading = link_map.leading_to(page, request.user)
    try:
        pages.retire_page(page, request.user)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
        return redirect(VERSIONS, page.pk)
    messages.success(request, _("Pàgina retirada. Es pot recuperar."))
    if leading:
        text = _("Hi portaven aquests enllaços: %(links)s.") % {"links": "; ".join(leading)}
        messages.warning(request, text)
    return redirect(VERSIONS, page.pk)


@never_cache
@require_POST
def recover_view(request, pk):
    page = _page(request, pk)
    done = _("Pàgina recuperada en esborrany. No es veu fins que es torni a publicar.")
    return _done(request, page, lambda: pages.recover_page(page, request.user), done)
