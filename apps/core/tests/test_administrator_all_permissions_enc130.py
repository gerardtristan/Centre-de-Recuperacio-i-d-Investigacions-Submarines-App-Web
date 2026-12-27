"""ENC-130 (decisió 134, respostes 11 i 18; RN-RP-23): l'administrador té, de sortida, tots els
permisos editables amb l'abast més ampli, tret dels que només admeten «les seves sessions». Els
protegits amb dades bancàries continuen sense administrador, i la migració de dades només toca
les cel·les de l'administrador i es pot desfer. Només dades inventades."""

import importlib

import pytest
from django.apps import apps as django_apps

from apps.core.models import PermissionMatrixVersion, Role, RolePermission
from apps.core.permission_catalog import CATALOG, PERMISSIONS, SCOPE_OWN_SESSIONS
from apps.core.permissions import has_perm, scope_for
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

R = Role.Code
migration = importlib.import_module(
    "apps.core.migrations.0130_administrator_all_editable_permissions"
)
ACTIONS = migration.CODES[:18]  # les 18 accions de l'encàrrec; la resta són `settings.edit.*`
ONLY_OWN_SESSIONS = {"AC10a", "AC10b", "AC12"}  # RN-RP-04
PROTECTED_WITHOUT_ADMINISTRATOR = {"B3", "C5", "AJ12"}  # 044 i 051; resposta 18 = A


def others():
    return sorted(
        RolePermission.objects.exclude(role__code=R.ADMINISTRATOR).values_list(
            "role__code", "permission_code", "scope"
        )
    )


def administrator_cells():
    return dict(
        RolePermission.objects.filter(role__code=R.ADMINISTRATOR).values_list(
            "permission_code", "scope"
        )
    )


# --- Criteri 1: el catàleg --------------------------------------------------------------------


@pytest.mark.parametrize("perm", [p for p in PERMISSIONS if not p.protected], ids=lambda p: p.ref)
def test_every_editable_permission_starts_with_the_administrator(perm):
    """Un permís editable nou que neixi sense l'administrador fa fallar aquesta prova."""
    if perm.allowed_scopes == (SCOPE_OWN_SESSIONS,):
        assert perm.ref in ONLY_OWN_SESSIONS and R.ADMINISTRATOR not in perm.initial
    else:
        assert perm.initial.get(R.ADMINISTRATOR) == perm.allowed_scopes[0]


def test_the_migration_lists_what_the_order_says():
    assert len(ACTIONS) == 18 and not [c for c in ACTIONS if c.startswith("settings.")]
    assert all(code.startswith("settings.edit.") for code in migration.CODES[18:])
    assert len(migration.SECTIONS) == 10
    assert all(CATALOG[code].allowed_scopes[0] == "all" for code in migration.SECTIONS)


# --- Criteri 2: els protegits -----------------------------------------------------------------


@pytest.mark.django_db
def test_bank_data_permissions_stay_protected_and_without_the_administrator(make_admin):  # noqa: F811
    by_ref = {p.ref: p for p in PERMISSIONS}
    admin = make_admin(R.ADMINISTRATOR)
    for ref in PROTECTED_WITHOUT_ADMINISTRATOR:
        perm = by_ref[ref]
        assert perm.protected and R.ADMINISTRATOR not in perm.initial
        assert not has_perm(admin, perm.code)
        assert not RolePermission.objects.filter(permission_code=perm.code).exists()
    assert "A9" not in by_ref  # l'IBAN complet no és cap permís: no el té ningú (044)
    assert not PROTECTED_WITHOUT_ADMINISTRATOR & {
        CATALOG[code].ref for code in migration.CODES + migration.SECTIONS
    }


# --- Criteri 5: les 18 accions, també «Conciliació» -------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize("code", ACTIONS)
def test_the_administrator_can_do_each_of_the_18_actions(make_admin, code):  # noqa: F811
    assert scope_for(make_admin(R.ADMINISTRATOR), code) == "all"


@pytest.mark.django_db
@pytest.mark.parametrize("code", migration.SECTIONS)
def test_the_administrator_edits_every_settings_section(make_admin, code):  # noqa: F811
    assert scope_for(make_admin(R.ADMINISTRATOR), code) == "all"


# --- Criteris 3, 4 i 6: la migració -----------------------------------------------------------


@pytest.mark.django_db
def test_the_migration_only_touches_the_administrator_and_can_be_undone():
    after, rest = administrator_cells(), others()
    version = PermissionMatrixVersion.objects.get(note=migration.NOTE)
    # Criteri 6: la versió de la matriu diu cada cel·la, amb l'abast d'abans i el d'ara.
    assert {(c["role"], c["after"]) for c in version.diff} == {("administrator", "all")}
    assert {c["permission"]: c["before"] for c in version.diff} == {
        **dict.fromkeys(migration.CODES),
        **dict.fromkeys(migration.SECTIONS, "read"),
    }

    migration.unload(django_apps, None)
    before = administrator_cells()
    assert not set(before) & set(migration.CODES)
    assert {before[code] for code in migration.SECTIONS} == {"read"}
    # Criteri 3: la resta de cel·les de l'administrador no s'han mogut.
    touched = set(migration.CODES + migration.SECTIONS)
    assert {k: v for k, v in before.items() if k not in touched} == {
        k: v for k, v in after.items() if k not in touched
    }
    assert not PermissionMatrixVersion.objects.filter(note=migration.NOTE).exists()

    migration.load(django_apps, None)
    assert administrator_cells() == after
    assert others() == rest  # criteri 4: cap altre rol


@pytest.mark.django_db
def test_a_cell_changed_in_the_editor_is_left_as_it_is():
    migration.unload(django_apps, None)
    admin = Role.objects.get(code=R.ADMINISTRATOR)
    # A l'editor, algú ha tret l'apartat de pagaments i ha deixat les fotos només en consulta.
    RolePermission.objects.filter(role=admin, permission_code="settings.section.payments").delete()
    photos = RolePermission.objects.create(
        role=admin, permission_code="activities.card_photos.view", scope="read"
    )
    migration.load(django_apps, None)
    cells = administrator_cells()
    assert cells["activities.card_photos.view"] == "read"
    assert cells["settings.section.payments"] == "all"  # no hi era: es crea
    diff = PermissionMatrixVersion.objects.get(note=migration.NOTE).diff
    assert "activities.card_photos.view" not in {c["permission"] for c in diff}

    # Després de la migració, algú estreny a l'editor una cel·la que va crear: desfer-la no la
    # toca, perquè ja no és com la va deixar.
    card = RolePermission.objects.filter(
        role=admin, permission_code="activities.participant_card.view"
    )
    card.update(scope="own_sessions")
    migration.unload(django_apps, None)
    cells = administrator_cells()
    assert cells["activities.participant_card.view"] == "own_sessions"
    assert "settings.section.payments" not in cells  # la va crear `load`
    assert cells["settings.section.members"] == "read"  # la va canviar `load`
    photos.refresh_from_db()
    assert photos.scope == "read"
