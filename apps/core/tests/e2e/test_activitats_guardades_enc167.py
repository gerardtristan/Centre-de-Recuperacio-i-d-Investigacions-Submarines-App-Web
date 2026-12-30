"""ENC-167 al navegador: una sòcia guarda una sortida des de la fitxa, la troba a «Activitats
guardades» i la treu. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import saved, states
from apps.activities.tests.helpers import a_member, an_open_outing

from .conftest import make_admin
from .test_activitats_meves import log_in

pytestmark = pytest.mark.e2e


def test_a_member_saves_an_activity(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada a les illes")
    cancelled = an_open_outing(manager, title="Sortida inventada de nit")
    account = a_member("Sòcia")
    saved.save(account.person, cancelled.pk)
    states.cancel(cancelled, by=manager, reason="Mala mar")

    log_in(page, live_server, account)
    page.goto(f"{live_server.url}{reverse('activities:public_detail', args=[outing.pk])}")
    page.get_by_role("button", name=re.compile("^Guarda.*a les illes")).click()
    expect(page.get_by_role("button", name="Treu-la de les guardades")).to_be_visible()
    review("guardades-fitxa")
    page.goto(f"{live_server.url}{reverse('activities:public_list')}")
    expect(page.get_by_role("button", name="Treu-la de les guardades")).to_be_visible()
    review("guardades-cataleg")
    page.goto(f"{live_server.url}{reverse('activities:mine')}")
    page.get_by_role("link", name="Activitats guardades").click()
    card = page.locator("section", has=page.get_by_role("heading", name="Sortida inventada de nit"))
    expect(card.get_by_text("Cancel·lada")).to_be_visible()
    expect(card.get_by_role("link")).to_have_count(0)
    review("guardades-llista")
    page.get_by_role("button", name=re.compile("^Treu-la.*a les illes")).click()
    expect(page.get_by_role("heading", name="Sortida inventada a les illes")).to_have_count(0)
