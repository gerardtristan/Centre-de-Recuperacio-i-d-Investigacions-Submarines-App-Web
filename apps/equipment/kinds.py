"""Tipus de material (ENC-039; T-M03-02; VC-27). Amb MT8, el permís dels qui diu la VC-27; el de
consulta només els veu. Un tipus no s'esborra: es desactiva, i les peces que ja hi ha el
conserven. Cada canvi queda al registre."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils.translation import gettext as _

from apps.activities.models import Activity, Enrolment
from apps.core import audit
from apps.members.imports.cluber import _fold

from .access import TYPES, require
from .inventory import lock_codes
from .models import (
    ActivityTypicalEquipment,
    EquipmentAssignment,
    EquipmentItem,
    EquipmentListLine,
    EquipmentNeed,
    EquipmentType,
)

CREATED = "equipment.type_created"
CHANGED = "equipment.type_changed"
FIELDS = ("name", "sizing", "requires_review", "active")
_OVER = (Activity.Status.DONE, Activity.Status.CLOSED, Activity.Status.CANCELLED)
_GONE = (Enrolment.Status.CANCELLED, Enrolment.Status.EXPIRED)


def in_use(kind) -> bool:
    """Si res hi apunta: peces, assignacions, tarifes, costos, el material d'una activitat o
    necessitats. Una línia d'una llista de material no compta: no porta cap mida."""
    relations = EquipmentType._meta.get_fields(include_hidden=True)
    return any(
        relation.related_model.objects.filter(**{relation.field.name: kind}).exists()
        for relation in relations
        if relation.one_to_many and relation.related_model is not EquipmentListLine
    )


def usage(kind) -> dict:
    """El que ha de saber qui el canvia, només recomptes: les peces, les que tenen data de
    revisió, on surt com a material típic i les inscripcions que encara l'esperen."""
    pieces = kind.items.exclude(status=EquipmentItem.Status.RETIRED)
    given = EquipmentAssignment.objects.filter(
        enrolment=OuterRef("enrolment"), equipment_type=kind
    ).exclude(status=EquipmentAssignment.Status.CANCELLED)
    asked = EquipmentNeed.objects.filter(equipment_type=kind, brings_own=False, enough=False)
    asked = asked.exclude(enrolment__activity__status__in=_OVER)
    asked = asked.exclude(enrolment__status__in=_GONE)
    typical = ActivityTypicalEquipment.objects.filter(equipment_type=kind)
    return {
        "pieces": pieces.count(),
        "dated": pieces.filter(next_review_on__isnull=False).count(),
        "templates": EquipmentListLine.objects.filter(equipment_type=kind).count(),
        "activities": typical.exclude(activity__status__in=_OVER).count(),
        "asked": asked.exclude(Exists(given)).count(),
    }


def _check(kind) -> None:
    kind.name = " ".join((kind.name or "").split())
    if not kind.name or len(kind.name) > 60:
        raise ValidationError(_("Cal el nom del tipus (60 caràcters com a màxim)."))
    for other in EquipmentType.objects.exclude(pk=kind.pk):
        if _fold(other.name) == _fold(kind.name):
            raise ValidationError(
                _("Ja hi ha un tipus que es diu «%(name)s».") % {"name": other.name}
            )
    if kind.sizing not in EquipmentType.Sizing.values:
        raise ValidationError(_("Tria la mida."))


@transaction.atomic
def create_type(*, by, name, sizing, requires_review=False) -> EquipmentType:
    require(by, TYPES)
    lock_codes()  # dues altes alhora no fan el mateix tipus dues vegades
    kind = EquipmentType(name=name, sizing=sizing, requires_review=requires_review)
    _check(kind)
    kind.save()
    details = {"name": kind.name, "sizing": sizing, "requires_review": requires_review}
    audit.record(CREATED, actor=by, target=kind, details=details)
    return kind


@transaction.atomic
def update_type(kind, *, by, **changes) -> EquipmentType:
    """La mida només es canvia si res no fa servir el tipus: les peces ja en porten una. Demanar
    la revisió vol la data a totes les peces que no són de baixa: sense, no avisarien mai."""
    require(by, TYPES)
    if unknown := set(changes) - set(FIELDS):
        raise TypeError(f"Camps desconeguts: {sorted(unknown)}")
    lock_codes()
    kind = EquipmentType.objects.select_for_update().get(pk=kind.pk)
    before = {name: getattr(kind, name) for name in FIELDS}
    for name, value in changes.items():
        setattr(kind, name, value)
    _check(kind)
    if kind.sizing != before["sizing"] and in_use(kind):
        raise ValidationError(_("La mida no es pot canviar: aquest tipus ja es fa servir."))
    if kind.requires_review and not before["requires_review"]:
        undated = kind.items.filter(next_review_on=None)
        undated = undated.exclude(status=EquipmentItem.Status.RETIRED).order_by("code")
        if codes := list(undated.values_list("code", flat=True)):
            raise ValidationError(
                _("Posa abans la data de la propera revisió a aquestes peces: %(codes)s.")
                % {"codes": ", ".join(codes)}
            )
    kind.save()
    audit.record_changes(
        CHANGED,
        actor=by,
        target=kind,
        changes={name: (before[name], getattr(kind, name)) for name in FIELDS},
    )
    return kind
