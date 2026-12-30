"""Pantalles dels resultats ambientals i de la fitxa de projecte (T-M02-20b; AC14; CA-M02-21;
RN-M02-23). El servei té les seves proves a `test_environment.py`. Només dades inventades."""

import datetime
import html

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity, EnvironmentalResult
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import an_outing
from .test_environment import env_outing, manager, project  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S = Activity.Status


def results(activity):
    return reverse("administration:activity_environment", args=[activity.pk])


def text(response):
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def test_ca_m02_21_results_add_up_in_the_project(login_as, manager, project):  # noqa: F811
    outing = env_outing(manager, project, title="Neteja inventada")
    client = login_as(manager, AREA_ADMIN)
    detail = reverse("administration:activity_detail", args=[outing.pk])
    assert results(outing) in text(client.get(detail))
    data = {"kilos": "12,5", "species": "Nacra\nNacra\nPop roquer", "observations": ""}
    assert client.post(results(outing), data).status_code == 303
    result = EnvironmentalResult.objects.get()
    assert (result.waste_grams, result.species) == (12500, "Nacra\nPop roquer")
    seen = client.get(results(outing)).context["form"].version
    client.post(results(outing), {**data, "kilos": "13", "versio": seen})
    result.refresh_from_db()
    assert result.waste_grams == 13000
    page = text(client.get(reverse("administration:environmental_project", args=[project.pk])))
    assert "13 kg" in page and "Nacra, Pop roquer" in page and "Neteja inventada" in page


def test_the_board_only_reads(login_as, make_admin, manager):  # noqa: F811
    outing = env_outing(manager)
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)
    page = text(board.get(results(outing)))
    assert "Desa els resultats" not in page
    detail = reverse("administration:activity_detail", args=[outing.pk])
    assert board.get(detail).status_code == 404  # ENC-048: sense AC7, sense enllaç
    assert f'href="{detail}"' not in page
    assert board.post(results(outing), {"kilos": "1"}).status_code == 404
    assert not EnvironmentalResult.objects.exists()
    assert f'href="{detail}"' in text(login_as(manager, AREA_ADMIN).get(results(outing)))


def test_before_the_outing_is_done_nothing_is_recorded(login_as, manager):  # noqa: F811
    outing = env_outing(manager, status=S.OPEN)
    client = login_as(manager, AREA_ADMIN)
    assert "Desa els resultats" not in text(client.get(results(outing)))
    assert "ja s'ha fet" in text(client.post(results(outing), {"kilos": "1"}))
    assert not EnvironmentalResult.objects.exists()


def test_a_negative_amount_is_rejected(login_as, manager):  # noqa: F811
    outing = env_outing(manager)
    response = login_as(manager, AREA_ADMIN).post(results(outing), {"kilos": "-2"})
    assert response.status_code == 200 and not EnvironmentalResult.objects.exists()


def test_only_environmental_outings_and_only_with_ac14(login_as, make_admin, manager, project):  # noqa: F811
    client = login_as(manager, AREA_ADMIN)
    assert client.get(results(an_outing(manager))).status_code == 404
    account = make_admin(Role.Code.INSTRUCTOR)  # ni AC14 ni AC7 (amb AC7, el fil: ENC-146)
    treasurer = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    assert login_as(account, AREA_ADMIN).get(results(env_outing(manager))).status_code == 404
    project_page = reverse("administration:environmental_project", args=[project.pk])
    assert treasurer.get(project_page).status_code == 404


# --- ENC-146 (a): la pestanya «Impacte ambiental» -------------------------------------------------

CURRENT = 'aria-current="page">'


def detail(activity):
    return reverse("administration:activity_detail", args=[activity.pk])


def test_the_old_link_opens_the_tab_and_the_two_tabs_link_to_each_other(login_as, manager):  # noqa: F811
    outing = env_outing(manager)
    assert results(outing) == f"{detail(outing)}medi-ambient/"  # l'adreça d'abans (criteri 5)
    client = login_as(manager, AREA_ADMIN)
    page = text(client.get(results(outing)))
    assert f"{CURRENT}Impacte ambiental</a>" in page and f'href="{detail(outing)}">Resum' in page
    summary = text(client.get(detail(outing)))
    assert f"{CURRENT}Resum</a>" in summary
    assert f'href="{results(outing)}">Impacte ambiental' in summary


def test_the_tab_only_shows_to_who_can_open_it(login_as, make_admin, manager):  # noqa: F811
    outing = env_outing(manager)
    treasurer = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)  # AC7, sense AC14: el fil
    assert f'href="{results(outing)}">Impacte ambiental' in text(treasurer.get(detail(outing)))
    board = login_as(make_admin(Role.Code.BOARD), AREA_ADMIN)  # AC14, sense AC7
    assert ">Resum</a>" not in text(board.get(results(outing)))
    other = an_outing(manager)  # no és de medi ambient
    assert "Impacte ambiental" not in text(login_as(manager, AREA_ADMIN).get(detail(other)))


def test_without_results_the_tab_says_when_they_can_be_recorded(login_as, manager):  # noqa: F811
    outing = env_outing(manager, status=S.OPEN)
    client = login_as(manager, AREA_ADMIN)
    today = timezone.localdate()

    def says(message, **values):
        Activity.objects.filter(pk=outing.pk).update(**values)
        assert message in text(client.get(results(outing)))

    last = today + datetime.timedelta(days=9)
    # Una sortida de dos dies: compta el dia que acaba, que és quan es pot marcar com a feta.
    first = last - datetime.timedelta(days=1)
    says(f"S'hi podran posar a partir del {last:%d/%m/%Y}, quan", starts_on=first, ends_on=last)
    says("S'hi podran posar quan l'activitat es marqui com a feta.", starts_on=today, ends_on=today)
    says("L'activitat s'ha cancel·lat", status=S.CANCELLED, cancellation_reason="Mala mar")
    says("Encara no s'han registrat", status=S.DONE, cancellation_reason="")
