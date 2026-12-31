"""ENC-168: la pantalla de signatures és només per a una sessió d'administració, només llegeix i
porta el correu, el logotip i, si s'ha posat a «Ajustos», l'adreça postal del club (P-1398 B)."""

from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.core import business_settings, permissions
from apps.core.models import AuditEntry, PermissionMatrixVersion, RolePermission, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.views.signatures import ADDRESS

pytestmark = pytest.mark.django_db


def test_any_admin_gets_the_club_email_and_logo(make_admin, login_as, settings):  # noqa: F811
    settings.PUBLIC_SITE_URL = "https://cris1954.cat"
    client = login_as(make_admin("secretary"), AREA_ADMIN)
    url = reverse("administration:signatures")
    page = client.get(url).content.decode()
    assert 'data-af="correu"' in page and f'value="{settings.EMAIL_REPLY_TO}"' in page
    assert 'data-logo="https://cris1954.cat/static/img/marca/cris-correu-192.png"' in page
    assert client.post(url).status_code == 405


def test_without_an_admin_session_there_is_no_screen(client, login_as, personal_account):
    url = reverse("administration:signatures")
    assert client.get(url).status_code in (302, 404)
    assert login_as(personal_account, AREA_PERSONAL).get(url).status_code in (302, 404)


# --- ENC-182 (b): l'adreça postal del club (VC-98, AJ01-24) ---------------------------------------


def address_field(client):
    page = client.get(reverse("administration:signatures")).content.decode()
    return page.split('data-af="adreca"')[1].split(">")[0]


def test_the_address_is_born_empty_and_the_secretary_puts_it(make_admin, login_as):  # noqa: F811
    secretary = login_as(make_admin("secretary"), AREA_ADMIN)
    assert business_settings.get(ADDRESS) == "" and 'value=""' in address_field(secretary)
    section = secretary.get(reverse("administration:settings_section", args=["members"]))
    assert "Adreça postal del club" in section.content.decode()
    url = reverse("administration:setting_detail", args=["members", ADDRESS])
    assert "Desa" in secretary.get(url).content.decode()
    text = "Carrer Inventat, 0\r\n00000 Vila Inventada"  # dues línies: al camp, una
    assert secretary.post(url, {"value": text, "note": ""}).status_code == 302
    assert 'value="Carrer Inventat, 0 00000 Vila Inventada"' in address_field(secretary)
    assert AuditEntry.objects.get(action=business_settings.ACTION_CHANGED).field == ADDRESS
    secretary.post(url, {"value": "", "note": ""})  # es pot tornar a buidar
    assert 'value=""' in address_field(secretary)


def test_the_address_is_only_text_and_not_too_long(make_admin, login_as):  # noqa: F811
    admin = make_admin("administrator")
    business_settings.change(ADDRESS, '"><script>alert(1)</script>', admin)
    page = login_as(admin, AREA_ADMIN).get(reverse("administration:signatures")).content.decode()
    assert "<script>alert(1)" not in page
    assert 'value="&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;"' in page
    business_settings.change(ADDRESS, "a" * 120, admin)  # el mateix màxim que el camp
    with pytest.raises(ValidationError):
        business_settings.change(ADDRESS, "a" * 121, admin)


def test_only_the_secretary_and_the_administrator_edit_it(make_admin):  # noqa: F811
    perm = permissions.CATALOG[business_settings.permission_code(ADDRESS)]
    assert perm.ref == "AJ01-24" and set(perm.initial) == {"administrator", "secretary"}
    assert [p.ref for p in permissions.CATALOG.values()].count("AJ01-24") == 1
    setting = Setting.objects.get(key=ADDRESS)
    roles = ("administrator", "secretary", "treasurer", "president", "instructor", "board")
    editors = {role for role in roles if business_settings.can_edit(make_admin(role), setting)}
    assert editors == {"administrator", "secretary"}


def test_the_migration_can_be_undone_and_done_again():
    migration = import_module("apps.core.migrations.0152_club_postal_address")

    def state():
        return (
            Setting.objects.filter(key=ADDRESS).count(),
            RolePermission.objects.filter(permission_code=migration.CODE).count(),
            PermissionMatrixVersion.objects.filter(note=migration.NOTE).count(),
        )

    assert state() == (1, 2, 1)
    migration.unload(django_apps, None)
    assert state() == (1, 0, 0)  # l'ajust es queda: un valor canviat té historial
    migration.load(django_apps, None)
    migration.load(django_apps, None)
    assert state() == (1, 2, 1)
