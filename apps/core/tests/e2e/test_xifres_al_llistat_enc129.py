"""ENC-129 (decisió 134) al navegador: del dashboard, cada xifra obre el seu llistat ja filtrat, amb
el mateix nombre. Captures a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.tests.helpers import a_member
from apps.members.models import Member

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_each_figure_opens_its_list_with_the_same_number(
    page, live_server, transactional_db, review
):
    today = timezone.localdate()
    admin = make_admin("admin.prova", "administrator", "secretary", "treasurer", "courses_manager")
    for status in ("active", "active", "active", "unpaid", "left"):
        a_member(status=status, account=False)
    joined = Member.objects.filter(status="active").order_by("pk").values_list("pk", flat=True)[:2]
    Member.objects.filter(pk__in=list(joined)).update(joined_on=today)
    cache.clear()
    login_admin(page, live_server.url, admin.login)
    general = f"{live_server.url}{reverse('administration:dashboard')}?periode=year"

    def follow(panel, name, link):
        page.goto(panel)
        card = page.locator(".targeta", has=page.get_by_role("heading", name=name, exact=True))
        card.get_by_role("link", name=link).click()

    page.goto(general)
    review("dashboard-general-enllacos")
    follow(general, "Altes del període", "Veure les 2 altes")
    expect(page.locator("#llistat-resum")).to_have_text("2 socis")
    expect(page.get_by_label("Data d'alta: des del")).to_have_value(f"{today.year}-01-01")
    review("socis-altes-del-periode")
    follow(general, "Socis actius", "Veure els 3 socis")
    expect(page.locator("#llistat-resum")).to_have_text("3 socis")
