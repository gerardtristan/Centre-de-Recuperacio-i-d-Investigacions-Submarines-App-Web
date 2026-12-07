"""T-DX-206: l'ajuda d'una casella (`_camp.html`) es llegeix com l'ajuda d'un camp: la mateixa
mida (`--t-s`) i sagnada sota el text de l'etiqueta, no sota el quadre. A «Fotos de la sortida»,
«Soc jo l'autor de la foto» (T-M02-59). Dades inventades."""

import pytest
from django.urls import reverse

from apps.activities import environment, environment_photos
from apps.activities.models import Activity, EnvironmentalSubtype, OutingType
from apps.activities.tests.helpers import an_outing
from apps.core.models import Setting

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


@pytest.mark.parametrize("width", [1280, 320])
def test_a_checkbox_help_reads_like_a_field_help(page, live_server, transactional_db, width):
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(
        manager, title="Neteja inventada del port",
        outing_type=OutingType.objects.get(name="Medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.DONE)
    environment.record_results(outing, by=manager, waste_grams=12500)
    page.set_viewport_size({"width": width, "height": 900})
    login_admin(page, live_server.url, manager.login)
    url = reverse("administration:activity_environment", args=[outing.pk])
    page.goto(f"{live_server.url}{url}")

    box = page.get_by_label("Soc jo l'autor de la foto")
    box.scroll_into_view_if_needed()
    help_id = box.get_attribute("aria-describedby")
    help_ = page.locator(f"#{help_id}")
    field_help = page.locator(".camp .ajuda").first
    size = "e => getComputedStyle(e).fontSize"
    assert help_.evaluate(size) == field_help.evaluate(size)
    text = page.locator("label.casella", has=box).locator("span").bounding_box()
    start = help_.evaluate(
        "e => e.getBoundingClientRect().x + parseFloat(getComputedStyle(e).paddingLeft)"
    )
    assert abs(start - text["x"]) < 2
    # Més a prop de la seva casella que de la següent, i els 44 px de l'etiqueta continuen clicables
    label = page.locator("label.casella", has=box).bounding_box()
    after = help_.locator("xpath=../following-sibling::div[1]//label").bounding_box()
    h = help_.bounding_box()
    assert h["y"] - (text["y"] + text["height"]) < after["y"] - (h["y"] + h["height"])
    page.mouse.click(label["x"] + label["width"] / 2, label["y"] + label["height"] - 2)
    assert box.is_checked()


def test_one_line_and_two_line_checkboxes_leave_the_same_space(page, live_server, transactional_db):
    """T-DX-207: una casella d'una línia ocupa els 44 px amb el text al mig, no a dalt; l'aire
    entre caselles és el mateix després d'una de dues línies i després d'una d'una línia."""
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(
        manager, title="Neteja inventada del port",
        outing_type=OutingType.objects.get(name="Medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.DONE)
    environment.record_results(outing, by=manager, waste_grams=12500)
    page.set_viewport_size({"width": 1280, "height": 900})
    login_admin(page, live_server.url, manager.login)
    url = reverse("administration:activity_environment", args=[outing.pk])
    page.goto(f"{live_server.url}{url}")

    def text(label):
        return page.locator("label.casella", has=page.get_by_label(label)).locator("span")

    two = text("L'autor ha donat permís").bounding_box()  # dues línies a 1280 px
    one = text("S'hi veuen persones").bounding_box()
    after = text("Tinc el consentiment").bounding_box()
    gap_after_two = one["y"] - (two["y"] + two["height"])
    gap_after_one = after["y"] - (one["y"] + one["height"])
    assert abs(gap_after_two - gap_after_one) < 2
    assert page.locator("label.casella").first.bounding_box()["height"] >= 44
