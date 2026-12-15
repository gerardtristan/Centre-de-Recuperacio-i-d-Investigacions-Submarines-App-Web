"""Regla general «qui pot…» (decisió 115): l'Administrador edita per defecte els països de l'IBAN
(AJ5b-10, P-386) i els ajustos VC-31, VC-36 i VC-37 (P-504); el Tresorer es queda. La migració
de dades no toca una cel·la que algú ja ha canviat."""

import importlib

import pytest
from django.apps import apps as django_apps

from apps.core.models import Role, RolePermission
from apps.core.permissions import scope_for
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
migration = importlib.import_module("apps.core.migrations.0099_administrator_default_settings_115")


@pytest.mark.parametrize("code", migration.CODES)
@pytest.mark.parametrize("role", [R.ADMINISTRATOR, R.TREASURER])
def test_the_administrator_and_the_treasurer_edit(make_admin, role, code):  # noqa: F811
    assert scope_for(make_admin(role), code) == "all"


def test_a_cell_changed_in_the_editor_is_left_as_it_is():
    cells = RolePermission.objects.filter(
        role__code=R.ADMINISTRATOR, permission_code__in=migration.CODES
    )
    migration.unload(django_apps, None)
    assert not cells.exists()
    RolePermission.objects.create(
        role=Role.objects.get(code=R.ADMINISTRATOR),
        permission_code=migration.CODES[0],
        scope="read",
    )
    migration.load(django_apps, None)
    assert dict(cells.values_list("permission_code", "scope")) == {
        migration.CODES[0]: "read",
        **{code: "all" for code in migration.CODES[1:]},
    }
    migration.unload(django_apps, None)  # només treu les que ha creat
    assert list(cells.values_list("scope", flat=True)) == ["read"]
