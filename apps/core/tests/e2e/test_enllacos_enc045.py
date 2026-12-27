"""ENC-045: dos camins que faltaven. El responsable de cursos i sortides obre «Titulacions» des de
«Participants» (AC29; només d'un soci, P-572) i la junta obre el marge d'una activitat des de
l'«Informe per departament» (MG6 en consulta). Pantalles a 1280, 390 i 320 px. Només dades
inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import enrolment
from apps.activities.tests.helpers import BEFORE_DEADLINE, a_member, an_open_outing
from apps.margins.tests.test_reports_frozen import environmental, frozen
from apps.members.models import Member

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_courses_manager_opens_the_certifications_of_a_participant(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada amb titulacions")
    for first in ("Alumna", "Convidada"):
        account = a_member(first)
        enrolment.enrol(
            outing, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
        )
    Member.objects.filter(person__first_name="Convidada").delete()  # cap fitxa de soci
    login_admin(page, live_server.url, manager.login)

    page.goto(live_server.url + reverse("administration:activity_participants", args=[outing.pk]))
    expect(page.get_by_text("Convidada Prova")).to_be_visible()
    links = page.get_by_role("link", name=re.compile(r"^Titulacions · "))
    expect(links).to_have_count(1)
    review("participants-titulacions")
    page.get_by_role("link", name="Titulacions · Alumna Prova").click()
    expect(page.get_by_role("heading", name="Titulacions de Alumna Prova")).to_be_visible()


def test_the_board_opens_the_margin_of_an_activity_from_the_report(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer")
    manager = make_admin("cursos.prova", "courses_manager")
    activity = environmental(manager, None)
    frozen(activity, 13050, treasurer)
    login_admin(page, live_server.url, make_admin("junta.prova", "board").login)

    page.goto(f"{live_server.url}{reverse('administration:margin_report')}")
    page.get_by_label("Departament").select_option(label=activity.department.name)
    page.get_by_label("Des del").fill("2026-10-01")
    page.get_by_label("Fins al").fill("2026-10-31")
    page.get_by_role("button", name="Mostra l'informe").click()
    expect(page.get_by_role("cell", name="130,50 €").first).to_be_visible()
    review("informe-marges-amb-enllac")
    page.get_by_role("link", name=f"Marge: {activity.title}").click()
    expect(page).to_have_url(
        live_server.url + reverse("administration:activity_margin", args=[activity.pk])
    )
    expect(page.get_by_text("130,50 €").first).to_be_visible()
