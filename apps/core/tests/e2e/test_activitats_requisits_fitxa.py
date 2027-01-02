"""Requisits a la fitxa abans d'inscriure's, al navegador (auditoria de disseny, P0-4 i F12; P-987
A): una sòcia sense llicència obre una sortida en mode «avisa» i en veu l'avís abans del botó, sense
«Inscriu-te sense ser soci»; en mode «bloqueja», sense botó; i una activitat tancada no la deixa
entrar a la inscripció. Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import states
from apps.activities.tests.helpers import a_member, an_open_outing
from conftest import PASSWORD

from .conftest import make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_the_member_sees_what_is_missing_before_the_button(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    warn = an_open_outing(
        manager, title="Sortida amb avís inventada", licence_required=True,
        requirements_mode="warn", open_to_non_members=True,
    )  # fmt: skip
    block = an_open_outing(
        manager, title="Sortida que bloqueja inventada", licence_required=True,
        requirements_mode="block",
    )  # fmt: skip
    closed = states.close_registration(
        an_open_outing(manager, title="Sortida tancada inventada"), by=manager
    )
    account = a_member("Sòcia")
    account.set_password(PASSWORD)
    account.save()
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()

    def detail(activity):
        page.goto(f"{live_server.url}{reverse('activities:public_detail', args=[activity.pk])}")
        expect(page.get_by_role("heading", name=activity.title)).to_be_visible()

    detail(warn)
    review("requisits-fitxa-avisa")
    missing = "No consta cap llicència vigent el dia de l'activitat."
    expect(page.get_by_text(missing)).to_be_visible()
    expect(page.get_by_role("link", name="Inscriu-te com a soci")).to_be_visible()
    expect(page.get_by_role("link", name="Inscriu-te sense ser soci")).to_have_count(0)

    detail(block)
    review("requisits-fitxa-bloqueja")
    expect(page.get_by_text("no t'hi pots inscriure")).to_be_visible()
    expect(page.get_by_role("link", name="Inscriu-te com a soci")).to_have_count(0)

    page.goto(f"{live_server.url}{reverse('activities:member_enrol', args=[closed.pk])}")
    expect(page.get_by_role("heading", name="Sortida tancada inventada")).to_be_visible()
    review("requisits-fitxa-tancada")
    expect(page.get_by_role("list", name="Passos de la inscripció")).to_have_count(0)
    expect(page.get_by_text("Les inscripcions d'aquesta activitat no són obertes.")).to_be_visible()
