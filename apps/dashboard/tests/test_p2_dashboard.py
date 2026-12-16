"""Auditoria de disseny, P2 del dashboard (T-DX-220): una sola adreça per al panell general,
«Què vol dir?» plegat, el títol de les inscripcions segons l'agrupació (F16) i una sola línia si
totes les files són amagades, l'enllaç a la safata de contacte i els saldos negatius en text.
Només dades inventades."""

import datetime
from types import SimpleNamespace

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.dashboard import panels

from .test_weeks_by_month import enrol  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:dashboard")


def panel_url(panel):
    return reverse("administration:dashboard_panel", args=[panel])


@pytest.fixture(autouse=True)
def empty_cache():
    cache.clear()
    yield
    cache.clear()


def test_general_has_one_address_and_keeps_the_period(make_admin):  # noqa: F811
    client = admin_client(make_admin(R.TREASURER))
    response = client.get(panel_url("general"), {"periode": "quarter"})
    assert response.status_code == 302 and response["Location"] == f"{URL}?periode=quarter"
    page = main_of(client.get(URL).content.decode())
    assert f'href="{URL}?periode=' in page  # la pestanya «General» porta a l'adreça canònica
    assert f'href="{panel_url("general")}' not in page


def test_the_redirect_keeps_the_permission(make_admin):  # noqa: F811
    assert admin_client(make_admin(R.INSTRUCTOR)).get(panel_url("general")).status_code == 404


def test_what_it_means_is_folded_and_the_titles_are_plain(make_admin):  # noqa: F811
    page = main_of(admin_client(make_admin(R.SECRETARY)).get(URL).content.decode())
    assert "<summary>Què vol dir?</summary>" in page
    assert "<strong>Què vol dir?</strong>" not in page
    assert '<h2 id="bloc-active_members">Socis actius</h2>' in page  # sense enllaç al títol
    members = reverse("administration:members_list")
    assert f'<a href="{members}">Veure el detall' in page


def activity_block(client, period="year"):
    response = client.get(panel_url("activity"), {"periode": period})
    (block,) = [b for b in response.context["blocks"] if b["code"] == "weekly_enrolments"]
    return block, main_of(response.content.decode())


def test_f16_the_title_says_month_when_grouped_by_month(enrol, make_admin):  # noqa: F811
    enrol(*[datetime.date(timezone.localdate().year, 2, 3)] * 4)
    block, page = activity_block(admin_client(make_admin(R.ADMINISTRATOR)))
    assert block["name"] == "Inscripcions per mes" and block["hide_title"] is True
    assert '<h2 id="bloc-weekly_enrolments">Inscripcions per mes</h2>' in page
    assert "Inscripcions per setmana" not in page


def test_f16_all_rows_hidden_is_one_line(enrol, make_admin):  # noqa: F811
    enrol(datetime.date(timezone.localdate().year, 2, 3))  # una sola: tots els mesos amagats
    block, page = activity_block(admin_client(make_admin(R.ADMINISTRATOR)))
    assert block["breakdowns"][0]["all_hidden"] == "Massa poques inscripcions per mostrar-les."
    assert "Massa poques inscripcions per mostrar-les. Total:" in page
    assert 'id="bloc-weekly_enrolments-1-titol"' not in page  # cap gràfic de 12 files


def test_f16_with_a_visible_month_the_chart_stays(enrol, make_admin):  # noqa: F811
    enrol(*[datetime.date(timezone.localdate().year, 2, 3)] * 4)
    block, _page = activity_block(admin_client(make_admin(R.ADMINISTRATOR)))
    assert block["breakdowns"][0]["all_hidden"] == ""


def test_pending_contact_messages_link_to_the_inbox_only_with_the_permission(
    make_admin,  # noqa: F811
    monkeypatch,
):
    counts = {"confirmed_subscribers": 0, "pending_contact_messages": 2}
    monkeypatch.setattr(panels.website, "counts", lambda: counts)
    inbox = reverse("administration:website_contact")
    secretary = admin_client(make_admin(R.SECRETARY))  # WP5
    assert f'href="{inbox}"' in main_of(secretary.get(panel_url("communication")).content.decode())
    cache.clear()
    treasurer = admin_client(make_admin(R.TREASURER))  # DB1, sense WP5
    page = main_of(treasurer.get(panel_url("communication")).content.decode())
    assert "Missatges de contacte pendents" in page and f'href="{inbox}"' not in page


def test_a_negative_balance_says_so_in_text(make_admin, monkeypatch):  # noqa: F811
    accounts = [
        SimpleNamespace(name="Caixa", active=True, balance_cents=-1250),
        SimpleNamespace(name="Banc", active=True, balance_cents=5000),
    ]
    monkeypatch.setattr(panels.treasury, "balances", lambda on: accounts)
    response = admin_client(make_admin(R.TREASURER)).get(panel_url("economic"))
    (block,) = [b for b in response.context["blocks"] if b["code"] == "treasury_balances"]
    figures = {label: figure for label, figure, _pc in block["breakdowns"][0]["files"]}
    assert figures == {"Caixa": "-12,50 € (en negatiu)", "Banc": "50,00 €"}
    assert panels.text("activity_margin", -100, 3) == "-1,00 € (en negatiu)"
    assert panels.text("activity_margin", 0, 3) == "0,00 €"
