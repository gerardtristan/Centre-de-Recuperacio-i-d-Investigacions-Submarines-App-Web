"""P1-5a de l'auditoria de disseny (P-988 A): el llistat i la fitxa públics de les activitats.
El filtre «Tipus» i la xip mostren el mateix camp, «Queden N de M places», cap «Curs · Curs» i
un sol nom accessible per al programa del dia. Només dades inventades."""

import datetime
import html
import re

import pytest
from django.urls import reverse

from apps.activities.models import Enrolment, ProgrammeBlock
from apps.activities.tests.test_attendance import enrolled
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import an_open_course, an_open_outing

pytestmark = pytest.mark.django_db
LIST = reverse("activities:public_list")


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


def text(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def detail(activity):
    return reverse("activities:public_detail", args=[activity.pk])


def test_the_filter_says_tipus_and_the_chip_shows_the_same_field(client, manager):
    an_open_outing(manager, title="Sortida inventada")  # tipus de sortida «Sortida de busseig»
    page = text(client, LIST)
    assert '<label for="filtre-tipus">Tipus</label>' in page and ">Classe<" not in page
    chips = re.findall(r'<span class="xip">([^<]*)</span>', page)
    options = re.findall(r'<option value="\w+"[^>]*>([^<]*)</option>', page)
    assert chips == ["Activitat"] and set(chips) <= set(options)
    assert "Sortida de busseig" not in chips


def test_the_list_shows_free_places_of_total(client, manager):
    outing = an_open_outing(manager, max_places=5)
    enrolled(outing, "Confirmada", Enrolment.Status.CONFIRMED)
    page = text(client, LIST)
    assert "Places lliures" in page
    assert re.search(r"data-etiqueta=\"Places lliures\">Queden 4 de 5</td>", page)


def test_a_full_activity_says_so_in_the_list(client, manager):
    outing = an_open_outing(manager, max_places=1)
    enrolled(outing, "Confirmada", Enrolment.Status.CONFIRMED)
    assert "Places exhaurides" in text(client, LIST)
    assert "<dd>Places exhaurides</dd>" in text(client, detail(outing))


def test_the_detail_shows_free_places_of_total(client, manager):
    outing = an_open_outing(manager, max_places=8)
    enrolled(outing, "Confirmada", Enrolment.Status.CONFIRMED)
    assert "<dd>Queden 7 de 8 places</dd>" in text(client, detail(outing))


def test_the_detail_never_repeats_the_type(client, manager):
    course = an_open_course(manager)  # entrada de catàleg «Curs»
    page = text(client, detail(course))
    assert "Curs · Curs" not in page and '<p class="etiqueta-seccio">Curs</p>' in page
    outing = an_open_outing(manager)
    assert '<p class="etiqueta-seccio">Activitat · Sortida de busseig</p>' in text(
        client, detail(outing)
    )


def test_the_day_programme_has_a_single_accessible_name(client, manager):
    outing = an_open_outing(manager)
    ProgrammeBlock.objects.create(
        activity=outing, order=1, starts_at=datetime.time(9), label="Briefing"
    )
    page = text(client, detail(outing))
    assert page.count("Programa del dia") == 1
    assert '<h2 id="programa-titol">' in page and 'aria-labelledby="programa-titol"' in page
