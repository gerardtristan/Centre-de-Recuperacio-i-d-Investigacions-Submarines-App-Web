"""«Quant triga cada tràmit» al navegador (ENC-173; Lapso): el tresorer veu on s'encallen les
altes, obre l'etapa que les frena i arriba als càrrecs oberts. Pantalles a 1280, 390 i 320 px. Només
dades inventades."""

import pytest
from django.core.cache import cache
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Person
from apps.core.tests.test_durations_enc173 import a_charge, a_join, ago

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_slow_stage_and_the_open_ones(page, live_server, transactional_db, review):
    cache.clear()
    for number, days in enumerate((3, 9, 12, 20, 45)):
        person = Person.objects.create(first_name=f"Prova {number}", origin="web")
        a_join(person, ago(days + 2), ago(days), ago(0, 1))
    a_charge(person, ago(8))
    login_admin(page, live_server.url, make_admin("tresorer.prova", "treasurer").login)
    page.goto(live_server.url + reverse("administration:dashboard") + "?periode=last_12_months")

    block = page.locator("section", has=page.get_by_role("heading", name="Quant triga cada tràmit"))
    joins = block.get_by_role("row", name="Alta de soci")
    expect(joins).to_contain_text("14 dies")  # 12 + 2, el del mig
    expect(joins).to_contain_text("Pagament de la quota")
    expect(block.get_by_role("row", name="Homologació")).to_contain_text("Encara n'hi ha pocs")
    stage = block.locator("summary", has_text="Alta de soci · Pagament de la quota")
    expect(stage).to_contain_text("on s'encalla")
    stage.click()
    chart = "Pagament de la quota: com es reparteixen 5 casos"
    expect(block.get_by_role("figure", name=chart)).to_be_visible()
    review("tramits")

    block.get_by_role("link", name="Pendents per antiguitat").click()
    expect(page.locator("#llistat tbody tr")).to_have_count(1)
