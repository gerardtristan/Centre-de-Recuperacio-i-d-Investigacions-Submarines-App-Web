"""Proveïdors i categories de despesa (ENC-009 a; D-09; VC-33; MG14): són dades que es creen, es
corregeixen i es desactiven des de l'app, mai s'esborren (les despeses les protegeixen). Cada canvi
deixa una fila al registre d'activitat, amb el valor anterior. Sense MG14 amb l'abast «tot», «no
trobat»."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.core import audit

from .models import ExpenseCategory, Supplier
from .services import _require

CATALOGUES = "expenses.catalogues"  # MG14
CREATED = {Supplier: "expenses.supplier_created", ExpenseCategory: "expenses.category_created"}
CHANGED = {Supplier: "expenses.supplier_changed", ExpenseCategory: "expenses.category_changed"}
ACTIVE_CHANGED = "expenses.catalogue_active_changed"
# Camps que es poden corregir. «És lloguer de material» només en crear-la: canviar-lo després
# canviaria el marge de despeses ja registrades (RN-M09-04).
FIELDS = {Supplier: ("name", "tax_id"), ExpenseCategory: ("name",)}


def _clean(model, data: dict) -> dict:
    data = {name: (data.get(name) or "").strip() for name in FIELDS[model]}
    if not data["name"]:
        raise ValidationError(_("Cal escriure el nom."))
    return data


def _check_not_destroyed(obj) -> None:
    """Tornar a escriure un nom a la fitxa el posaria a totes les despeses antigues (RN-M09-31)."""
    if isinstance(obj, Supplier) and obj.identity_destroyed:
        raise ValidationError(
            _(
                "Les dades d'aquest proveïdor es van destruir en vèncer el termini de conservació. "
                "Si torna a treballar amb el club, crea'n un de nou."
            )
        )


def _check_unique(model, name, pk=None) -> None:
    # La base de dades ja ho impedeix; així el missatge és clar.
    if model is ExpenseCategory and model.objects.exclude(pk=pk).filter(name=name).exists():
        raise ValidationError(_("Ja hi ha una categoria amb aquest nom."))


@transaction.atomic
def create(model, *, by, request=None, is_material_rental=False, **data):
    _require(by, CATALOGUES)
    data = _clean(model, data)
    _check_unique(model, data["name"])
    if model is ExpenseCategory:
        data["is_material_rental"] = bool(is_material_rental)
    obj = model.objects.create(**data)
    audit.record(CREATED[model], actor=by, target=obj, details=data, request=request)
    return obj


@transaction.atomic
def update(obj, *, by, request=None, **data):
    _require(by, CATALOGUES)
    model = type(obj)
    data = _clean(model, data)
    locked = model.objects.select_for_update().get(pk=obj.pk)
    _check_not_destroyed(locked)
    _check_unique(model, data["name"], pk=locked.pk)
    changes = {name: (getattr(locked, name), value) for name, value in data.items()}
    for name, value in data.items():
        setattr(locked, name, value)
    locked.save(update_fields=list(data))
    audit.record_changes(CHANGED[model], actor=by, target=locked, changes=changes, request=request)
    return locked


@transaction.atomic
def set_active(obj, active: bool, *, by, request=None) -> bool:
    """Desactivar no toca cap despesa feta: només deixa de sortir per a les noves."""
    _require(by, CATALOGUES)
    locked = type(obj).objects.select_for_update().get(pk=obj.pk)
    _check_not_destroyed(locked)
    if locked.active == bool(active):
        return False
    locked.active = bool(active)
    locked.save(update_fields=["active"])
    audit.record(
        ACTIVE_CHANGED, actor=by, target=locked, field="active", old=not locked.active,
        new=locked.active, request=request,
    )  # fmt: skip
    return True
