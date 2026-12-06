"""T-M07-08 (el que quedava): un visitant passa les pàgines de `/noticies/`
(`website.news_page_size`). Dades inventades."""

import datetime

import pytest
from playwright.sync_api import expect

from apps.core.models import Setting
from apps.website import news

from .conftest import make_admin

pytestmark = pytest.mark.e2e


def test_visitor_pages_through_the_news(page, live_server, transactional_db, review):
    Setting.objects.filter(key=news.PAGE_SIZE).update(initial_value=5)
    editor = make_admin("web.pagines", "administrator")
    for n in range(7):
        item = news.save_news(
            None, actor=editor, title=f"Sortida inventada {n + 1}", slug=f"sortida-{n + 1}",
            date=datetime.date(2026, 11, 1 + n), body="Text inventat.",
        )  # fmt: skip
        news.publish(item, actor=editor)

    page.goto(f"{live_server.url}/noticies/")
    expect(page.get_by_text("Pàgina 1 de 2")).to_be_visible()
    expect(page.get_by_role("link", name="Sortida inventada 7")).to_be_visible()
    review("noticies-pagina-1")
    page.get_by_role("link", name="Més antigues").click()
    expect(page.get_by_text("Pàgina 2 de 2")).to_be_visible()
    expect(page.get_by_role("link", name="Sortida inventada 1")).to_be_visible()
    review("noticies-pagina-2")
