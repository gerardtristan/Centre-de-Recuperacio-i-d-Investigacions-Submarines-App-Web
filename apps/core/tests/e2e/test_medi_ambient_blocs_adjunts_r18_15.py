"""Sortida de medi ambient al navegador (R18-15; P-1111, RN-M02-68): la responsable omple els tres
blocs (residus, espècies observades, observacions). La taula agregada, a
`test_medi_ambient_pestanyes_enc147.py`; el fil, a `test_comentaris_enc146.py`.
Pantalles a 1280, 390 i 320 px
(clar i fosc), sense desplaçar-se de costat. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import Activity, EnvironmentalSubtype, OutingType
from apps.activities.tests.helpers import a_project, an_outing

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def _outing(manager, title, project, year, month):
    outing = an_outing(
        manager, title=title, project=project,
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(
        status=Activity.Status.DONE, starts_on=datetime.date(year, month, 10)
    )
    return outing


def test_the_manager_fills_the_three_blocks(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = _outing(manager, "Neteja inventada del port", a_project(), 2027, 6)

    login_admin(page, live_server.url, manager.login)
    page.goto(
        f"{live_server.url}{reverse('administration:activity_environment', args=[outing.pk])}"
    )
    for title in ("Residus", "Espècies observades", "Observacions"):
        expect(page.get_by_role("heading", name=title, level=3, exact=True)).to_be_visible()
    expect(page.get_by_text("Els quilos de residus recollits a la sortida")).to_be_visible()
    expect(page.get_by_text("Cap dada de salut.", exact=True)).to_be_visible()
    page.get_by_label("Residus recollits (kg)").fill("12,5")
    page.get_by_label("Espècies observades").fill("Nacra\nPop roquer")
    page.get_by_label("Observacions").fill("Nota inventada de la sortida.")
    review("resultats-tres-blocs")
    page.get_by_role("button", name="Desa els resultats").click()
    expect(page.get_by_text("Resultats desats.")).to_be_visible()
