"""Llistes de material (ENC-148; RN-M03-17; MT5): les llistes, amb la llista per defecte de cada
fitxa del catàleg i de cada tipus d'activitat, i la pantalla d'una llista (la peça és
`equipment/_llista_material.html`). Sense MT5, «no trobat»; els serveis de `lists` ho tornen a
comprovar i deixen el registre amb el valor anterior."""

from django import forms
from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.activities.models import OutingType, TrainingCatalogueEntry
from apps.core.permissions import has_perm, permission_required

from . import lists
from .access import TYPICAL
from .inventory import lock_codes
from .line_form import LinesForm, SeenForm, saved
from .models import EquipmentList, EquipmentListDefault
from .views_kinds import TYPE
from .views_typical import activity_rows

LISTS = "administration:equipment_typical"  # el nom de la ruta el fa servir el menú
OWNERS = {"fitxa": "catalogue_entry", "sortida": "outing_type"}
ALL_LINES = gettext_lazy(
    "En rep totes les línies i els canvis, i no se'n pot treure cap. Si en sobra alguna, fes una "
    "llista a part, que no en parteixi."
)


def done(request, message, *args):
    messages.success(request, message)
    response = redirect(LISTS, *args)
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


def _name(row) -> str:
    return row.name if row.active else _("%(name)s (arxivada)") % {"name": row.name}


def _choices(rows, keep=None) -> list:
    """Les llistes que es poden triar: les actives i, si ja hi era, la d'ara (`keep`)."""
    return [("", "—")] + [(row.pk, _name(row)) for row in rows if row.active or row.pk == keep]


def _base_field(keep=None, exclude=None):
    return forms.TypedChoiceField(
        label=_("Parteix de"), required=False, coerce=int, empty_value=None, help_text=ALL_LINES,
        choices=_choices(EquipmentList.objects.exclude(pk=exclude), keep),
    )  # fmt: skip


def _chosen(pk):
    return EquipmentList.objects.get(pk=pk) if pk else None


class NameForm(SeenForm):
    nom = forms.CharField(label=gettext_lazy("Nom de la llista"), max_length=150)


