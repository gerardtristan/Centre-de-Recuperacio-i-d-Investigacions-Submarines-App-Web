"""ENC-123 (decisió 134; VC-80; AJ01-21): «Carrega'n més» a les seccions de la fitxa del soci.

Criteris: (2) sense JavaScript, «Carrega'n més» és un enllaç; (3) cada fragment torna a comprovar
el permís de la seva secció; (4) sense res per carregar, cap botó; (5) amb 40 quotes, les mateixes
consultes que amb 2. I l'ajust, el permís i la migració. Dades inventades."""

import datetime
import importlib
import re

import pytest
from django.apps import apps as django_apps
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core import business_settings
from apps.core.models import PermissionMatrixVersion, Role, RolePermission, Setting
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import fees
from apps.members import settings as values
from apps.members.tests.test_fitxa_seccions_enc123 import (  # noqa: F401 (fixtures)
    KEYS,
    NEEDS,
    detail,
    issuer,
    member,
    part,
    shown,
    status_change,
)
from apps.members.tests.test_route_permissions import a_member, client_for

pytestmark = pytest.mark.django_db
D = datetime.date
R = Role.Code


def fragment(member, key, query=""):  # noqa: F811
    return reverse("administration:member_section", args=[member.pk, key]) + query


# --- Criteris 2 i 4: carregar-ne més ------------------------------------------------------------


def test_more_rows_is_a_link_that_works_without_javascript(make_admin, member):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))
    quotes = part(client.get(detail(member)).content.decode(), "quotes")
    assert quotes.count('<th scope="row"') == 5 and "5 de 7" in quotes
    assert "Carrega&#x27;n 2 més" in quotes or "Carrega'n 2 més" in quotes
    href = re.search(r'id="quotes-mes" href="([^"]+)"', quotes).group(1).replace("&amp;", "&")
    assert href == detail(member, "?obre=quotes&files=10#quotes")
    page = client.get(href).content.decode()
    assert shown(page, "quotes") and not shown(page, "historial")
    quotes = part(page, "quotes")
    assert quotes.count('<th scope="row"') == 7 and "7 de 7" in quotes
    assert "Carrega" not in quotes  # criteri 4


def test_the_fragment_brings_only_the_rows_of_its_section(make_admin, member):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))
    html = client.get(fragment(member, "quotes", "?files=10")).content.decode()
    assert html.count('<th scope="row"') == 7 and "Carrega" not in html
    assert "<html" not in html and "<summary" not in html and str(member.person) not in html
    assert client.post(fragment(member, "quotes")).status_code == 405


@pytest.mark.parametrize("files", ["", "0", "-3", "abc", "²", "9" * 5000])
def test_a_strange_number_of_rows_is_the_initial_one(make_admin, member, files):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))
    response = client.get(fragment(member, "quotes"), {"files": files})
    assert response.status_code == 200 and "5 de 7" in response.content.decode()


def test_the_number_of_rows_is_a_setting(make_admin, member):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)
    business_settings.change(values.DETAIL_ROWS, 3, admin)
    quotes = part(client_for(admin).get(detail(member)).content.decode(), "quotes")
    assert quotes.count('<th scope="row"') == 3 and "3 de 7" in quotes and "files=6" in quotes


# --- Criteri 3: cada fragment comprova el permís ------------------------------------------------


@pytest.mark.parametrize("key", NEEDS)
def test_each_fragment_asks_for_the_permission_of_its_section(make_admin, member, key):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))
    assert client.get(fragment(member, key)).status_code == 200
    RolePermission.objects.filter(permission_code=NEEDS[key]).delete()
    assert client.get(fragment(member, key)).status_code == 404
    others = [k for k in KEYS if k != key]
    assert all(client.get(fragment(member, k)).status_code == 200 for k in others)


def test_minimal_data_never_gets_the_join_date_in_a_fragment(make_admin, member):  # noqa: F811
    client = client_for(make_admin(R.TREASURER))
    for key in ("data-alta", "consentiments"):
        assert client.get(fragment(member, key)).status_code == 404
    imported = a_member("Importat")
    status_change(imported, "", "active", D(2011, 4, 5), origin="cluber_import")
    assert "05/04/2011" not in client.get(fragment(imported, "historial")).content.decode()


def test_without_the_list_permission_or_the_section_not_found(make_admin, member):  # noqa: F811
    assert client_for(make_admin(R.COURSES_MANAGER)).get(
        fragment(member, "historial")
    ).status_code == 404  # fmt: skip
    client = client_for(make_admin(R.ADMINISTRATOR))
    assert client.get(fragment(member, "inventada")).status_code == 404
    gone = reverse("administration:member_section", args=[987654, "historial"])
    assert client.get(gone).status_code == 404


# --- Criteri 5: les consultes -------------------------------------------------------------------


def test_more_rows_cost_the_same_queries(make_admin, issuer):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))

    def queries(count):
        payer = a_member(f"Quotes{count}", type_code="full")
        for year in range(2027 - count, 2027):
            fees.issue_annual_fee(payer, period=year, due_on=D(year, 5, 12), by=issuer)
        found = []
        for url in (
            detail(payer, "?obre=quotes&files=40"),
            fragment(payer, "quotes", "?files=40"),
        ):
            with CaptureQueriesContext(connection) as captured:
                assert client.get(url).status_code == 200
            found.append(len(captured))
        return found

    queries(1)  # escalfa el que només es llegeix una vegada
    assert queries(2) == queries(40)


# --- L'ajust i el permís ------------------------------------------------------------------------


def test_the_setting_and_its_permission():
    setting = Setting.objects.get(key="members.detail_rows")
    assert (setting.module, setting.initial_value, setting.min_value, setting.max_value) == (
        "members", 5, 1, 50,
    )  # fmt: skip
    code = "settings.edit.members.detail_rows"
    perm = CATALOG[code]
    assert perm.ref == "AJ01-21" and perm.initial == {R.ADMINISTRATOR: "all"}
    cells = RolePermission.objects.filter(permission_code=code)
    assert list(cells.values_list("role__code", "scope")) == [("administrator", "all")]


def test_the_migration_can_be_undone_and_redone():
    migration = importlib.import_module("apps.core.migrations.0135_member_detail_rows")
    cells = RolePermission.objects.filter(permission_code=migration.CODE)
    versions = PermissionMatrixVersion.objects.filter(note=migration.NOTE)
    migration.unload(django_apps, None)
    assert not cells.exists() and not versions.exists()
    assert not Setting.objects.filter(key=migration.KEY).exists()
    migration.load(django_apps, None)
    migration.load(django_apps, None)  # repetir-la no hi afegeix res
    assert (
        cells.count() == versions.count() == Setting.objects.filter(key=migration.KEY).count() == 1
    )
