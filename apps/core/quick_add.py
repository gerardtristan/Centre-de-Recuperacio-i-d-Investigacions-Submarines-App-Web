"""«Afegeix-ne un de nou» als desplegables de catàleg (ENC-126, decisió 134).

Cada catàleg es descriu una vegada (`Catalogue`), al costat del seu formulari, amb **el servei i el
permís que ja té**; `offer` posa l'opció als desplegables que l'ofereixen. L'opció només surt amb el
permís d'editar el catàleg, i la petició que desa el torna a comprovar (la vista i, després, el
servei, que també deixa el registre). Cap preu: són diners i van a la seva pantalla (RN-AJ-04).

Un nom que ja hi és (sense mirar majúscules, accents ni espais) no se'n crea cap altre: s'avisa i,
si es pot triar, s'ofereix el que hi ha. Sense JavaScript, l'opció és un enllaç al catàleg."""

import json
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from operator import attrgetter

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from . import charges
from .models import Department
from .permissions import has_perm, request_permissions, require_perm

ADDED = "cataleg-afegit"  # l'esdeveniment que espera static/js/afegeix-de-nou.js


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", " ".join(text.split()))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


@dataclass(frozen=True)
class Catalogue:
    title: str  # el de la finestra, «Lloc nou»
    model: type
    permission: str  # el d'editar el catàleg
    form: Callable  # només els camps mínims; el primer és el nom
    create: Callable  # (dades, petició) → l'element, amb el servei del catàleg
    add_url: str  # la ruta de `view`
    list_url: str  # la pantalla del catàleg
    usable: Callable = attrgetter("active")

    def _same_name(self, form, field):
        name = _fold(form.data.get(form.add_prefix(field), ""))
        return name and next((o for o in self.model.objects.all() if _fold(o.name) == name), None)

    def _save(self, request, form):
        """L'element creat, o `None` amb l'error al formulari."""
        if form.is_valid():
            try:
                return self.create(form.cleaned_data, request)
            except ValidationError as error:
                form.add_error(None, error.messages)

    @method_decorator([never_cache, require_http_methods(["GET", "POST"])])
    def view(self, request):
        """La finestra. Amb HTMX, l'element creat torna en un esdeveniment i el guió el tria; sense,
        es va al catàleg."""
        require_perm(request, self.permission, write=True)
        form = self.form(request.POST if request.method == "POST" else None)
        form.auto_id = "nou-%s"  # la pàgina de sota pot tenir un camp que es digui igual
        name_field, list_url = next(iter(form.fields)), reverse(self.list_url)
        same = self._same_name(form, name_field) if form.is_bound else None
        usable = same and self.usable(same)
        if same:
            error = _("Ja n'hi ha un que es diu «%(name)s».") if usable else _(
                "Ja n'hi ha un que es diu «%(name)s», però ara no es pot triar. El trobaràs al "
                "catàleg."
            )  # fmt: skip
            form.errors.pop(name_field, None)  # el «ja existeix» del model diria el mateix
            form.add_error(name_field, error % {"name": same.name})
        elif form.is_bound and (item := self._save(request, form)):
            if request.headers.get("HX-Request"):
                detail = {"id": str(item.pk), "nom": item.name, "cataleg": list_url}
                return HttpResponse(status=204, headers={"HX-Trigger": json.dumps({ADDED: detail})})
            messages.success(request, _("«%(name)s» afegit.") % {"name": item.name})
            return HttpResponseRedirect(list_url, status=303)
        if wrong := next((name for name in form.fields if name in form.errors), None):
            form.fields[wrong].widget.attrs["autofocus"] = True
        context = {
            "title": self.title,
            "form": form,
            "add_url": reverse(self.add_url),
            "list_url": list_url,
            "name_field": name_field,
            "same": same if usable else None,
        }
        return render(request, "core/afegeix_de_nou.html", context)


class _Select(forms.Select):
    template_name = "core/_afegeix_de_nou.html"

    def __init__(self, catalogue, **kwargs):
        self.catalogue = catalogue
        super().__init__(**kwargs)

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        urls = {"add_url": self.catalogue.add_url, "list_url": self.catalogue.list_url}
        return context | {key: reverse(url) for key, url in urls.items()}


def offer(request, form, **catalogues) -> None:
    """Posa «Afegeix-ne un de nou» als camps de `form` (camp=catàleg) que aquest compte pot fer
    créixer. Un camp que el formulari no té no compta."""
    perms = request_permissions(request)
    for name, catalogue in catalogues.items():
        field = form.fields.get(name)
        if field and has_perm(request.user, catalogue.permission, write=True, permissions=perms):
            field.widget = _Select(catalogue, attrs=field.widget.attrs, choices=field.choices)


class _DepartmentForm(forms.Form):
    name = forms.CharField(label=gettext_lazy("Nom"), max_length=80)


# Els departaments són de la base comuna; la seva pantalla és a la tresoreria (M7).
DEPARTMENT = Catalogue(
    title=gettext_lazy("Departament nou"),
    model=Department,
    permission="core.departments.manage",
    form=_DepartmentForm,
    create=lambda data, request: charges.create_department(data["name"], by=request.user),
    add_url="administration:department_quick_add",
    list_url="administration:treasury_structure",
)
