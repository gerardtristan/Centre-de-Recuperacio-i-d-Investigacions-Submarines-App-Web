"""ENC-127 (decisió 134; VC-78; AJ00-3): treure els avisos llegits de la safata, un o tots els que
la pàgina ensenyava, i la tasca diària que esborra els de fa més dies que l'ajust. Dades
inventades."""

import datetime
import importlib
import re

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.core import audit, business_settings, files, locked_data, notices, tasks
from apps.core.models import Notice, PermissionMatrixVersion, Role, RolePermission, Setting
from apps.core.permissions import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db

ZONES = [("core", AREA_PERSONAL), ("administration", AREA_ADMIN)]


@pytest.fixture
def accounts(make_person, make_admin):  # noqa: F811
    """Els dos comptes d'una mateixa persona, per zona."""
    person = make_person()
    own = Account.objects.create_personal(person, "anna@example.org", "contrasenya-de-proves-1954")
    own.status = Account.Status.ACTIVE
    own.save()
    return {"core": own, "administration": make_admin("administrator", person=person)}


def read_notice(account, title="Ja llegit", days_ago=0):
    notice = notices.mark_read(account, notices.create(account, title).pk)
    if days_ago:
        Notice.objects.filter(pk=notice.pk).update(
            read_at=timezone.now() - datetime.timedelta(days=days_ago)
        )
    return notice


def titles():
    return set(Notice.objects.values_list("title", flat=True))


@pytest.mark.parametrize(("zone", "area"), ZONES)
def test_criterion_1_only_a_read_notice_can_be_removed(accounts, login_as, zone, area):
    account = accounts[zone]
    unread = notices.create(account, "Sense llegir")
    read = read_notice(account)
    client = login_as(account, area)
    html = client.get(reverse(f"{zone}:notices")).content.decode()
    url = f"{zone}:notice_remove"
    assert reverse(url, args=[read.pk]) in html and reverse(url, args=[unread.pk]) not in html
    assert client.post(reverse(url, args=[unread.pk])).status_code == 404
    assert client.get(reverse(url, args=[read.pk])).status_code == 405
    assert titles() == {"Sense llegir", "Ja llegit"}
    html = client.post(reverse(url, args=[read.pk]), follow=True).content.decode()
    assert "hem tret l&#x27;avís" in html and "Treu tots els llegits" not in html
    assert titles() == {"Sense llegir"}


@pytest.mark.parametrize(("zone", "area"), ZONES)
def test_criterion_2_another_accounts_notice_is_not_found(accounts, login_as, zone, area):
    """També el de l'altre compte de la mateixa persona (decisions 015 i 018)."""
    (other,) = [account for name, account in accounts.items() if name != zone]
    foreign = read_notice(other)
    client = login_as(accounts[zone], area)
    assert client.post(reverse(f"{zone}:notice_remove", args=[foreign.pk])).status_code == 404
    client.post(reverse(f"{zone}:notices_remove_all"), {"avisos": str(foreign.pk)})
    assert Notice.objects.filter(pk=foreign.pk).exists()


@pytest.mark.parametrize(("zone", "area"), ZONES)
def test_criterion_3_remove_all_only_reaches_the_read_ones_the_page_showed(
    accounts, login_as, zone, area
):
    account = accounts[zone]
    unread = notices.create(account, "Sense llegir")
    read_notice(account, "Llegit 1")
    read_notice(account, "Llegit 2")
    client = login_as(account, area)
    html = client.get(reverse(f"{zone}:notices")).content.decode()
    url = reverse(f"{zone}:notices_remove_all")
    form = html[html.index(f'action="{url}"') :]
    shown = re.search(r'name="avisos" value="([\d,]+)"', form)[1]
    assert len(shown.split(",")) == 2
    read_notice(account, "Llegit després")
    assert client.get(url).status_code == 405
    client.post(url, {"avisos": f"{shown},{unread.pk},x,-1,{10**30}"})
    assert titles() == {"Sense llegir", "Llegit després"}


