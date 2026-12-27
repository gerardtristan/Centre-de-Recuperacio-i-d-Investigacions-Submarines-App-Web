"""ENC-128 (decisió 134, resposta 1; RN-M08-02; CA-M08-03): qui té DB1 veu les xifres exactes,
també les petites; qui no el té no veu ni la pàgina ni l'entrada del menú. Els ajustos de la mida
mínima d'un grup i de l'arrodoniment dels totals es retiren, amb els seus permisos, i les dues
migracions es poden desfer. El total exacte al gràfic i a la taula alternativa (criteri 2) és a
`test_charts`; cap dada personal amb la llavor (criteri 4), a `test_principi_a_fi_08`. Només
dades inventades."""

import importlib

import pytest
from django.apps import apps as django_apps
from django.core.cache import cache
from django.urls import reverse

from apps.activities.tests.helpers import a_member
from apps.core import business_settings
from apps.core.models import PermissionMatrixVersion, Role, RolePermission, Setting, SettingVersion
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:dashboard")
MEMBERS = reverse("administration:dashboard_panel", args=["members"])
SECTION = reverse("administration:settings_section", args=["dashboard"])
settings_migration = importlib.import_module(
    "apps.dashboard.migrations.0008_retire_small_group_settings"
)
cells_migration = importlib.import_module(
    "apps.core.migrations.0131_retire_dashboard_small_group_permissions"
)
KEYS = tuple(settings_migration.SETTINGS)
SIZE, STEP = KEYS


@pytest.fixture(autouse=True)
def empty_cache():
    cache.clear()
    yield
    cache.clear()


def _figure(response, code):
    (block,) = [b for b in response.context["blocks"] if b["code"] == code]
    return block["value"]


def test_criterion_1_and_4_a_single_unpaid_member_says_1_and_no_name(make_admin):  # noqa: F811
    a_member("Impagadeta", status="unpaid", account=False)
    client = admin_client(make_admin(R.TREASURER))
    response = client.get(URL)
    assert _figure(response, "unpaid_members") == "1"
    page = main_of(response.content.decode())
    assert '<p class="parrilla-xifra xifra-viva">1</p>' in page
    members = main_of(client.get(MEMBERS).content.decode())
    for html in (page, members):  # criteri 4: la xifra, i cap nom
        assert "Impagadeta" not in html and "menys de" not in html and "≈" not in html


def test_criterion_2_the_total_of_the_real_breakdown_is_the_sum_of_its_rows(make_admin):  # noqa: F811
    a_member("Activa", account=False)  # un sol soci actiu: abans, «menys de 3»
    response = admin_client(make_admin(R.SECRETARY)).get(MEMBERS)
    (block,) = [b for b in response.context["blocks"] if b["code"] == "active_by_type"]
    (breakdown,) = block["breakdowns"]
    assert sum(int(figure) for _label, figure, _pc in breakdown["files"]) == 1
    assert breakdown["total"] == "1"
    assert _figure(admin_client(make_admin(R.SECRETARY)).get(URL), "active_members") == "1"


def test_criterion_3_without_db1_no_page_and_no_menu_entry(make_admin):  # noqa: F811
    """DB1 es treu a la matriu, sense programar res: el rol deixa de veure la pàgina i l'entrada."""
    home = reverse("administration:home")
    with_db1 = admin_client(make_admin(R.SECRETARY))
    assert with_db1.get(URL).status_code == 200
    assert f'href="{URL}"' in with_db1.get(home).content.decode()
    without = admin_client(make_admin(R.TREASURER, without=("dashboard.view",)))
    assert without.get(URL).status_code == 404
    assert without.get(MEMBERS).status_code == 404
    assert f'href="{URL}"' not in without.get(home).content.decode()


def test_the_two_settings_and_their_permissions_are_gone(make_admin):  # noqa: F811
    assert not Setting.objects.filter(key__in=KEYS).exists()
    assert not RolePermission.objects.filter(permission_code__in=cells_migration.CODES).exists()
    assert not set(cells_migration.CODES) & set(CATALOG)
    assert cells_migration.CODES == tuple(f"settings.edit.{key}" for key in KEYS)
    page = main_of(admin_client(make_admin(R.ADMINISTRATOR)).get(SECTION).content.decode())
    assert "ocupació baixa al dashboard" in page  # la resta de l'apartat hi continua sent
    assert "Mida mínima" not in page and "arrodoniment" not in page


