"""T-DX-320 (revisió del 18/12/2026): a 390 px cap casella, resum ni enllaç del camí no fa menys de
24 px (WCAG 2.5.8). Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import catalogue, services
from apps.activities.models import OutingType

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

MIN = 24
SMALL = (
    "([sel, min]) => [...document.querySelectorAll(sel)]"
    ".filter(e => e.getClientRects().length)"
    ".map(e => { const b = e.getBoundingClientRect(); "
    "return [Math.round(b.width), Math.round(b.height)]; })"
    ".filter(([w, h]) => w < min || h < min)"
)


def _small(page, selector):
    return page.evaluate(SMALL, [selector, MIN])


def test_the_breadcrumb_checkboxes_and_summary_reach_24_px(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    place = catalogue.create_place(by=manager, name="Cala inventada")
    catalogue.change_place_price(
        place, by=manager, price_member_cents=4500, price_non_member_cents=6000,
        valid_from=timezone.localdate(), note="Preu inicial inventat.",
    )  # fmt: skip
    activity = services.create_outing(
        by=manager, outing_type=OutingType.objects.get(name="Sortida de busseig"), place=place,
        title="Sortida inventada a la cala", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=5000, price_non_member_cents=6000,
        price_override_note="Barca més cara (inventat).",
    )  # fmt: skip
    page.set_viewport_size({"width": 390, "height": 900})
    login_admin(page, live_server.url, manager.login)

    key = "activities.default_requirements_mode"
    detail = reverse("administration:setting_detail", args=["activities", key])
    page.goto(f"{live_server.url}{detail}")
    expect(page.locator(".etiqueta-seccio a")).to_be_visible()
    assert not _small(page, ".etiqueta-seccio a")
    review("cami-24px")

    page.goto(f"{live_server.url}{reverse('administration:activity_outing_add')}")
    page.get_by_label("Tipus d'activitat").select_option(label="Sortida de busseig")
    expect(page.get_by_label("Títol")).to_be_visible()
    assert page.locator("input[type=checkbox]").count() >= 1
    assert not _small(page, "input[type=checkbox]:not(.visualment-amagat)")
    review("caselles-24px")

    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[activity.pk])}")
    assert page.locator("summary").count() >= 1
    assert not _small(page, "summary")
    review("resum-24px")
