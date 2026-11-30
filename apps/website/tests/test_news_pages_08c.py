"""Notícies per pàgines (T-M07-08, el que quedava): la mida és l'ajust `website.news_page_size`,
no una constant. Només dades inventades."""

import datetime

import pytest
from django.test import override_settings

from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import news

pytestmark = pytest.mark.django_db
DAY = datetime.date(2026, 11, 1)


@pytest.fixture
def twelve(make_admin):  # noqa: F811
    editor = make_admin(Role.Code.ADMINISTRATOR)
    for n in range(12):
        item = news.save_news(None, actor=editor, slug=f"nova-{n:02}", title=f"Nova {n:02}",
                              body="Text.", date=DAY + datetime.timedelta(days=n))  # fmt: skip
        news.publish(item, actor=editor)
    Setting.objects.filter(key=news.PAGE_SIZE).update(initial_value=5)


def _titles(response):
    return [item.title for item in response.context["page"]]


def test_the_page_size_is_a_setting_with_a_range():
    setting = Setting.objects.get(key=news.PAGE_SIZE)
    assert (setting.initial_value, setting.min_value, setting.max_value) == (10, 5, 50)


def test_pages_follow_the_setting_from_the_newest(client, twelve):
    first = client.get("/noticies/")
    assert _titles(first) == ["Nova 11", "Nova 10", "Nova 09", "Nova 08", "Nova 07"]
    assert "12 notícies" in first.content.decode() and "Pàgina 1 de 3" in first.content.decode()
    assert _titles(client.get("/noticies/?pagina=3")) == ["Nova 01", "Nova 00"]


@pytest.mark.parametrize(("value", "expected"), [("x", 1), ("0", 3), ("99", 3), ("-1", 3)])
def test_a_wrong_page_number_never_fails(client, twelve, value, expected):
    response = client.get(f"/noticies/?pagina={value}")
    assert response.status_code == 200
    assert response.context["page"].number == expected


def test_one_page_has_no_navigation(client):
    assert "Pàgina 1 de" not in client.get("/noticies/").content.decode()


@override_settings(PUBLIC_SITE_URL="https://web.example")
def test_each_page_is_its_own_canonical_address(client, twelve):
    html = client.get("/noticies/?pagina=2").content.decode()
    assert '<link rel="canonical" href="https://web.example/noticies/?pagina=2">' in html
    html = client.get("/noticies/?pagina=1").content.decode()
    assert '<link rel="canonical" href="https://web.example/noticies/">' in html