def test_the_settings_migration_brings_them_back_as_they_were_and_retires_them_again():
    settings_migration.restore(django_apps, None)
    settings_migration.restore(django_apps, None)  # idempotent
    rows = Setting.objects.filter(key__in=KEYS).order_by("key")
    assert [
        (s.key, s.module, s.value_type, s.initial_value, s.min_value, s.max_value) for s in rows
    ] == [(SIZE, "dashboard", "integer", 3, 2, 10), (STEP, "dashboard", "integer", 5, 1, 100)]
    assert business_settings.get(SIZE) == 3 and business_settings.get(STEP) == 5
    settings_migration.retire(django_apps, None)
    assert not Setting.objects.filter(key__in=KEYS).exists()


def test_a_setting_someone_changed_keeps_its_history_and_comes_back_with_its_value(
    make_admin,  # noqa: F811
):
    """L'historial d'un ajust només admet files noves: la fila no s'esborra, surt de l'apartat."""
    settings_migration.restore(django_apps, None)
    admin = make_admin(R.ADMINISTRATOR)
    changed = Setting.objects.get(key=SIZE)
    SettingVersion.objects.create(setting=changed, value=4, changed_by=admin, previous_value=3)
    settings_migration.retire(django_apps, None)
    assert not Setting.objects.filter(key=STEP).exists()  # sense canvis: s'esborra
    changed.refresh_from_db()
    assert changed.module == settings_migration.RETIRED and changed.versions.count() == 1
    assert not Setting.objects.filter(module="dashboard", key__in=KEYS).exists()
    page = main_of(admin_client(admin).get(SECTION).content.decode())
    assert SIZE not in page and "Mida mínima" not in page
    detail = reverse("administration:setting_detail", args=[changed.module, SIZE])
    assert admin_client(admin).get(detail).status_code == 404
    settings_migration.restore(django_apps, None)
    changed.refresh_from_db()
    assert changed.module == "dashboard" and business_settings.get(SIZE) == 4
    assert business_settings.get(STEP) == 5  # l'altre torna amb el valor inicial


def test_the_cells_migration_brings_back_exactly_the_cells_it_removed():
    """Les cel·les de l'administrador (0078 i 0095) i una que algú havia afegit a l'editor."""
    total, versions = RolePermission.objects.count(), PermissionMatrixVersion.objects.count()
    removed = PermissionMatrixVersion.objects.get(note=cells_migration.NOTE)
    assert sorted((c["permission"], c["role"], c["before"], c["after"]) for c in removed.diff) == [
        (code, "administrator", "all", None) for code in sorted(cells_migration.CODES)
    ]
    cells_migration.unload(django_apps, None)
    cells = RolePermission.objects.filter(permission_code__in=cells_migration.CODES)
    assert sorted(cells.values_list("permission_code", "role__code", "scope")) == [
        (code, "administrator", "all") for code in sorted(cells_migration.CODES)
    ]
    assert PermissionMatrixVersion.objects.count() == versions - 1
    RolePermission.objects.create(
        role=Role.objects.get(code=R.TREASURER), permission_code=cells_migration.CODES[0],
        scope="all",
    )  # fmt: skip
    cells_migration.load(django_apps, None)
    assert not cells.exists() and RolePermission.objects.count() == total
    diff = PermissionMatrixVersion.objects.get(note=cells_migration.NOTE).diff
    assert {"role": "treasurer", "permission": cells_migration.CODES[0], "before": "all",
            "after": None} in diff  # fmt: skip
    cells_migration.unload(django_apps, None)
    assert cells.count() == 3  # també torna la del tresorer
    cells_migration.load(django_apps, None)
    cells_migration.load(django_apps, None)  # sense cel·les, no crea cap versió buida
    assert RolePermission.objects.count() == total
