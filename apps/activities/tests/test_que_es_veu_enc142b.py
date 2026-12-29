"""ENC-142 (b3) (decisió 134; RN-M02-70): cada pantalla diu el nom del tipus i només ensenya el que
el tipus té. Només dades inventades."""

import html
import re

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import enrolment, public, states, traits
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import render

from .helpers import (
    BEFORE_DEADLINE,
    PUBLISHED,
    a_course,
    a_member,
    an_open_outing,
    an_outing,
    outing_type,
)

pytestmark = pytest.mark.django_db
PLACE = "Local del club (inventat)"
NOWHERE = {"place": None, "place_text": PLACE}


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def desk(manager, login_as):
    return login_as(manager, AREA_ADMIN)


def text(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return re.sub(r"\s+", " ", html.unescape(response.content.decode()))


def published(manager, kind, **fields):
    activity = an_outing(manager, outing_type=outing_type(kind), **{**NOWHERE, **fields})
    return states.publish(activity, by=manager, now=PUBLISHED)


def fair(manager, **fields):
    return published(manager, "Fira", title="Fira inventada", max_places=0, **fields)


def talk(manager, **fields):
    return published(manager, "Conferència", title="Xerrada inventada", max_places=40, **fields)


def detail(activity):
    return reverse("activities:public_detail", args=[activity.pk])


def test_the_label_is_the_name_of_the_type(manager):
    assert traits.label(a_course(manager)) == "Curs"
    assert traits.label(an_outing(manager)) == "Sortida de busseig"
    assert traits.label(an_outing(manager, outing_type=outing_type("Sèniors"))) == "Sèniors"


def test_the_public_page_of_a_fair_has_no_places_enrolment_or_price(client, manager):
    page = text(client, detail(fair(manager)))
    assert '<p class="etiqueta-seccio">Fira</p>' in page and PLACE in page
    main = page[page.index("<main") : page.index("</main>")]
    for word in ("plac", "plaça", "nscripci", "inscriu", "Preu", "€", "Gratuït", "cancel·lació"):
        assert word not in main, word


def test_the_public_page_of_a_talk_has_places_and_no_price(client, manager):
    page = text(client, detail(talk(manager)))
    main = page[page.index("<main") : page.index("</main>")]
    assert "Queden 40 de 40 places" in main and "Inscripcions fins al" in main
    assert "Preu" not in main and "€" not in main


def test_the_public_list_says_there_is_no_enrolment(client, manager):
    fair(manager)
    page = text(client, reverse("activities:public_list"))
    assert '<span class="xip">Fira</span>' in page and PLACE in page
    assert 'data-etiqueta="Places lliures">—</td>' in page
    assert 'data-etiqueta="Inscripcions">Sense inscripció</td>' in page


def test_the_website_blocks_get_no_places_or_price(manager):
    row = public.get_activity(fair(manager).pk)
    assert row.kind_label == "Fira" and row.place == PLACE and row.cancellation_text == ""
    item = render._activity(row)
    assert item["places_left"] is None and item["price"] is None
    item = render._activity(public.get_activity(talk(manager).pk))
    assert item["places_left"] == 40 and item["price"] is None


def test_the_admin_page_hides_what_the_type_has_not(desk, manager):
    page = text(desk, reverse("administration:activity_detail", args=[fair(manager).pk]))
    assert '<p class="etiqueta-seccio">Fira</p>' in page and f"<dd>{PLACE}</dd>" in page
    for name in (
        "Data límit d'inscripció", "Places", "Oberta a no socis", "Preu de soci", "Preu no soci",
        "Termini de pagament", "Cal llicència vigent", "Si algú no compleix els requisits",
    ):  # fmt: skip
        assert f"<dt>{name}</dt>" not in page, name
    for link in ("Participants", "Material típic", "Missatge als inscrits"):
        assert link not in page, link


def test_a_diving_outing_still_shows_everything(desk, manager):
    page = text(desk, reverse("administration:activity_detail", args=[an_open_outing(manager).pk]))
    assert '<p class="etiqueta-seccio">Sortida de busseig</p>' in page
    for name in ("Data límit d'inscripció", "Places", "Preu de soci", "Cal llicència vigent"):
        assert f"<dt>{name}</dt>" in page, name


def test_the_admin_list_shows_and_finds_the_written_place(desk, manager):
    fair(manager)
    an_open_outing(manager, title="Sortida que no hi té res a veure")
    url = reverse("administration:activities")
    page = text(desk, f"{url}?q=local+del+club")
    assert "Fira inventada" in page and "Sortida que no hi" not in page
    assert f'data-etiqueta="Lloc">{PLACE}</td>' in page
    assert 'data-etiqueta="Places">—</td>' in page
    names = text(desk, f"{url}?ordre=lloc")
    assert names.index("Sortida que no hi") > 0 and names.index("Fira inventada") > 0


def test_a_member_sees_the_written_place_in_my_activities(manager, login_as):
    account = a_member()
    enrolment.enrol(
        talk(manager), account.person, channel="desk", actor=manager, now=BEFORE_DEADLINE
    )
    assert f"<dd>{PLACE}</dd>" in text(
        login_as(account, AREA_PERSONAL), reverse("activities:my_activities")
    )
