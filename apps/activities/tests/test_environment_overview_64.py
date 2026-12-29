"""Resultats ambientals de totes les sortides, per consultar (T-M02-64; P-545, decisió 115; AC14,
n'hi ha prou amb «Cons.»). Només dades inventades."""

import html

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import environment
from apps.activities.models import Activity
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_member, an_outing
from .test_environment import env_outing, manager, project  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S = Activity.Status
URL = "/gestio/medi-ambient/"


def test_the_url_is_under_the_administration():
    assert reverse("administration:environment_overview") == URL


def test_the_board_reads_all_outings_no_person(login_as, make_admin, manager, project):  # noqa: F811
    done = env_outing(manager, project, title="Neteja inventada")
    environment.record_results(done, by=manager, waste_grams=12500, species="Nacra\nPop roquer")
    pending = env_outing(manager, title="Sortida inventada sense resultats")
    env_outing(manager, status=S.DRAFT, title="Esborrany inventat")
    env_outing(manager, status=S.CANCELLED, title="Cancel·lada inventada")
    an_outing(manager, title="Immersió inventada")  # no és de medi ambient
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)

    response = board.get(URL)

    assert response.status_code == 200
    totals = response.context["totals"]
    assert (totals["kilos"], totals["with_results"], totals["total"], totals["species"]) == (
        "12,5 kg", 1, 2, 2,
    )  # fmt: skip
    rows = {row.title: row for row in response.context["listing"].page}
    assert set(rows) == {done.title, pending.title}
    page = html.unescape(response.content.decode())
    assert f'href="{reverse("administration:activity_environment", args=[done.pk])}"' in page
    assert project.name in page and "Registrats" in page and "Pendents" in page
    assert "Responsable Prova" not in page  # cap persona: ni el responsable ni qui registra
    # cap acció d'edició: els formularis només cerquen o baixen el fitxer
    main = page.split("<main", 1)[-1]
    assert main.count("<form") == 2 and 'id="llistat-form"' in main and 'class="exporta"' in main


def test_without_ac14_it_is_not_found_and_a_member_is_refused(login_as, make_admin):  # noqa: F811
    treasurer = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    assert treasurer.get(URL).status_code == 404
    assert Client().get(URL).status_code == 302  # sense sessió, a l'entrada
    personal = login_as(a_member(), AREA_PERSONAL)
    # Un soci: l'administració no és la seva àrea; va a l'entrada d'administració, sense
    # «La sessió ha caducat» (T-DX-223, F4).
    response = personal.get(URL)
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("administration:login"))
