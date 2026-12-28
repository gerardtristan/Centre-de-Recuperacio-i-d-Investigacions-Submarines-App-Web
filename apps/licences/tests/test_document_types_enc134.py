"""ENC-134 (decisió 134; RN-M06-29): els tipus de document, la casella del DNI, els ajustos i els
permisos de sortida. Només dades inventades."""

import importlib

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.http import Http404

from apps.core.models import AuditEntry, Role, RolePermission, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences import types
from apps.licences.models import LicenceDocumentType, LicenceType

pytestmark = pytest.mark.django_db


def test_a_document_type_never_changes_to_or_from_identity(make_admin):  # noqa: F811
    for kind in LicenceDocumentType.objects.all():
        kind.is_identity = not kind.is_identity
        with pytest.raises(ValidationError):
            kind.save()
    admin = make_admin(Role.Code.ADMINISTRATOR)
    new = types.create_document_type(name="Assegurança (inventat)", actor=admin)
    assert not new.is_identity
    assert not types.set_document_type_active(new, False, actor=admin).active
    with pytest.raises(Http404):
        types.create_document_type(name="Un altre", actor=make_admin(Role.Code.SECRETARY))


def test_the_box_is_ticked_with_lc8_and_the_change_is_audited(annual, make_admin):  # noqa: F811
    with pytest.raises(Http404):
        types.set_requires_identity_copy(annual, True, actor=make_admin(Role.Code.SECRETARY))
    treasurer = make_admin(Role.Code.TREASURER)
    assert types.set_requires_identity_copy(annual, True, actor=treasurer).requires_identity_copy
    assert AuditEntry.objects.filter(
        action=types.ACTION_IDENTITY, actor_account=treasurer, target_id=str(annual.pk)
    ).exists()


def test_the_migrations_start_closed_and_can_be_undone():
    assert not LicenceType.objects.filter(requires_identity_copy=True).exists()
    assert Setting.objects.get(key="activities.filing_identity_copy").initial_value is False
    settings = Setting.objects.filter(module="licences")
    for key, limits in (
        ("document_retention_months", (12, 1, 72)),
        ("identity_copy_days", (30, 1, 90)),
    ):
        setting = settings.get(key=f"licences.{key}")
        assert (setting.initial_value, setting.min_value, setting.max_value) == limits
    core = importlib.import_module("apps.core.migrations.0138_licence_documents")
    cells = RolePermission.objects.filter(permission_code__in={code for _role, code in core.CELLS})
    assert cells.count() == len(core.CELLS)
    core.unload(django_apps, None)
    assert not cells.exists()
    core.load(django_apps, None)
    assert cells.count() == len(core.CELLS)