class NewListForm(NameForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parteix"] = _base_field()


class ListForm(LinesForm):
    """«Parteix de» i les línies pròpies."""

    def __init__(self, *args, target, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parteix"] = _base_field(keep=target.based_on_id, exclude=target.pk)
        self.initial["parteix"] = target.based_on_id or ""
        self.watch("parteix")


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


class DefaultsForm(SeenForm):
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
        self.watch(*self.fields)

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


def _used_by(equipment_list) -> dict:
    """Qui la fa servir: el que ha de saber qui l'arxiva."""
    defaults = equipment_list.defaults.select_related("catalogue_entry", "outing_type")
    owners = [row.catalogue_entry or row.outing_type for row in defaults]
    return {
        "owners": sorted(owner.name for owner in owners),
        "children": list(equipment_list.children.all()),
    }


def _side(current=None) -> dict:
    """La part de la peça que surt a totes dues pantalles: les llistes i «Llista nova»."""
    return {
        "llistes": [
            {"nom": _name(row), "url": reverse(LISTS, args=[row.pk]), "actual": row == current}
            for row in EquipmentList.objects.all()
        ],
        "nova_url": f"{reverse(LISTS)}?nova=1",
        "pot_editar": True,  # MT5 no té abast de consulta: qui hi entra, hi pot escriure
    }


def _lines(target, form, effective) -> list[dict]:
    """Les línies de la peça: les pròpies, amb el que s'ha escrit, i les que rep."""
    own = {row["line"].equipment_type: row for row in form.rows()}
    found = []
    for line in effective:
        kind, row = line.equipment_type, own.get(line.equipment_type)
        others = [source for source in line.sources if source != target]
        names = ", ".join(source.name for source in others)
        notes = [] if kind.active else [_("desactivat")]
        if row and others:
            also = _("també ve de «%(names)s»") % {"names": names}
            if lists.describe(line) != lists.describe(row["line"]):  # el que val de debò
                also = _("%(also)s: compta com a %(worth)s") % {
                    "also": also, "worth": lists.describe(line),
                }  # fmt: skip
            notes.append(also)
        found.append({
            "id": kind.pk,
            "material": f"{kind.name} ({'; '.join(notes)})" if notes else kind.name,
            "propia": bool(row),
            "obligatori": row["required"].value() == "1" if row else line.is_required,
            "quantitat": row["amount"].value() if row else line.quantity_per_participant,
            "ve_de": names,
            "ve_de_url": reverse(LISTS, args=[others[0].pk]) if len(others) == 1 else "",
        })  # fmt: skip
    return found


@never_cache
@permission_required(TYPICAL, write=True)
@require_http_methods(["GET", "POST"])
@transaction.atomic
def lists_view(request):
    post = request.POST if request.method == "POST" else None
    if post is not None:
        lock_codes()  # abans de llegir res: el que es compara és el que es desa
    defaults = DefaultsForm(post if post and "per_defecte" in post else None, prefix="defecte")
    form = NewListForm(post if post and "per_defecte" not in post else None)
    if defaults.is_bound and saved(defaults, lambda: defaults.save(request.user)):
        return done(request, _("Llistes per defecte desades. Les activitats creades no canvien."))
    created = []
    if form.is_bound and saved(
        form,
        lambda: created.append(
            lists.create_list(
                form.cleaned_data["nom"],
                by=request.user,
                based_on=_chosen(form.cleaned_data["parteix"]),
            )
        ),
    ):
        return done(request, _("Llista creada. Afegeix-hi el material."), created[0].pk)
    context = {
        "llista": _side(),
        "form": form if form.is_bound or "nova" in request.GET else None,
        "defaults": defaults,
        "activities": activity_rows(),
    }
    return render(request, "equipment/lists.html", context)


@never_cache
@permission_required(TYPICAL, write=True)
@require_http_methods(["GET", "POST"])
@transaction.atomic
def list_view(request, list_id):
    if request.method == "POST":
        lock_codes()  # abans de llegir res: el que es compara és el que es desa
    target = get_object_or_404(EquipmentList.objects.select_related("based_on"), pk=list_id)
    post, by = request.POST if request.method == "POST" else None, request.user
    if post and "activa" in post:
        active = post["activa"] == "1"
        lists.set_active(target, active, by=by)
        message = _("Llista recuperada.") if active else _("Llista arxivada.")
        return done(request, message, target.pk)
    renaming = post is not None and "nom" in post
    names = NameForm(post if renaming else None, initial={"nom": target.name})
    names.watch("nom")
    if renaming and saved(
        names,
        lambda: lists.update_list(
            target, by=by, name=names.cleaned_data["nom"], based_on=target.based_on
        ),
    ):
        return done(request, _("Nom canviat."), target.pk)

    own = target.lines.select_related("equipment_type").order_by("equipment_type__name")
    form = ListForm(None if renaming else post, request=request, lines=own, target=target)
    adding = post is not None and "afegeix_fila" in post  # només demana la fila: no desa res

    def save():
        base = _chosen(form.cleaned_data["parteix"])
        lists.update_list(target, by=by, name=target.name, based_on=base)
        for equipment_type, (amount, is_required) in form.changes().items():
            lists.set_line(target, equipment_type, amount, by=by, is_required=is_required)

    if form.is_bound and not adding and saved(form, save):
        return done(request, _("Llista desada. Les activitats creades no canvien."), target.pk)
    effective, used_by = lists.effective_lines(target), _used_by(target)
    new_row = adding or not effective or (post is not None and "nou_tipus" in post)
    chosen = str(form["parteix"].value() or "")
    add_kind = None  # ENC-126: un tipus nou des del desplegable
    if new_row and has_perm(by, TYPE.permission, write=True):
        add_kind = {"add_url": reverse(TYPE.add_url), "list_url": reverse(TYPE.list_url)}
    owners = ", ".join(used_by["owners"])
    context = {
        "list": target,
        "names": names,
        "used_by": used_by,
        "llista": _side(target) | {
            "accio_url": reverse(LISTS, args=[target.pk]),
            "error": form.conflict() if adding else form.first_error(),
            "vistos": form.seen(),
            "nom": target.name,
            "descripcio": _("Es posa sola a les activitats noves de: %(owners)s.")
            % {"owners": owners} if owners else _("No es posa sola a cap activitat."),
            "parteix": {
                "opcions": [
                    {"valor": pk, "nom": name, "triat": str(pk) == chosen}
                    for pk, name in form.fields["parteix"].choices if pk
                ],
                "ajuda": ALL_LINES,
            },
            "linies": _lines(target, form, effective),
            "fila_nova": {
                "tipus": [
                    {"valor": str(kind.pk), "nom": kind.name}
                    for kind in form.fields["nou_tipus"].queryset
                ],
                "triat": str(form["nou_tipus"].value() or ""),
                "obligatori": form["nou_obligatori"].value() != "0",
                "quantitat": form["nova_quantitat"].value(),
                "afegeix": add_kind,
            } if new_row else None,
        },
    }  # fmt: skip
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
