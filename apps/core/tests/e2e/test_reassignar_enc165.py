"""ENC-165 (b) (§6.44): des d'un dia del calendari, canviar qui dona les sessions de qui falta. A
1280 px la taula ocupa dos terços i l'hora no es parteix. Només dades inventades."""

import datetime
import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import sessions
from apps.activities.models import Session
from apps.activities.tests.helpers import a_place, an_open_course
from apps.activities.tests.test_reassignar_enc165 import teacher

from .conftest import login_admin, make_admin
from .test_calendari_administracio_enc165 import lesson

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
MONDAY = datetime.date(2027, 6, 14)


def test_the_sessions_of_who_is_missing(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    jordi, laia, oriol = (teacher(name) for name in ("Jordi", "Laia", "Oriol"))
    pool, room = a_place(manager, prices=None), a_place(manager, prices=None)
    water = an_open_course(manager, title="Open Water", starts_on=MONDAY, ends_on=MONDAY)
    photo = an_open_course(manager, title="Fotografia submarina", starts_on=MONDAY, ends_on=MONDAY)
    first = lesson(water, "pool", MONDAY, (10, 11), pool)
    second = lesson(photo, "theory", MONDAY, (12, 14), room)
    third = lesson(water, "theory", MONDAY, (18, 20), room)
    busy = lesson(photo, "pool", MONDAY, (18, 20), pool)
    for session in (first, second, third):
        session.instructors.set([jordi])
    first.instructors.add(oriol)
    busy.instructors.set([laia, oriol])

    login_admin(page, live_server.url, manager.login)
    day = f"{reverse('administration:activity_calendar_day')}?data=2027-06-14"
    page.goto(live_server.url + day)
    page.get_by_role("link", name=re.compile("^Canvia qui la dona.*Open Water: piscina")).click()
    expect(page.get_by_role("heading", name="Qui falta?")).to_be_visible()
    review("reassignar-qui-falta")
    page.get_by_role("link", name="Jordi Prova").click()
    expect(page.get_by_text("Falta: Jordi Prova")).to_be_visible()
    expect(page.get_by_label("Qui donarà «Open Water: piscina»")).to_have_value(str(laia.pk))
    expect(page.get_by_text("Ningú lliure")).to_have_count(1)
    review("reassignar")

    page.set_viewport_size({"width": 1280, "height": 900})
    main = page.locator("main").evaluate("m => m.clientWidth")
    table = page.locator(".reasigna-agenda").evaluate("e => e.getBoundingClientRect().width")
    assert table > main * 0.55
    hour = page.locator(".reasigna-agenda tbody td:first-child .codi").first
    assert hour.evaluate("e => e.getClientRects().length") == 1  # una sola línia

    # Algú altre canvia una sessió: no es trepitja, i el que s'havia triat hi torna a ser.
    page.get_by_label("Qui donarà «Fotografia submarina: teoria»").select_option(str(oriol.pk))
    ends = Session.objects.get(pk=second.pk).ends_at - datetime.timedelta(minutes=30)
    sessions.update_session(Session.objects.get(pk=second.pk), by=manager, ends_at=ends)
    page.get_by_role("button", name="Confirma els canvis").click()
    expect(page.get_by_role("alert")).to_contain_text("«Fotografia submarina: teoria» mentrestant")
    expect(page.get_by_label("Qui donarà «Fotografia submarina: teoria»")).to_have_value(
        str(oriol.pk)
    )
    review("reassignar-canviada")
    page.get_by_role("button", name="Confirma els canvis").click()
    expect(page.get_by_text("Fet: ha canviat qui dona 2 sessions.")).to_be_visible()
    expect(page.get_by_text("Hi ha: Laia Prova, Oriol Prova")).to_have_count(2)
    review("reassignar-fet")
