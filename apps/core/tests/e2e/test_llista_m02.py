"""Passar llista al navegador (T-M02-16; P-M02-E; CA-M02-16 i CA-M02-17): l'instructor entra, troba
les seves sessions, marca un alumne i, sense cobertura, la marca queda «pendent d'enviar» i
s'envia sola quan torna la connexió, sense duplicar-se. També registra una incidència.

Pantalles a 1280, 390 i 320 px, en clar i en fosc, amb l'auditoria automàtica d'accessibilitat.
No hi ha wireframe d'aquestes pantalles (T-M02-01): la revisió visual és de la T-F1-01. Només
dades inventades.
"""

import datetime

import pytest
from django.conf import settings
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import charges as activity_charges
from apps.activities import enrolment, sessions, states
from apps.activities.models import Activity, Attendance, Enrolment, Incident, Session
from apps.activities.tests.helpers import a_course, pay

from .conftest import login_admin, make_admin
from .test_accessibilitat_028 import audit, problems
from .test_activitats_m02 import press

pytestmark = pytest.mark.e2e

ADMIN = settings.ADMIN_URL_PATH


@pytest.fixture(autouse=True)
def _no_motion(page):
    page.emulate_media(reduced_motion="reduce")


def a_course_happening_today(manager, teacher, member_account):
    """Un curs obert amb una sessió d'avui i una alumna confirmada. Es crea amb dates futures,
    pels serveis, i després es posa a avui: el navegador no pot fixar l'hora del servidor."""
    start = timezone.localdate() + datetime.timedelta(days=40)
    course = a_course(
        manager,
        title="Curs inventat de busseig amb llista",
        starts_on=start,
        ends_on=start,
        registration_closes_at=timezone.now() + datetime.timedelta(days=30),
    )
    first = timezone.make_aware(datetime.datetime.combine(start, datetime.time(9, 0)))
    session = sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=first,
        ends_at=first + datetime.timedelta(hours=2),
        location="Piscina inventada",
        instructors=[teacher.person],
    )
    states.publish(course, by=manager)
    row = enrolment.enrol(
        course, member_account.person, channel=Enrolment.Channel.ACCOUNT, actor=member_account
    )
    pay(row.charge)
    activity_charges.on_charge_paid({"charge_id": row.charge_id})
    today = timezone.localdate()
    began = timezone.now() - datetime.timedelta(hours=1)
    Activity.objects.filter(pk=course.pk).update(starts_on=today, ends_on=today)
    Session.objects.filter(pk=session.pk).update(
        starts_at=began, ends_at=began + datetime.timedelta(hours=2)
    )
    return course, session, row


def test_the_instructor_takes_the_roll_even_without_coverage(
    page, context, live_server, builder, member, review, page_checks, transactional_db
):
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructora.prova", "instructor")
    account = builder.personal(member.person)
    course, session, row = a_course_happening_today(manager, teacher, account)
    accessibility = {}

    login_admin(page, live_server.url, teacher.login)
    press(page, "link", "Les meves sessions")
    expect(page.get_by_role("heading", name="Les meves sessions")).to_be_visible()
    expect(
        page.get_by_role("rowheader", name="Curs inventat de busseig amb llista")
    ).to_be_visible()
    review("les-meves-sessions")
    audit(page, "les-meves-sessions", accessibility)

    press(page, "link", "Passa llista", exact=False)
    expect(page.get_by_role("rowheader", name="Pere Prova Inventat")).to_be_visible()
    expect(page.get_by_text("Presents: 0 de 1. Sense marcar: 1.", exact=False)).to_be_visible()
    review("llista")
    audit(page, "llista", accessibility)

    # Amb cobertura: la fila es torna a pintar sola.
    press(page, "button", "Hi és", exact=False)
    expect(page.get_by_text("Presents: 1 de 1.", exact=False)).to_be_visible()
    assert Attendance.objects.get().present is True
    review("llista-marcada")

    # Sense cobertura: «Pendent d'enviar», i res no arriba al servidor.
    seen = len(page_checks.problems)
    context.set_offline(True)
    page.get_by_role("button", name="No hi és", exact=False).first.click()
    expect(page.get_by_text("Pendent d'enviar")).to_be_visible()
    review("llista-pendent-enviar")
    assert Attendance.objects.get().present is True

    # Torna la cobertura: s'envia sola, una sola vegada.
    context.set_offline(False)
    expect(page.get_by_text("Pendent d'enviar")).to_have_count(0, timeout=20_000)
    expect(page.get_by_text("Presents: 0 de 1.", exact=False)).to_be_visible()
    assert Attendance.objects.count() == 1 and Attendance.objects.get().present is False
    # Les úniques errades d'aquest tram són les de la petició que no ha pogut sortir.
    offline = page_checks.problems[seen:]
    assert offline and all(
        "ERR_INTERNET_DISCONNECTED" in problem or "htmx:" in problem for problem in offline
    ), offline
    del page_checks.problems[seen:]

    # Una incidència operativa.
    page.get_by_label("Classe d'incidència").select_option(label="Retard")
    page.get_by_label("Què ha passat").fill("Hem començat vint minuts tard (dada inventada).")
    press(page, "button", "Registra la incidència")
    expect(page.get_by_text("Incidència registrada.")).to_be_visible()
    review("llista-amb-incidencia")
    assert Incident.objects.get().session == session

    assert not problems(accessibility), "; ".join(problems(accessibility))
