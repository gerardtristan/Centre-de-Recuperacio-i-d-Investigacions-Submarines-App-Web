"""Pàgines públiques de les activitats al navegador (T-M02-08b): qualsevol persona veu el llistat,
filtra les sortides i obre el detall d'una, amb els enllaços per inscriure's. Pantalles a 1280,
390 i 320 px (clar i fosc). Una fira i una conferència només diuen el que tenen (ENC-142). Només
dades inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import states
from apps.activities.apps import CANCELLATION_TEXT
from apps.activities.tests.helpers import (
    PUBLISHED,
    an_open_course,
    an_open_outing,
    an_outing,
    outing_type,
)
from apps.core.models import Setting
from apps.website import newsletter

from .conftest import login_admin, make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_anyone_lists_and_opens_an_activity(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    an_open_outing(
        manager, title="Sortida pública inventada", open_to_non_members=True,
        meeting_point="Port inventat",
    )  # fmt: skip
    an_open_course(manager, title="Curs públic inventat")
    Setting.objects.filter(key=f"{CANCELLATION_TEXT}.outing").update(  # P1-5b (P-988 A)
        initial_value="Text inventat: es retorna l'import fins a 7 dies abans."
    )

    page.goto(f"{live_server.url}{reverse('activities:public_list')}")
    expect(page.get_by_role("heading", name="Cursos i sortides")).to_be_visible()
    review("activitats-public-llistat")
    page.get_by_label("Tipus").select_option(value="activity")
    page.get_by_role("button", name="Filtra").click()
    expect(page.get_by_text("Curs públic inventat")).to_have_count(0)
    page.get_by_role("link", name=re.compile("^Més informació")).click()
    expect(page.get_by_role("heading", name="Sortida pública inventada")).to_be_visible()
    expect(page.get_by_role("link", name="Inscriu-te sense ser soci")).to_be_visible()
    expect(page.get_by_text("Text inventat: es retorna l'import")).to_be_visible()
    review("activitats-public-detall")


def test_a_fair_and_a_talk_only_say_what_they_have(page, live_server, transactional_db, review):
    """ENC-142 (b3; RN-M02-70): sense inscripció ni preu, la fitxa no en parla."""
    manager = make_admin("cursos.prova", "courses_manager")
    found = {}
    for kind, places in (("Fira", 0), ("Conferència", 40)):
        found[kind] = an_outing(
            manager, outing_type=outing_type(kind), title=f"{kind} inventada", max_places=places,
            place=None, place_text="Local del club (inventat)",
            description="Activitat inventada, oberta a tothom.",
        )  # fmt: skip
        states.publish(found[kind], by=manager, now=PUBLISHED)
    page.goto(f"{live_server.url}{reverse('activities:public_list')}")
    expect(page.get_by_text("Sense inscripció")).to_be_visible()
    review("activitats-public-tipus")
    for kind, activity in found.items():
        page.goto(live_server.url + reverse("activities:public_detail", args=[activity.pk]))
        expect(page.get_by_role("heading", name=f"{kind} inventada")).to_be_visible()
        expect(page.locator("main").get_by_text("Preu")).to_have_count(0)
        with_places = 1 if kind == "Conferència" else 0
        expect(page.locator("main").get_by_text("Places", exact=True)).to_have_count(with_places)
        review(f"activitats-public-{'fira' if kind == 'Fira' else 'conferencia'}")
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_detail", args=[found["Fira"].pk]))
    expect(page.get_by_text("Data límit d'inscripció")).to_have_count(0)
    review("activitat-fitxa-fira")


def test_without_activities_it_offers_the_newsletter(page, live_server, transactional_db, review):
    """L-M02-09 (ENC-083): només amb el butlletí encès."""
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    page.goto(f"{live_server.url}{reverse('activities:public_list')}")
    expect(page.get_by_text("Ara no hi ha cap activitat oberta.")).to_be_visible()
    review("activitats-public-buit")
    page.get_by_role("link", name="Subscriu-te al butlletí per saber quan n'obrim de noves").click()
    expect(page).to_have_url(f"{live_server.url}{reverse('website:newsletter')}")
