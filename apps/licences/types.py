"""Tipus de llicència (P-M06-A, pas 1; RN-M06-01; LC8). Una llista que és una dada: el tresorer, el
President i l'administrador la mantenen des de l'app (VC-38). Cada canvi, al registre. També la
casella «Demana còpia del DNI» i els tipus de document (RN-M06-29)."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils.translation import gettext as _

from apps.core import audit
from apps.core.permissions import has_perm

from .models import LicenceDocumentType, LicenceType

PERMISSION = "licences.prices"  # LC8 («Cons.» només la veu)
ACTION_CREATED = "licences.type_created"
ACTION_ACTIVE = "licences.type_active_changed"
ACTION_IDENTITY = "licences.type_identity_copy_changed"
ACTION_DOCUMENT_CREATED = "licences.document_type_created"
ACTION_DOCUMENT_ACTIVE = "licences.document_type_active_changed"
ACTION_DOCUMENT_RENAMED = "licences.document_type_renamed"


def require(actor):
    if not has_perm(actor, PERMISSION, write=True):
        raise Http404


@transaction.atomic
def create_type(*, name, category, validity_rule, description="", actor) -> LicenceType:
    """Valida el model (nom únic, categoria, regla i, sense l'opció, cap d'un dia actiu)."""
    require(actor)
    licence_type = LicenceType(
        name=(name or "").strip(), category=category, validity_rule=validity_rule,
        description=description.strip(),
    )  # fmt: skip
    licence_type.full_clean()
    licence_type.save()
    audit.record(
        ACTION_CREATED, actor=actor, target=licence_type,
        new={"name": licence_type.name, "category": category, "validity_rule": validity_rule},
    )  # fmt: skip
    return licence_type


@transaction.atomic
def set_active(licence_type: LicenceType, active: bool, *, actor) -> LicenceType:
    """Desactivar un tipus el treu de les sol·licituds noves; les ja demanades no canvien."""
    require(actor)
    licence_type = LicenceType.objects.select_for_update().get(pk=licence_type.pk)
    previous = licence_type.active
    licence_type.active = active
    licence_type.full_clean()
    licence_type.save(update_fields=["active"])
    audit.record(ACTION_ACTIVE, actor=actor, target=licence_type, field="active",
                 old=previous, new=active)  # fmt: skip
    return licence_type


@transaction.atomic
def set_requires_identity_copy(licence_type: LicenceType, required: bool, *, actor) -> LicenceType:
    """RN-M06-29: en desmarcar-la, la tasca diària esborra les còpies que ja no calen."""
    require(actor)
    licence_type = LicenceType.objects.select_for_update().get(pk=licence_type.pk)
    previous = licence_type.requires_identity_copy
    licence_type.requires_identity_copy = required
    licence_type.save(update_fields=["requires_identity_copy"])
    audit.record(ACTION_IDENTITY, actor=actor, target=licence_type,
                 field="requires_identity_copy", old=previous, new=required)  # fmt: skip
    return licence_type


def _check_document_type(document_type) -> None:
    same = LicenceDocumentType.objects.filter(name__iexact=document_type.name)
    if same.exclude(pk=document_type.pk).exists():
        raise ValidationError(_("Ja hi ha un document amb aquest nom."))
    document_type.full_clean()


@transaction.atomic
def create_document_type(*, name, actor) -> LicenceDocumentType:
    """Mai d'identitat: només ho és el de les dades inicials."""
    require(actor)
    document_type = LicenceDocumentType(name=(name or "").strip())
    _check_document_type(document_type)
    document_type.save()
    audit.record(ACTION_DOCUMENT_CREATED, actor=actor, target=document_type,
                 new={"name": document_type.name})  # fmt: skip
    return document_type


def _editable_document_type(document_type, actor) -> LicenceDocumentType:
    """El d'identitat no es canvia: sense ell, un tràmit demanaria un document que no es pot
    pujar. Es demana, o no, amb la casella de cada tipus de llicència."""
    require(actor)
    document_type = LicenceDocumentType.objects.select_for_update().get(pk=document_type.pk)
    if document_type.is_identity:
        raise ValidationError(_("El document d'identitat no es pot canviar ni desactivar."))
    return document_type


@transaction.atomic
def rename_document_type(document_type, name, *, actor) -> LicenceDocumentType:
    """El nom nou surt també als documents que ja hi ha."""
    document_type = _editable_document_type(document_type, actor)
    previous, document_type.name = document_type.name, (name or "").strip()
    _check_document_type(document_type)
    document_type.save(update_fields=["name"])
    audit.record(ACTION_DOCUMENT_RENAMED, actor=actor, target=document_type, field="name",
                 old=previous, new=document_type.name)  # fmt: skip
    return document_type


@transaction.atomic
def set_document_type_active(document_type, active: bool, *, actor) -> LicenceDocumentType:
    """Desactivar-ne un el treu de les pujades noves; els documents que hi ha no canvien."""
    document_type = _editable_document_type(document_type, actor)
    previous = document_type.active
    document_type.active = active
    document_type.save(update_fields=["active"])
    audit.record(ACTION_DOCUMENT_ACTIVE, actor=actor, target=document_type, field="active",
                 old=previous, new=active)  # fmt: skip
    return document_type
