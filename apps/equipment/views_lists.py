"""Llistes de material (ENC-148; RN-M03-17; MT5): el llistat, amb la llista per defecte de cada
fitxa del catàleg i de cada tipus d'activitat, i la pantalla d'una llista. Sense MT5, «no trobat»;
els serveis de `lists` ho tornen a comprovar i deixen el registre amb el valor anterior."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities.models import OutingType, TrainingCatalogueEntry
from apps.core import quick_add
from apps.core.permissions import permission_required

from . import lists
from .access import TYPICAL
from .models import EquipmentList, EquipmentListDefault, EquipmentType
from .views_kinds import TYPE
from .views_typical import activity_rows

LISTS = "administration:equipment_typical"  # el nom de la ruta el fa servir el menú
OWNERS = {"fitxa": "catalogue_entry", "sortida": "outing_type"}
REQUIRED = (("1", gettext_lazy("Obligatori")), ("0", gettext_lazy("Opcional")))


def done(request, message, *args, anchor=""):
    messages.success(request, message)
    response = redirect(reverse(LISTS, args=args) + anchor)
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


def _choices(rows, keep=None) -> list:
    """Les llistes que es poden triar: les actives i, si ja hi era, la d'ara (`keep`)."""
    return [("", "—")] + [
        (row.pk, row.name if row.active else _("%(name)s (arxivada)") % {"name": row.name})
        for row in rows
        if row.active or row.pk == keep
    ]


class NewListForm(forms.Form):
    nom = forms.CharField(label=gettext_lazy("Nom de la llista"), max_length=150)
    parteix_de = forms.TypedChoiceField(
        label=gettext_lazy("Parteix de"), required=False, coerce=int, empty_value=None,
        help_text=gettext_lazy(
            "En rep totes les línies i els canvis, i no se'n pot treure cap. Si en sobra alguna, "
            "fes una llista a part, que no en parteixi."
        ),
    )  # fmt: skip

    def __init__(self, *args, keep=None, exclude=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parteix_de"].choices = _choices(
            EquipmentList.objects.exclude(pk=exclude), keep
        )

    def base(self):
        pk = self.cleaned_data["parteix_de"]
        return EquipmentList.objects.get(pk=pk) if pk else None


class LinesMixin:
    """Els camps de les línies d'una llista: cada línia que s'ha ensenyat i una fila nova. Un camp
    que no arriba no és una línia que es treu: es queda com està."""

    def add_line_fields(self, request, lines):
        self.lines = {line.equipment_type.pk: line for line in lines}
        for pk, line in self.lines.items():
            name = line.equipment_type.name
            self._line(pk, name, line.is_required, line.quantity_per_participant)
            self.fields[f"treu_{pk}"] = forms.BooleanField(
                label=_("Treu %(name)s") % {"name": name}, required=False
            )
        free = EquipmentType.objects.filter(active=True).exclude(pk__in=self.lines)
        self.fields["tipus_nou"] = forms.ModelChoiceField(
            free, required=False, label=_("Material nou"), empty_label=_("Tria el material")
        )
        self._line("nou", _("Material nou"), True, 1)
        quick_add.offer(request, self, tipus_nou=TYPE)

    def _line(self, key, name, is_required, amount):
        names = {"name": name}
        self.fields[f"es_{key}"] = forms.ChoiceField(
            choices=REQUIRED, initial="1" if is_required else "0", required=False,
            label=_("%(name)s: obligatori o opcional") % names,
        )  # fmt: skip
        self.fields[f"quantitat_{key}"] = forms.IntegerField(
            min_value=1, max_value=100, initial=amount, required=False,
            label=_("%(name)s: quantitat per participant") % names,
        )  # fmt: skip

    def clean(self):
        data = super().clean()
        for pk in self.lines:
            name = f"quantitat_{pk}"
            if data.get(f"treu_{pk}"):
                self.errors.pop(name, None)  # es treu: la quantitat ja no hi fa res
            elif name in self.data and name not in self.errors and data.get(name) is None:
                self.add_error(name, _("Posa la quantitat, o treu la línia."))
        return data

    def rows(self) -> list[dict]:
        return [
            {"line": line, "remove": self[f"treu_{pk}"], **self._bound(pk)}
            for pk, line in self.lines.items()
        ]

    def new_row(self) -> dict:
        return {"kind": self["tipus_nou"], **self._bound("nou")}

    def _bound(self, key) -> dict:
        return {"required": self[f"es_{key}"], "amount": self[f"quantitat_{key}"]}

    def changes(self) -> dict:
        """{tipus: (quantitat, obligatori)}: el que canvia, el que es treu i el que s'afegeix."""
        found = {}
        for pk, line in self.lines.items():
            value = self._value(pk)
            if self.cleaned_data.get(f"treu_{pk}"):
                found[line.equipment_type] = (0, line.is_required)
            elif value and value != (line.quantity_per_participant, line.is_required):
                found[line.equipment_type] = value
        if new := self.cleaned_data.get("tipus_nou"):
            found[new] = self._value("nou") or (1, True)
        return found

    def _value(self, key):
        amount = self.cleaned_data.get(f"quantitat_{key}")
        return amount and (amount, self.cleaned_data[f"es_{key}"] != "0")


class ListForm(LinesMixin, NewListForm):
    pass


def _owners(kind):
    if kind == "fitxa":
        return TrainingCatalogueEntry.objects.filter(active=True)
    return OutingType.objects.filter(active=True, is_diving=True)  # RN-M02-70


