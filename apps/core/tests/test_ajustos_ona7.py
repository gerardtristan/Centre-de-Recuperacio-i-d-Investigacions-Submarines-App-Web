"""Onada 7 (decisions 134 i 141; VC-93 a VC-97): els cinc ajustos nous, qui els edita, els seus
rangs i la migració `core/0151`, endavant i enrere."""

from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError

from apps.core import business_settings as service
from apps.core import permissions
from apps.core.models import PermissionMatrixVersion, Role, RolePermission, Setting

pytestmark = pytest.mark.django_db
R = Role.Code
migration = import_module("apps.core.migrations.0151_wave_7_settings")

ADMIN, COURSES = {R.ADMINISTRATOR}, {R.ADMINISTRATOR, R.COURSES_MANAGER}
# clau: (permís, apartat, inicial, valors bons, valors dolents, qui l'edita)
CASES = {
    "dashboard.duration_min_cases": ("AJ08-7", "dashboard", 5, (3, 50), (2, 51, "5"), ADMIN),
    "treasury.aging_buckets": (
        "AJ5b-19", "payments", [30, 60], ([1], [1, 90, 180, 270, 365]),
        ([], [0], [366], [60, 30], [30, 30], [1, 2, 3, 4, 5, 6], 30), {*ADMIN, R.TREASURER},
    ),
    "activities.instructor_rest_hours": ("AJ02-34", "activities", 0, (0, 48), (-1, 49), COURSES),
    "activities.instructor_max_sessions_week": (
        "AJ02-35", "activities", 0, (0, 50), (-1, 51), COURSES,
    ),
    "activities.availability_keep_days": (
        "AJ02-36", "activities", 90, (7, 365), (6, 366), COURSES,
    ),
}  # fmt: skip


def test_the_cases_are_the_ones_of_the_migration_and_the_refs_are_not_repeated():
    assert set(CASES) == set(migration.SETTINGS)
    refs = [p.ref for p in permissions.CATALOG.values()]
    assert not [ref for ref, *_ in CASES.values() if refs.count(ref) != 1]


@pytest.mark.parametrize("key", CASES)
def test_value_range_and_editors(key, make_admin):
    ref, section, initial, good, bad, editors = CASES[key]
    setting = Setting.objects.get(key=key)
    assert permissions.CATALOG[service.permission_code(key)].ref == ref
    assert (setting.module, service.get(key)) == (section, initial)
    assert {role for role in R.values if service.can_edit(make_admin(role), setting)} == editors
    for role in editors:
        account = make_admin(role)
        for value in good:
            service.change(key, value, account)
            assert service.get(key) == value
        for value in bad:
            with pytest.raises(ValidationError):
                service.change(key, value, account)


def test_the_migration_can_be_undone_and_done_again(make_admin):
    def state():
        return (
            Setting.objects.filter(key__in=migration.SETTINGS).count(),
            RolePermission.objects.filter(permission_code__in=migration.CODES).count(),
            PermissionMatrixVersion.objects.filter(note=migration.NOTE).count(),
        )

    assert state() == (5, 9, 1)
    migration.unload(django_apps, None)
    assert state() == (0, 0, 0)
    migration.load(django_apps, None)
    migration.load(django_apps, None)
    assert state() == (5, 9, 1)

    service.change("activities.availability_keep_days", 30, make_admin(R.ADMINISTRATOR))
    migration.unload(django_apps, None)  # un valor canviat té historial: no s'esborra
    assert state() == (1, 0, 0)
