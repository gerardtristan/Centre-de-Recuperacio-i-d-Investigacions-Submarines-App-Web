"""«Sense responsable» al navegador (T-RP-02b; RN-RP-12, CA-RP-11): l'administrador hi veu l'estat
buit; quan un gestor de cursos, un instructor i un tresorer perden el rol, hi surten l'activitat, la
sessió i la sol·licitud d'ajut, i l'enllaç de l'activitat porta on se'n canvia el responsable.
Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import pytest
from django.conf import settings
from playwright.sync_api import expect

from apps.activities import sessions
from apps.activities.models import Session
from apps.activities.tests.conftest import instructors_in_warn_mode  # noqa: F401 (fixture)
from apps.activities.tests.helpers import a_course, a_place, moment
from apps.core import roles
from apps.core.models import Department
from apps.grants import services as grants
from apps.grants.models import GrantCall

from .conftest import login_admin, make_admin

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.usefixtures("instructors_in_warn_mode", "january_2027"),
]


def test_the_administrator_finds_orphans_and_opens_the_activity(page, live_server, texts, review):
    admin = texts
    url = f"{live_server.url}/{settings.ADMIN_URL_PATH}/sense-responsable/"
    login_admin(page, live_server.url, admin.login)
    page.goto(url)
    expect(page.get_by_role("heading", name="Cap objecte sense responsable")).to_be_visible()
    review("buida")

    manager = make_admin("cursos.prova", "courses_manager")
    instructor = make_admin("instructor.prova", "instructor")
    treasurer = make_admin("tresoreria.prova", "treasurer")
    course = a_course(admin, title="Curs d'iniciació inventat", responsible=manager.person)
    sessions.add_session(
        course,
        by=admin,
        kind=Session.Kind.SEA,
        starts_at=moment(2027, 6, 14, 9),
        ends_at=moment(2027, 6, 14, 11),
        place=a_place(admin),
        instructors=[instructor.person],
    )
    call = GrantCall.objects.create(body="Diputació Inventada", name="Medi marí", created_by=admin)
    grants.create_application(
        call,
        responsible=treasurer.person,
        department=Department.objects.get(name="General"),
        by=treasurer,
    )
    for account, code in ((manager, "courses_manager"), (instructor, "instructor")):
        roles.remove_role(account, code, by=admin, note="Plega (inventat).")
    roles.remove_role(treasurer, "treasurer", by=admin, note="Plega (inventat).")

    page.goto(url)
    expect(page.get_by_role("heading", name="3 objectes sense responsable")).to_be_visible()
    expect(page.get_by_role("cell", name="Cap instructor amb el rol")).to_be_visible()
    expect(page.get_by_role("cell", name="Cursos Prova")).to_be_visible()
    review("llista")

    page.get_by_role("link", name="Canvia el responsable: Curs d'iniciació inventat").click()
    expect(page.get_by_role("heading", name="Edita l'activitat")).to_be_visible()
    # El formulari és llarg: amb la màquina carregada, el desplegable pot trigar més de 5 s.
    expect(page.get_by_label("Persona responsable")).to_be_visible(timeout=30_000)
