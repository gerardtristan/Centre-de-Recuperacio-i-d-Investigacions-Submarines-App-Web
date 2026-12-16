"""«Inscripcions per setmana» per mes quan el període té més setmanes que el llindar (T-M08-11b;
`dashboard.weekly_max_weeks`, 14 d'inici; P-833). Els grups petits (RN-M08-02) es compten sobre
els mesos, no sobre les setmanes. Només dades inventades."""

import datetime

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_person, a_place, outing_data
from apps.core import business_settings
from apps.core.models import Role, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.dashboard import panels

pytestmark = pytest.mark.django_db
KEY = "dashboard.weekly_max_weeks"
NOW = timezone.make_aware(datetime.datetime(2027, 6, 20, 12))
YEAR = (datetime.date(2027, 1, 1), datetime.date(2027, 12, 31))  # 53 setmanes (dilluns 28/12/2026)
QUARTER = (datetime.date(2027, 1, 1), datetime.date(2027, 3, 31))  # 14 setmanes (28/12 a 29/3)
MONTH = (datetime.date(2027, 2, 1), datetime.date(2027, 2, 28))  # 4 setmanes


@pytest.fixture
def enrol(make_admin):  # noqa: F811
    place = a_place(make_admin(Role.Code.COURSES_MANAGER), prices=None)
    target = Activity.objects.create(**outing_data(
        place, starts_on=datetime.date(2027, 12, 20), ends_on=datetime.date(2027, 12, 20),
        max_places=100, status=Activity.Status.OPEN,
    ))  # fmt: skip

    def made_on(*days):
        for day in days:
            Enrolment.objects.create(
                activity=target, person=a_person("Inscrita"), status=Enrolment.Status.CONFIRMED,
                channel="account", price_kind="member", price_cents=4500,
                created_at=timezone.make_aware(datetime.datetime.combine(day, datetime.time(10))),
            )  # fmt: skip

    return made_on


def weekly(period):
    (breakdown,) = panels.panel("activity", *period, now=NOW)["weekly_enrolments"].breakdowns
    return breakdown


def test_the_setting_is_14_by_default():
    setting = Setting.objects.get(key=KEY)
    assert (setting.module, setting.value_type, setting.initial_value) == (
        "dashboard", "integer", 14,
    )  # fmt: skip
    # Revisió de la #667: alguns anys en tenen 54 de dilluns a dilluns (dashboard/0006).
    assert (setting.min_value, setting.max_value) == (1, 54)


def test_below_the_threshold_it_stays_by_week(enrol):
    enrol(datetime.date(2027, 2, 3))
    breakdown = weekly(MONTH)
    assert breakdown.label == ""
    assert list(breakdown.cells) == [
        datetime.date(2027, 2, 1), datetime.date(2027, 2, 8),
        datetime.date(2027, 2, 15), datetime.date(2027, 2, 22),
    ]  # fmt: skip


def test_above_the_threshold_it_goes_by_month_with_the_right_sums(enrol):
    # La setmana del dilluns 28/12/2026 té dies de desembre (fora) i de gener: compten a gener.
    enrol(*[datetime.date(2027, 1, 1)] * 3, *[datetime.date(2027, 1, 20)] * 2)
    # La setmana del dilluns 29/3 és de març i d'abril: cada dia va al seu mes.
    enrol(*[datetime.date(2027, 3, 31)] * 4, *[datetime.date(2027, 4, 1)] * 6)
    breakdown = weekly(YEAR)
    assert breakdown.label == "monthly"
    assert list(breakdown.cells) == [datetime.date(2027, month, 1) for month in range(1, 13)]
    counts = {key: cell.value for key, cell in breakdown.cells.items()}
    assert counts[datetime.date(2027, 1, 1)] == 5
    assert counts[datetime.date(2027, 3, 1)] == 4
    assert counts[datetime.date(2027, 4, 1)] == 6
    assert sum(counts.values()) == breakdown.total.value == 15


def test_small_groups_are_suppressed_on_the_months_not_on_the_weeks(enrol):
    # Dues setmanes de febrer amb 2 cadascuna (per sota de 3), però el mes en té 4: es veu.
    enrol(*[datetime.date(2027, 2, 2)] * 2, *[datetime.date(2027, 2, 16)] * 2)
    enrol(*[datetime.date(2027, 5, 5)] * 9)
    cells = weekly(YEAR).cells
    assert cells[datetime.date(2027, 2, 1)].label(3) == "4"
    assert cells[datetime.date(2027, 5, 1)].label(3) == "9"
    assert cells[datetime.date(2027, 6, 1)].label(3) == "menys de 3"  # 0: un mes buit
    # Per setmanes, en un mes, les de 2 sí que s'amagarien.
    assert weekly(MONTH).cells[datetime.date(2027, 2, 1)].label(3) == "menys de 3"


def test_the_threshold_changes_from_the_setting(enrol, make_admin):  # noqa: F811
    enrol(datetime.date(2027, 2, 3))
    assert weekly(QUARTER).label == ""  # 14 setmanes: cap trimestre no passa a mesos
    admin = make_admin(Role.Code.ADMINISTRATOR)
    business_settings.change(KEY, 13, admin, note="Prova inventada")
    assert weekly(QUARTER).label == "monthly"  # 14 > 13
    business_settings.change(KEY, 54, admin, note="Prova inventada")
    assert len(weekly(YEAR).cells) == 53


def test_the_page_says_month_in_the_column_and_the_labels(enrol, make_admin):  # noqa: F811
    year = timezone.localdate().year  # «Aquest any» de la pantalla, el de veritat
    enrol(datetime.date(year, 2, 3))
    cache.clear()
    response = admin_client(make_admin(Role.Code.ADMINISTRATOR)).get(
        reverse("administration:dashboard_panel", args=["activity"]) + "?periode=year"
    )
    cache.clear()
    (block,) = [b for b in response.context["blocks"] if b["code"] == "weekly_enrolments"]
    assert block["column"] == "Mes"
    (breakdown,) = block["breakdowns"]
    assert breakdown["label"] == "Inscripcions per mes"
    assert block["name"] == "Inscripcions per mes"  # la targeta ja ho diu (auditoria, F16)
    assert block["hide_title"] is True  # el títol del gràfic la repetiria
    labels = [row[0] for row in breakdown["files"]]
    assert len(labels) == 12
    assert labels[1] == date_format(datetime.date(year, 2, 1), "YEAR_MONTH_FORMAT")
    assert "Inscripcions per mes" in main_of(response.content.decode())


def test_the_settings_screen_names_it_and_only_the_administrator_edits_it(make_admin):  # noqa: F811
    """AJ08-5 (core/0093): nom llegible a la pantalla d'ajustos; el RCS, amb «Cons.» de l'apartat,
    el veu però no el canvia."""
    section = reverse("administration:settings_section", args=["dashboard"])
    detail = reverse("administration:setting_detail", args=["dashboard", KEY])
    admin = admin_client(make_admin(Role.Code.ADMINISTRATOR))
    page = admin.get(section).content.decode()
    assert "Màxim de setmanes de les inscripcions per setmana al dashboard (P-833)" in page
    assert admin.post(detail, {"value": "20", "note": "Prova"}).status_code == 302
    assert business_settings.get(KEY) == 20
    manager = admin_client(make_admin(Role.Code.COURSES_MANAGER))
    assert manager.post(detail, {"value": "30", "note": "Prova"}).status_code == 404
    assert business_settings.get(KEY) == 20
