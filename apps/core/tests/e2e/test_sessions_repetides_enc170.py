"""ENC-170, part (b) (decisió 134) al navegador: sessions que es repeteixen, amb el teclat, amb dos
clics seguits i sense JavaScript. Pantalles a 1280 i 390 px. Dates i noms d'exemple."""

import datetime
import re

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Session
from apps.activities.tests.helpers import a_place, an_open_course
from apps.core import club_calendar

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


@pytest.fixture
def course(transactional_db):
    secretary = make_admin("secretaria.prova", "secretary")
    days = [(datetime.date(2027, 3, 29), "Dilluns de Pasqua")]
    club_calendar.add(days, kind="holiday", by=secretary)
    make_admin("instructora.prova", "instructor")
    manager = make_admin("cursos.prova", "courses_manager")
    a_place(manager)
    return an_open_course(manager, title="Curs d'exemple")


def ask(page, live_server, course):
    login_admin(page, live_server.url, "cursos.prova")
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[course.pk])}")
    page.get_by_role("link", name="Afegeix sessions que es repeteixen").click()
    page.get_by_label("Cada").select_option(label="Dilluns")
    page.locator("#id_first").fill("2027-03-01")
    page.get_by_label("Quantes sessions").fill("6")
    page.get_by_label("Comencen").fill("19:00")
    page.get_by_label("Acaben").fill("21:00")


def saved():
    rows = Session.objects.order_by("starts_at").values_list("starts_at", flat=True)
    return [f"{timezone.localtime(day):%d/%m %H:%M}" for day in rows]


def test_a_series_is_proposed_changed_and_saved_with_the_keyboard(
    page, live_server, course, review
):
    ask(page, live_server, course)
    review("la-regla")
    page.get_by_label("Acaben").press("Enter")
    expect(page.get_by_role("heading", name="Dates proposades, de 19:00 a 21:00")).to_be_visible()
    expect(page.get_by_text("Festiu: Dilluns de Pasqua")).to_be_visible()
    days = page.get_by_label(re.compile("^Sessió [0-9], a les 19:00$"))
    expect(days).to_have_count(6)
    expect(days.last).to_have_value("2027-04-12")
    date = days.first.bounding_box()  # cada data i el seu «Treu la sessió», a la mateixa fila
    remove = page.get_by_role("checkbox", name="Treu la sessió 1").bounding_box()
    assert remove["x"] > date["x"] + date["width"]
    assert date["y"] < remove["y"] + remove["height"] / 2 < date["y"] + date["height"]
    page.set_viewport_size({"width": 390, "height": 844})
    narrow = page.get_by_role("checkbox", name="Treu la sessió 1").bounding_box()
    assert narrow["y"] < days.first.bounding_box()["y"] + date["height"]
    page.set_viewport_size({"width": 1280, "height": 720})
    page.get_by_label("Classe").select_option(label="Piscina")
    page.get_by_role("combobox", name="Lloc").select_option(index=1)
    review("dates-proposades")

    page.get_by_role("checkbox", name="Treu la sessió 2").press("Space")
    days.last.fill("2027-03-29")  # el festiu, triat a mà
    page.get_by_role("button", name="Desa les sessions").press("Enter")
    expect(page.get_by_text("5 sessions afegides, de 19:00 a 21:00: 01/03/2027, ")).to_be_visible()
    expect(page.get_by_text("(Festiu: Dilluns de Pasqua). S'ha desat igualment.")).to_be_visible()
    assert saved() == ["01/03 19:00", "15/03 19:00", "22/03 19:00", "29/03 19:00", "05/04 19:00"]


def test_two_quick_clicks_save_one_series(page, live_server, course):
    ask(page, live_server, course)
    page.get_by_role("button", name="Proposa les dates").click()
    page.get_by_label("Classe").select_option(label="Piscina")
    page.get_by_role("combobox", name="Lloc").select_option(index=1)
    page.get_by_role("button", name="Desa les sessions").dblclick()
    expect(page.get_by_text(re.compile("6 sessions afegides|ja hi són")).first).to_be_visible()
    assert len(saved()) == 6


def test_without_javascript_it_does_the_same(browser, live_server, course):
    plain = browser.new_page(java_script_enabled=False)
    ask(plain, live_server, course)
    plain.get_by_role("button", name="Proposa les dates").click()
    expect(plain.get_by_label("Comencen")).to_have_count(0)  # la regla ja no es pot escriure
    plain.get_by_role("link", name="Canvia la regla").click()
    expect(plain.get_by_role("button", name="Desa les sessions")).to_have_count(0)
    expect(plain.get_by_label("Quantes sessions")).to_have_value("6")
    for label, value in (("Quantes sessions", "3"), ("Comencen", "18:00"), ("Acaben", "20:00")):
        plain.get_by_label(label).fill(value)
    plain.get_by_role("button", name="Proposa les dates").click()
    plain.get_by_label("Classe").select_option(label="Piscina")
    plain.get_by_role("button", name="Desa les sessions").click()  # sense lloc
    expect(plain.get_by_text("Hi ha 1 error")).to_be_visible()
    expect(plain.get_by_label("Classe")).to_have_value("pool")
    plain.get_by_role("combobox", name="Lloc").select_option(index=1)
    plain.get_by_role("button", name="Desa les sessions").click()
    expect(plain.get_by_text("3 sessions afegides, de 18:00 a 20:00: ")).to_be_visible()
    assert saved() == ["01/03 18:00", "08/03 18:00", "15/03 18:00"]
    plain.context.close()
