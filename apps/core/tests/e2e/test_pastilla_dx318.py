"""T-DX-318 (revisió del 18/12/2026): a la taula del llistat d'activitats la pastilla «Tancada a
inscripcions» cap en una línia a partir de 1024 px. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import catalogue, services
from apps.activities.models import Activity, OutingType

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_closed_pill_fits_on_one_line_in_the_list(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    place = catalogue.create_place(by=manager, name="Cala inventada")
    catalogue.change_place_price(
        place, by=manager, price_member_cents=4500, price_non_member_cents=6000,
        valid_from=timezone.localdate(), note="Preu inicial inventat.",
    )  # fmt: skip
    activity = services.create_outing(
        by=manager, outing_type=OutingType.objects.get(name="Sortida de busseig"), place=place,
        title="Immersió tancada a inscripcions (inventada)", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=5000, price_non_member_cents=6000,
        price_override_note="Barca més cara (inventat).",
    )  # fmt: skip
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.REGISTRATION_CLOSED)
    page.set_viewport_size({"width": 1280, "height": 900})
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activities')}")
    pill = page.get_by_role("table").locator(".estat", has_text="Tancada a inscripcions")
    expect(pill).to_be_visible()
    assert pill.bounding_box()["height"] < 32  # una línia (dues en feien 44)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    review("pastilla-una-linia")
