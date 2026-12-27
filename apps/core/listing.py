"""Servei comú dels llistats de l'administració (ENC-120, decisió 134, lot A): cerca sense accents
ni majúscules, filtre de dates, ordre i pàgines, tot al servidor.

- Els filtres, l'ordre i la pàgina van a l'adreça i es poden copiar. El text buscat, mai: només
  arriba per POST amb CSRF, i un `?q=` a l'adreça no fa res (un nom no ha de quedar als registres
  del servidor ni a l'historial; P-895). Tampoc no en queda cap còpia: `render` hi posa «no-store»
  i la barra, `hx-history="false"`.
- Aquí no es decideix cap permís. La vista només hi posa el que el compte pot veure: els camps on
  es busca, el filtre de dates (`date_label`) i les columnes que ordenen (`orders`).
- La barra, les capçaleres i les pàgines són botons del mateix formulari: sense JavaScript fan el
  mateix (`core/_llistat_barra.html`, `{% ordena %}` i `core/_llistat_pagines.html`)."""

import unicodedata
from urllib.parse import urlencode

from django import forms
from django.core.exceptions import FieldDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Case, CharField, F, Q, Value, When
from django.db.models.functions import Concat
from django.shortcuts import redirect, render
from django.utils.cache import add_never_cache_headers
from django.utils.translation import gettext_lazy as _
from django.utils.translation import pgettext_lazy

PER_PAGE = 50


class ListingForm(forms.Form):
    """La barra d'un llistat. Els filtres propis s'hi afegeixen com a camps de la subclasse."""

    # Sense `autocomplete`, el navegador no desa els noms que s'han buscat.
    q = forms.CharField(
        label=_("Cerca"),
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"type": "search", "autocomplete": "off"}),
    )

    def __init__(self, request, *, search_label=None, date_label=None):
        data = request.POST if request.method == "POST" else request.GET.copy()
        if request.method != "POST":
            data.pop("q", None)
        super().__init__(data)
        if search_label:
            self.fields["q"].label = search_label
        if date_label:  # sense, el camp no existeix i un valor enviat a mà no filtra
            for name, label in (
                ("des_de", _("%(date)s: des del") % {"date": date_label}),
                ("fins_a", pgettext_lazy("data final d'un filtre", "Fins al")),
            ):
                self.fields[name] = forms.DateField(
                    label=label, required=False, widget=forms.DateInput(attrs={"type": "date"})
                )

    def clean(self):
        data = super().clean()
        start, end = data.get("des_de"), data.get("fins_a")
        if start and end and start > end:
            self.add_error("fins_a", _("La data final és anterior a la inicial."))
            del data["des_de"]  # cap de les dues no filtra
        return data

    @property
    def filters(self) -> dict:
        """Els camps vàlids: un valor manipulat no filtra."""
        self.is_valid()
        return self.cleaned_data


def fold(text) -> str:
    """El text sense accents, majúscules ni espais de més, per comparar-lo fora de la consulta. Com
    `unaccent`, l'apòstrof tipogràfic (el dels mòbils) és el recte."""
    straight = str(text).replace("’", "'").replace("‘", "'")
    decomposed = unicodedata.normalize("NFKD", " ".join(straight.split()))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def words_of(text) -> list[str]:
    return text.replace(",", " ").split()


def matches(text, field, *fields) -> Q:
    """Cada paraula del text és dins d'algun dels camps, en qualsevol ordre i sense mirar accents
    ni majúscules. S'hi passen tots els camps junts, i només els que el compte pot veure."""
    words = words_of(text)
    found = Q() if words else Q(pk__in=[])  # una coma sola no torna totes les files
    for word in words:
        found &= Q(
            *[(f"{name}__unaccent__icontains", word) for name in (field, *fields)],
            _connector=Q.OR,
        )
    return found


def between(data, field) -> Q:
    """«Des del» i «Fins al», totes dues incloses. Una data i hora s'hi passa amb `__date`."""
    found = Q()
    if data.get("des_de"):
        found &= Q(**{f"{field}__gte": data["des_de"]})
    if data.get("fins_a"):
        found &= Q(**{f"{field}__lte": data["fins_a"]})
    return found


def full_name(person):
    """«Nom Cognoms» de la persona que hi ha al camí (`"person__"`), per buscar-hi amb `matches`."""
    return Concat(f"{person}first_name", Value(" "), f"{person}last_name")


def by_label(field, choices):
    """Ordena un camp amb opcions pel que es llegeix a la pantalla, no pel codi."""
    text = CharField()
    whens = [When(**{field: code}, then=Value(label, text)) for code, label in choices]
    return Case(*whens, output_field=text)


def _can_be_null(model, field) -> bool:
    """Un camp del model que sempre té valor s'ordena sense «NULLS LAST», que no deixaria fer servir
    l'índex. D'un camp relacionat o d'una expressió no se sap: pot ser que no en tingui."""
    if not isinstance(field, F):
        return True
    try:
        return field.name != "pk" and model._meta.get_field(field.name).null
    except FieldDoesNotExist:
        return True


class Listing:
    """La pàgina demanada, ja ordenada. `orders`: {clau de l'adreça: camps o expressions}. Un ordre
    que no hi és torna a `default` («-clau», de més a menys)."""

    def __init__(self, request, form, rows, *, orders, default):
        self.request, self.form = request, form
        asked = form.data.get("ordre", "")
        self.order = asked if asked.removeprefix("-") in orders else default
        descending = self.order.startswith("-")
        fields = [
            F(field) if isinstance(field, str) else field
            for field in [*orders[self.order.removeprefix("-")], "pk"]
        ]
        ordering = []
        for field in fields:  # el que no té valor, sempre al final
            sort = field.desc if descending else field.asc
            ordering.append(sort(nulls_last=_can_be_null(rows.model, field) or None))
        rows = rows.order_by(*ordering)
        self.page = Paginator(rows, PER_PAGE).get_page(form.data.get("pagina"))
        self.text = form.filters.get("q", "")
        filters = {
            name: form.data[name] for name, value in form.filters.items() if value and name != "q"
        }
        self.filtered = bool(filters or self.text or form.errors)
        # L'adreça que es pot copiar: mai el text buscat.
        if self.order != default:
            filters["ordre"] = self.order
        if self.page.number > 1 and not self.text:  # sense el text, la pàgina 2 seria una altra
            filters["pagina"] = self.page.number
        self.address = request.path + ("?" + urlencode(filters) if filters else "")

    def render(self, template, context):
        """La pàgina sencera; HTMX només n'agafa la barra, el resum i els resultats."""
        htmx = self.request.headers.get("HX-Request")
        if self.request.method == "POST" and not (htmx or self.text or self.form.errors):
            # Sense JavaScript i sense text, els filtres passen a l'adreça.
            return redirect(self.address + "#llistat-resum")
        response = render(self.request, template, {**context, "listing": self})
        add_never_cache_headers(response)  # la pàgina porta el text buscat
        if htmx:
            response["HX-Replace-Url"] = self.address
            if "pagina" in self.form.data:  # els botons són a sota: es torna a dalt del llistat
                response["HX-Reswap"] = "outerHTML show:#llistat-resum:top"
        return response