def _defaults() -> dict:
    """{(classe, id de la fitxa o del tipus): llista}."""
    return {
        (kind, getattr(row, f"{field}_id")): row.equipment_list
        for row in EquipmentListDefault.objects.select_related("equipment_list")
        for kind, field in OWNERS.items()
        if getattr(row, f"{field}_id")
    }


class DefaultsForm(forms.Form):
    """La llista per defecte de cada fitxa i de cada tipus actius. Només toca els que arriben."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        now, rows = _defaults(), list(EquipmentList.objects.all())
        for kind in OWNERS:
            for owner in _owners(kind):
                current = now.get((kind, owner.pk))
                field = forms.TypedChoiceField(
                    label=owner.name, required=False, coerce=int, empty_value=None,
                    choices=_choices(rows, current and current.pk),
                    initial=str(current.pk) if current else "",
                )  # fmt: skip
                field.owner, field.kind = owner, kind
                self.fields[f"{kind}_{owner.pk}"] = field

    def groups(self) -> list[tuple]:
        return [(kind, [field for field in self if field.field.kind == kind]) for kind in OWNERS]

    def save(self, by) -> None:
        by_pk = {row.pk: row for row in EquipmentList.objects.all()}
        for name in self.changed_data:
            if self.add_prefix(name) not in self.data:
                continue
            field = self.fields[name]
            owner = {OWNERS[field.kind]: field.owner}
            lists.set_default(by_pk.get(self.cleaned_data[name]), by=by, **owner)


def _saved(form, save) -> bool:
    """Tot o res; l'error, al formulari, amb el que s'havia escrit."""
    if not form.is_valid():
        return False
    try:
        with transaction.atomic():
            save()
    except ValidationError as error:
        form.add_error(None, error)
        return False
    return True


def _used_by(equipment_list) -> dict:
    """Qui la fa servir: el que ha de saber qui l'arxiva."""
    defaults = equipment_list.defaults.select_related("catalogue_entry", "outing_type")
    owners = [row.catalogue_entry or row.outing_type for row in defaults]
    return {
        "owners": sorted(owner.name for owner in owners),
        "children": list(equipment_list.children.all()),
    }


@never_cache
@permission_required(TYPICAL, write=True)
@require_http_methods(["GET", "POST"])
def lists_view(request):
    post = request.POST if request.method == "POST" else None
    defaults = DefaultsForm(post if post and "per_defecte" in post else None, prefix="defecte")
    form = NewListForm(post if post and "per_defecte" not in post else None)
    if defaults.is_bound and _saved(defaults, lambda: defaults.save(request.user)):
        return done(request, _("Llistes per defecte desades. Les activitats creades no canvien."))
    created = []
    if form.is_bound and _saved(
        form,
        lambda: created.append(
            lists.create_list(form.cleaned_data["nom"], by=request.user, based_on=form.base())
        ),
    ):
        return done(request, _("Llista creada. Afegeix-hi el material."), created[0].pk)
    lines, owners = lists.every_line(), {}
    for (_kind, _pk), row in _defaults().items():
        owners[row.pk] = owners.get(row.pk, 0) + 1
    rows = [
        {"list": row, "lines": lines[row.pk], "owners": owners.get(row.pk, 0)}
        for row in EquipmentList.objects.select_related("based_on")
    ]
    context = {"rows": rows, "form": form, "defaults": defaults, "activities": activity_rows()}
    return render(request, "equipment/lists.html", context)


@never_cache
@permission_required(TYPICAL, write=True)
@require_http_methods(["GET", "POST"])
def list_view(request, list_id):
    target = get_object_or_404(EquipmentList.objects.select_related("based_on"), pk=list_id)
    post = request.POST if request.method == "POST" else None
    if post and "activa" in post:
        active = post["activa"] == "1"
        lists.set_active(target, active, by=request.user)
        message = _("Llista recuperada.") if active else _("Llista arxivada.")
        return done(request, message, target.pk)
    lines = lists.effective_lines(target)
    own = target.lines.select_related("equipment_type").order_by("equipment_type__name")
    initial = {"nom": target.name, "parteix_de": target.based_on_id or ""}
    form = ListForm(post, initial=initial, keep=target.based_on_id, exclude=target.pk)
    form.add_line_fields(request, own)

    def save():
        data = form.cleaned_data
        lists.update_list(target, by=request.user, name=data["nom"], based_on=form.base())
        for equipment_type, (amount, is_required) in form.changes().items():
            lists.set_line(target, equipment_type, amount, by=request.user, is_required=is_required)

    if form.is_bound and _saved(form, save):
        return done(request, _("Llista desada. Les activitats creades no canvien."), target.pk,
                    anchor="#material")  # fmt: skip
    target = EquipmentList.objects.select_related("based_on").get(pk=target.pk)
    others = {
        line.equipment_type.pk: [row for row in line.sources if row != target] for line in lines
    }
    context = {
        "list": target,
        "form": form,
        "rows": [row | {"others": others[row["line"].equipment_type.pk]} for row in form.rows()],
        "inherited": [line for line in lines if target not in line.sources],
        "used_by": _used_by(target),
    }
    return render(request, "equipment/list.html", context)


@never_cache
@permission_required(TYPICAL, write=True)
@require_http_methods(["GET"])
def old_address_view(request, owner="", owner_id=None):
    """Les adreces de «Material típic»: a la llista de la fitxa o del tipus o, si no, al llistat."""
    if not owner:
        return redirect(LISTS)
    if owner not in OWNERS:
        raise Http404
    found = EquipmentListDefault.objects.filter(**{f"{OWNERS[owner]}_id": owner_id}).first()
    return redirect(LISTS, found.equipment_list_id) if found else redirect(LISTS)