def test_criterion_4_the_menu_counter_does_not_change(accounts, login_as):
    account = accounts["core"]
    notices.create(account, "Sense llegir")
    read = [read_notice(account, f"Llegit {n}") for n in range(3)]
    client = login_as(account, AREA_PERSONAL)
    counter = re.compile(r"safata-comptador\"><span class=\"baliza-punt\"[^>]*></span>(\d+) sense")
    home = reverse("core:home")
    assert counter.findall(client.get(home).content.decode()) == ["1"]
    client.post(reverse("core:notice_remove", args=[read[0].pk]))
    client.post(reverse("core:notices_remove_all"), {"avisos": f"{read[1].pk},{read[2].pk}"})
    assert titles() == {"Sense llegir"} and notices.unread_count(account) == 1
    assert counter.findall(client.get(home).content.decode()) == ["1"]


def test_criterion_5_with_zero_days_the_daily_task_removes_nothing(accounts, monkeypatch):
    monkeypatch.setattr(files, "purge_orphan_files", lambda: 0)
    read_notice(accounts["core"], days_ago=4000)
    assert business_settings.get(notices.KEEP_READ_DAYS) == 0
    tasks.purge_expired_files(timestamp=0)
    assert titles() == {"Ja llegit"}


def test_vc_78_the_daily_task_removes_the_ones_read_more_days_ago(accounts, monkeypatch):
    monkeypatch.setattr(files, "purge_orphan_files", lambda: 0)
    perm = CATALOG[business_settings.permission_code(notices.KEEP_READ_DAYS)]
    assert perm.ref == "AJ00-3" and perm.initial == {Role.Code.ADMINISTRATOR: "all"}
    admin = accounts["administration"]
    for wrong in (-1, 366):
        with pytest.raises(ValidationError):
            business_settings.change(notices.KEEP_READ_DAYS, wrong, admin, "Prova inventada")
    business_settings.change(notices.KEEP_READ_DAYS, 30, admin, "Prova inventada")
    old = notices.create(accounts["core"], "Antic sense llegir")
    Notice.objects.filter(pk=old.pk).update(created_at=timezone.now() - datetime.timedelta(900))
    read_notice(accounts["core"], "Fa 30 dies", days_ago=30)
    read_notice(accounts["core"], "Fa 31 dies", days_ago=31)
    read_notice(admin, "Fa 31 dies, l'altre compte", days_ago=31)
    tasks.purge_expired_files(timestamp=0)
    assert titles() == {"Antic sense llegir", "Fa 30 dies"}


def test_removing_the_notice_of_old_data_does_not_bring_it_back(accounts):
    """`locked_data.notify_kept` corre cada dia: el que ja ha avisat ho sap pel registre."""
    admin = accounts["administration"]
    perm = "settings.section.core"
    locked_data.notify_kept(perm, "2 registres antics inventats.")
    (notice,) = Notice.objects.filter(account=admin)
    notices.mark_read(admin, notice.pk)
    notices.remove(admin, notice.pk)
    locked_data.notify_kept(perm, "2 registres antics inventats.")
    assert not Notice.objects.exists()
    locked_data.notify_kept(perm, "3 registres antics inventats.")
    assert Notice.objects.get().text == "3 registres antics inventats."
    assert audit.AuditEntry.objects.filter(action=locked_data.KEPT_NOTICE).count() == 2


def test_the_migration_can_be_undone_and_done_again():
    migration = importlib.import_module("apps.core.migrations.0132_notices_keep_read_days")

    def state():
        return (
            Setting.objects.filter(key=migration.KEY).count(),
            RolePermission.objects.filter(permission_code=migration.CODE).count(),
            PermissionMatrixVersion.objects.filter(note=migration.NOTE).count(),
        )

    assert state() == (1, 1, 1)
    migration.unload(django_apps, None)
    assert state() == (0, 0, 0)
    migration.load(django_apps, None)
    assert state() == (1, 1, 1)
