"""ENC-165 (c) (§6.45): canviar una activitat de data des del mes. Arrossegar i el botó obren el
mateix a la finestra comuna; al mòbil, només el botó. Dades inventades."""

import datetime
import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import Activity
from apps.activities.tests.helpers import a_place, an_open_course, an_open_outing
from apps.activities.tests.test_attendance import enrolled

from .conftest import login_admin, make_admin, settle
from .test_calendari_administracio_enc165 import lesson

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
MONDAY, DAY = datetime.date(2027, 6, 14), datetime.timedelta(days=1)


def test_moving_by_dragging_and_with_the_button(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    laia, pool = make_admin("laia.prova", "instructor"), a_place(manager, prices=None)
    water = an_open_course(manager, title="Open Water", starts_on=MONDAY, ends_on=MONDAY + 7 * DAY)
    for n in (0, 7):
        lesson(water, "pool", MONDAY + n * DAY, (19, 21), pool, laia)
    photo = an_open_course(
        manager, title="Fotografia submarina", starts_on=MONDAY + 9 * DAY, ends_on=MONDAY + 9 * DAY
    )
    lesson(photo, "theory", MONDAY + 9 * DAY, (20, 22), pool, laia)
    trip = an_open_outing(
        manager, title="Sortida a Tossa", starts_on=MONDAY + 5 * DAY, ends_on=MONDAY + 5 * DAY
    )
    for n in range(3):
        enrolled(water, f"Alumna{n}")
    login_admin(page, live_server.url, manager.login)
    month = f"{live_server.url}{reverse('administration:activity_calendar_month')}?data=2027-06-14"
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(month)
    cards, dialog = page.locator(".cartelera .horario-acte"), page.get_by_role("dialog")
    review("mes")
    page.set_viewport_size({"width": 1280, "height": 900})
    settle(page)
    assert all(
        cards.nth(i).evaluate("c => c.scrollWidth <= c.clientWidth") for i in range(cards.count())
    )

    # Arrossegar: el dia ja triat i què passarà. Fins que no es confirma, res no canvia.
    cards.filter(has_text="Open Water").drag_to(page.locator('[data-dia="2027-06-16"]'))
    expect(dialog.get_by_role("heading", name="Si passa a dimecres 16/06")).to_be_visible()
    expect(dialog.get_by_text("S'avisarà 3 persones inscrites.")).to_be_visible()
    expect(dialog.get_by_text("Instructor: Laia Prova, alhora a")).to_be_visible()
    review("moure-xocs")
    dialog.get_by_label("Nova data").fill("2027-06-17")
    dialog.get_by_role("button", name="Mira què passarà").click()
    expect(dialog.get_by_text("Cap xoc.")).to_be_visible()
    dialog.get_by_label("Motiu").fill("La piscina és tancada")
    dialog.get_by_role("button", name="Canvia la data").click()
    expect(page.get_by_text("Fet: «Open Water» passa al 17/06/2027.")).to_be_visible()
    expect(
        page.locator('[data-dia="2027-06-17"]').get_by_role("link", name="Open Water", exact=True)
    ).to_be_visible()

    # El mateix amb el teclat, al mòbil.
    page.set_viewport_size({"width": 390, "height": 844})
    settle(page)
    page.get_by_role("link", name=re.compile("Canvia de data.*Tossa")).press("Enter")
    dialog.get_by_label("Nova data").fill("2027-06-20")
    dialog.get_by_role("button", name="Mira què passarà").click()
    expect(dialog.get_by_text("No hi ha ningú inscrit: no s'avisa ningú.")).to_be_visible()
    dialog.get_by_role("button", name="Canvia la data").click()
    expect(page.get_by_text("Fet: «Sortida a Tossa» passa al 20/06/2027.")).to_be_visible()
    trip.refresh_from_db()
    assert trip.starts_on == MONDAY + 6 * DAY


def test_without_the_dialog_it_is_a_page(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    trip = an_open_outing(manager, title="Sortida a Tossa")
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_move", args=[trip.pk]))
    page.get_by_label("Nova data").fill("2027-06-16")
    page.get_by_role("button", name="Mira què passarà").click()
    expect(page.get_by_role("heading", name="Si passa a dimecres 16/06")).to_be_visible()
    # Mentrestant, algú la canvia: no es trepitja, i es torna a mirar.
    Activity.objects.filter(pk=trip.pk).update(ends_on=MONDAY + 2 * DAY)
    page.get_by_role("button", name="Canvia la data").click()
    expect(page.get_by_role("alert")).to_contain_text("Alguna cosa ha canviat mentrestant")
    review("moure-canviada")
    trip.refresh_from_db()
    assert trip.starts_on == MONDAY
