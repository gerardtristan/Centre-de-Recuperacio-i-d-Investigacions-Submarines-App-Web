"""Un curs sense instructor no es publica (R18-04; P-1101; RN-M02-62): la fitxa del curs en
esborrany ho diu i porta a assignar-lo des de la sessió. Pantalles a 1280, 390 i 320 px (clar i
fosc). Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import sessions
from apps.activities.models import Session
from apps.activities.tests.helpers import a_course, a_place, moment

from .conftest import login_admin, make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_a_course_without_sessions_is_not_published(page, live_server, transactional_db, review):
    """P-1116 B (decisió 131; RN-M02-62): es desa com a esborrany i la fitxa diu què falta."""
    manager = make_admin("cursos.prova", "courses_manager")
    course = a_course(manager, title="Curs inventat sense sessions")
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[course.pk])}")
    notice = page.get_by_text("Aquest curs no es pot publicar: encara no té cap sessió.")
    expect(notice).to_be_visible()
    review("curs-sense-sessions")
    page.get_by_role("button", name="Publica").click()
    expect(page.get_by_text("No es pot publicar el curs: encara no té cap sessió.")).to_be_visible()
    expect(page.get_by_role("button", name="Publica")).to_be_visible()  # continua en esborrany


def test_a_course_without_instructor_is_not_published_until_one_is_added(
    page, live_server, transactional_db, review, monkeypatch
):
    # L'instructor inventat no és soci amb llicència: amb el mode «avís» (VC-46) es pot assignar.
    monkeypatch.setattr(sessions, "_check_requirements", lambda people, starts_at: None)
    manager = make_admin("cursos.prova", "courses_manager")
    make_admin("instructor.prova", "instructor")
    course = a_course(manager, title="Curs inventat sense instructor")
    session = sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=moment(2027, 6, 14, 9),
        ends_at=moment(2027, 6, 14, 11),
        place=a_place(manager),
    )
    login_admin(page, live_server.url, manager.login)

    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[course.pk])}")
    expect(page.get_by_text("Aquest curs no es pot publicar")).to_be_visible()
    review("curs-sense-instructor")

    page.get_by_role("button", name="Publica").click()
    refusal = "No es pot publicar el curs: hi ha sessions sense instructor."
    expect(page.get_by_text(refusal)).to_be_visible()
    expect(page.get_by_role("button", name="Publica")).to_be_visible()  # continua en esborrany

    page.get_by_role("link", name="Afegeix un instructor").click()
    form = page.locator(f"#sessio-{session.pk}")  # la sessió de l'enllaç, no «Afegeix una sessió»
    form.get_by_label("Instructor Prova").check()
    form.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("Aquest curs no es pot publicar")).to_have_count(0)
    review("curs-amb-instructor")

    page.get_by_role("button", name="Publica").click()
    expect(page.get_by_text("Estat desat.")).to_be_visible()
    expect(page.get_by_role("button", name="Tanca les inscripcions")).to_be_visible()
