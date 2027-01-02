"""Taula apilada (T-DX-234; auditoria T-DX-220, P1-8, CF3c i 7.1-d): al mòbil, un interval de dates
es llegeix junt, «14/06/2027 – 16/06/2027», al costat de l'etiqueta. Abans, la cel·la era flex amb
`space-between` i cada data quedava a una punta. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import an_open_outing

from .conftest import make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_a_date_range_stays_together_in_the_stacked_table(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    an_open_outing(
        manager, title="Sortida de tres dies inventada", open_to_non_members=True,
        starts_on=datetime.date(2027, 6, 14), ends_on=datetime.date(2027, 6, 16),
    )  # fmt: skip
    page.goto(f"{live_server.url}{reverse('activities:public_list')}")
    expect(page.get_by_role("heading", name="Cursos i sortides")).to_be_visible()
    review("activitats-taula-apilada")
    cell = page.locator('td[data-etiqueta="Dates"]').first
    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 900})
        first, last = (cell.locator("time").nth(i).bounding_box() for i in (0, 1))
        box = cell.bounding_box()
        # Les dues dates, a la mateixa línia i a tocar (només el guionet i dos espais entre elles),
        # i l'interval al final de la cel·la, no escampat per tota l'amplada.
        gap = last["x"] - (first["x"] + first["width"])
        assert gap < 24, (width, gap)
        assert abs(box["x"] + box["width"] - (last["x"] + last["width"])) < 2, (width, box, last)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.get_by_role("link", name="Més informació", exact=False).first.click()
    review("activitat-fitxa-apilada")
