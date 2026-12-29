"""Resultats ambientals de totes les sortides, per consultar (T-M02-64; P-545, decisió 115; AC14,
n'hi ha prou amb «Cons.»). Només dades inventades."""

import html
from unittest import mock

import pytest
from django.db import DatabaseError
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
    assert response.context["resum"] == {
        "kilos": "12,5 kg", "amb_resultats": 1, "total": 2, "especies": 2,
    }  # fmt: skip
    rows = {row["titol"]: row for row in response.context["activitats"]}
    assert set(rows) == {"Neteja inventada", "Sortida inventada sense resultats"}
    assert rows["Neteja inventada"] == {
        "titol": "Neteja inventada",
        "url": reverse("administration:activity_environment", args=[done.pk]),
        "data": done.starts_on, "tipus": "Sortida de medi ambient", "projecte": project.name,
        "kilos": "12,5 kg", "especies": 2, "registrats": True,
    }  # fmt: skip
    assert rows["Sortida inventada sense resultats"]["registrats"] is False
    assert response.context["documents"] == []
    page = html.unescape(response.content.decode())
    assert "Responsable Prova" not in page  # cap persona: ni el responsable ni qui registra
    # cap acció d'edició: l'únic formulari és el de filtres (R18-15), per GET
    assert 'method="post"' not in page.split("<main", 1)[-1].lower()
    assert pending.title in page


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


def test_only_get(login_as, make_admin):  # noqa: F811
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)
    assert board.post(URL).status_code == 405


def test_if_the_outings_fail_the_page_still_shows(login_as, make_admin):  # noqa: F811
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)
    with mock.patch.object(environment, "overview", side_effect=DatabaseError):
        response = board.get(URL)
    assert response.status_code == 200 and response.context["activitats_error"] is True
    assert "No s'han pogut carregar les activitats." in html.unescape(response.content.decode())
