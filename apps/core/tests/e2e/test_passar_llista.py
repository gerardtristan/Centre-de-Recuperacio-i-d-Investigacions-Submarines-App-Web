"""Passar llista al mòbil (T-M02-16b; P-M02-E; CA-M02-17): l'instructor marca un alumne, perd la
cobertura, la marca queda «Pendent d'enviar» i s'envia sola en tornar. Pantalles a 1280, 390 i
320 px. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import certificates
from apps.activities.models import (
    Activity,
    Attendance,
    CertificationLevel,
    PracticeAssessment,
    ReinforcementRequest,
    Session,
)
from apps.activities.tests.helpers import a_course, a_licence
from apps.activities.tests.test_attendance import a_session, enrolled, opened
from apps.core.models import Person

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e


def test_the_instructor_marks_offline_and_it_is_sent_later(
    page, live_server, transactional_db, review, page_checks
):
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager))
    session = a_session(manager, activity, timezone.localdate(), teacher.person)
    enrolled(activity, "Alumna")
    login_admin(page, live_server.url, teacher.login)
    page.set_viewport_size({"width": 390, "height": 844})

    page.goto(f"{live_server.url}{reverse('administration:attendance_sessions')}")
    review("passar-llista-sessions")
    page.get_by_role("link", name="Obre la llista").click()
    expect(page.get_by_role("heading", name=activity.title)).to_be_visible()
    # El títol es veu abans que arribi passar-llista.js: si es talla la connexió llavors, el botó
    # envia el formulari normal i surt la pàgina «sense connexió» del navegador (ENC-060).
    page.wait_for_load_state()

    page_checks.ignore("ERR_INTERNET_DISCONNECTED")  # la prova talla la connexió a propòsit
    page.context.set_offline(True)
    page.get_by_role("button", name="Hi és").first.click()
    expect(page.locator("[data-estat]").get_by_text("Pendent d'enviar")).to_be_visible()
    review("passar-llista-pendent")
    page.context.set_offline(False)
    page.evaluate("window.dispatchEvent(new Event('online'))")
    expect(page.locator("[data-estat]").get_by_text("Hi és")).to_be_visible()
    review("passar-llista")
    assert Attendance.objects.get(session=session).present is True


def test_the_responsible_sees_a_licence_in_progress(page, live_server, transactional_db, review):
    """ENC-032 (LC10; RN-M06-22): el responsable de l'activitat veu «En tràmit» a la llista del dia
    i a la de participants."""
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager, responsible=manager.person))
    today = timezone.localdate()  # la llista de participants mira el dia que comença l'activitat
    Activity.objects.filter(pk=activity.pk).update(starts_on=today, ends_on=today)
    session = a_session(manager, activity, today, teacher.person)
    a_licence(enrolled(activity, "Alumna").person, today, status="paid")
    a_licence(enrolled(activity, "Alumne").person, today)
    login_admin(page, live_server.url, manager.login)

    roll = reverse("administration:attendance_roll_session", args=[activity.pk, session.pk])
    page.goto(f"{live_server.url}{roll}")
    expect(page.get_by_role("row", name="Alumna Prova")).to_contain_text("En tràmit")
    expect(page.get_by_role("row", name="Alumne Prova")).to_contain_text("Vigent")
    review("passar-llista-responsable")
    page.goto(live_server.url + reverse("administration:activity_participants", args=[activity.pk]))
    expect(page.get_by_role("columnheader", name="Llicència")).to_be_visible()
    expect(page.get_by_role("row", name="Alumna Prova")).to_contain_text("En tràmit")
    review("participants-llicencia")


def test_the_instructor_assesses_a_practice(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager))
    session = a_session(manager, activity, timezone.localdate(), teacher.person)
    Session.objects.filter(pk=session.pk).update(is_practice=True)
    enrolled(activity, "Alumna")
    login_admin(page, live_server.url, teacher.login)

    roll = reverse("administration:attendance_roll_session", args=[activity.pk, session.pk])
    page.goto(f"{live_server.url}{roll}")
    page.get_by_role("link", name="Avalua la pràctica").click()
    expect(page.get_by_role("heading", name="Alumna Prova")).to_be_visible()
    page.get_by_text("Necessita reforç").click()
    page.get_by_label("Observació").fill("Cal practicar la flotabilitat.")
    review("avaluacio-formulari")
    page.get_by_role("button", name="Desa l'avaluació").click()
    expect(page.get_by_text("Avaluació desada.")).to_be_visible()
    review("avaluacio")
    assert PracticeAssessment.objects.get().result == "needs_reinforcement"


def test_the_manager_issues_a_certificate(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager))
    a_session(manager, activity, timezone.localdate(), teacher.person)
    student = enrolled(activity, "Alumna")
    certificates.record_outcome(student, result="pass", by=teacher)
    CertificationLevel.objects.create(name="Nivell inventat", rank=99)
    login_admin(page, live_server.url, manager.login)

    page.goto(f"{live_server.url}{reverse('administration:course_outcomes', args=[activity.pk])}")
    level = page.get_by_label("Nivell que dona el curs")
    if level.count():
        level.select_option(label="Nivell inventat")
    review("resultats-curs")
    page.get_by_role("button", name="Emet el certificat").click()
    expect(page.get_by_text("Certificat emès.")).to_be_visible()
    page.get_by_role("link", name="Mostra el certificat").click()
    expect(page.get_by_role("heading", name="Certificat de curs")).to_be_visible()
    review("certificat")


def test_the_instructor_proposes_reinforcement(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager))
    session = a_session(manager, activity, timezone.localdate(), teacher.person)
    Session.objects.filter(pk=session.pk).update(is_practice=True)
    enrolled(activity, "Alumna")
    login_admin(page, live_server.url, teacher.login)

    sheet = reverse("administration:assessment_sheet", args=[activity.pk, session.pk])
    page.goto(f"{live_server.url}{sheet}")
    page.get_by_role("link", name="Proposa reforç").click()
    page.get_by_label("Nombre de classes").fill("2")
    page.get_by_label("Motiu").fill("Ha de repetir la flotabilitat.")
    review("reforc-proposta")
    page.get_by_role("button", name="Envia la proposta").click()
    expect(page.get_by_text("Proposta de reforç enviada al responsable.")).to_be_visible()
    review("reforc-llista")
    assert ReinforcementRequest.objects.get().classes == 2


def test_the_counter_follows_the_marks(page, live_server, transactional_db, page_checks):
    """El comptador «N presents de M · K sense marcar» canvia quan la marca s'ha desat, també la
    que s'envia en tornar la connexió (DISSENY hi va veure «✓ Hi és» amb «0 presents de 1»)."""
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager))
    session = a_session(manager, activity, timezone.localdate(), teacher.person)
    enrolled(activity, "Alumna")
    enrolled(activity, "Bernat")
    login_admin(page, live_server.url, teacher.login)
    page.set_viewport_size({"width": 390, "height": 844})
    roll = reverse("administration:attendance_roll_session", args=[activity.pk, session.pk])
    page.goto(f"{live_server.url}{roll}")
    counter = page.locator("[data-comptador]")
    expect(counter).to_have_text("0 presents de 2 · 2 sense marcar")
    page.get_by_role("button", name="Hi és").first.click()
    expect(counter).to_have_text("1 presents de 2 · 1 sense marcar")
    page_checks.ignore("ERR_INTERNET_DISCONNECTED")  # la prova talla la connexió a propòsit
    page.context.set_offline(True)
    page.get_by_role("button", name="No hi és").nth(1).click()
    expect(page.locator("[data-estat]").get_by_text("Pendent d'enviar")).to_be_visible()
    expect(counter).to_have_text("1 presents de 2 · 1 sense marcar")  # encara no s'ha desat
    page.context.set_offline(False)
    page.evaluate("window.dispatchEvent(new Event('online'))")
    expect(counter).to_have_text("1 presents de 2 · 0 sense marcar")


def test_a_minor_without_the_authorisation_cannot_be_marked_present(
    page, live_server, transactional_db, review, page_checks
):
    """ENC-054 (P-1053 B; RN-M02-69): «Falta l'autorització» a la llista del dia i a «Participants»,
    fins que el responsable la registra. El servidor diu per què no es pot marcar."""
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager, responsible=manager.person))
    today = timezone.localdate()
    Activity.objects.filter(pk=activity.pk).update(starts_on=today, ends_on=today)
    session = a_session(manager, activity, today, teacher.person)
    enrolled(activity, "Adulta")
    minor = enrolled(activity, "Jove")
    unpaid = enrolled(activity, "Marina", "pending_payment")
    Person.objects.filter(pk__in=[minor.person_id, unpaid.person_id]).update(
        birth_date=today.replace(today.year - 16, 1, 1)
    )
    roll = reverse("administration:attendance_roll_session", args=[activity.pk, session.pk])
    login_admin(page, live_server.url, teacher.login)
    page.goto(f"{live_server.url}{roll}")
    row = page.get_by_role("row", name="Jove Prova")
    expect(row).to_contain_text("Falta l'autorització")
    expect(row.get_by_role("button", name="Hi és", exact=True)).to_have_count(0)
    expect(page.get_by_role("link", name="Obre «Participants»")).to_have_count(0)
    review("passar-llista-menor")
    # Una pàgina oberta d'abans (o una marca feta sense connexió): el servidor la refusa i ho diu.
    page_checks.expect(400, roll)
    row.get_by_role("button", name="No hi és").evaluate("b => { b.value = '1'; }")
    row.get_by_role("button", name="No hi és").click()
    expect(row).to_contain_text("No s'ha desat")
    expect(row).to_contain_text("encara no es pot marcar com a assistent")
    assert not Attendance.objects.exists()

    page.context.clear_cookies()
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{roll}")
    pending = page.get_by_role("listitem").filter(has_text="Marina Prova")
    expect(pending).to_contain_text("Falta l'autorització")  # també qui encara no ha pagat
    review("passar-llista-menor-pendent")
    page.get_by_role("link", name="Obre «Participants»").click()
    row = page.get_by_role("row", name="Jove Prova")
    expect(row).to_contain_text("Falta l'autorització")
    review("participants-menor")
    row.get_by_role("link", name="Gestiona").click()
    review("gestiona-autoritzacio")
    page.get_by_label("El club té l'autorització").check()
    page.get_by_role("button", name="Registra l'autorització").click()
    expect(page.get_by_text("Autorització registrada.")).to_be_visible()
    expect(row).not_to_contain_text("Falta l'autorització")
    # P-1221 B: registrada per error, es desfà amb motiu; després es torna a registrar.
    row.get_by_role("link", name="Gestiona").click()
    page.get_by_label("Motiu per desfer-la").fill("Era d'una altra persona (inventat)")
    review("gestiona-desfes-autoritzacio")
    page.get_by_role("button", name="Desfés l'autorització").click()
    expect(page.get_by_text("Autorització desfeta.")).to_be_visible()
    expect(row).to_contain_text("Falta l'autorització")
    row.get_by_role("link", name="Gestiona").click()
    page.get_by_label("El club té l'autorització").check()
    page.get_by_role("button", name="Registra l'autorització").click()
    expect(row).not_to_contain_text("Falta l'autorització")
    page.goto(f"{live_server.url}{roll}")
    row = page.get_by_role("row", name="Jove Prova")
    row.get_by_role("button", name="Hi és", exact=True).click()
    expect(row.locator("[data-estat]").get_by_text("Hi és")).to_be_visible()


def test_past_sessions_without_a_roll_and_courses_with_a_proposal(
    page, live_server, transactional_db, review
):
    """ENC-029: l'instructor troba la sessió que no va apuntar i el responsable, els cursos amb una
    proposta de reforç per resoldre."""
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = opened(a_course(manager))
    past = timezone.localdate() - datetime.timedelta(days=3)
    a_session(manager, activity, past, teacher.person)
    ReinforcementRequest.objects.create(
        enrolment=enrolled(activity, "Alumna"), proposed_by=teacher, classes=1,
        reason="Repetir la flotabilitat (inventat).", status="proposed",
    )  # fmt: skip
    login_admin(page, live_server.url, teacher.login)
    page.goto(f"{live_server.url}{reverse('administration:attendance_sessions')}")
    expect(page.get_by_text("No tens cap sessió ni sortida per passar llista.")).to_be_visible()
    page.get_by_role("link", name="Sessions passades sense llista").click()
    expect(page.get_by_role("link", name="Obre la llista")).to_be_visible()
    review("passar-llista-passades")
    page.get_by_role("link", name="Obre la llista").click()
    page.get_by_role("button", name="Hi és").first.click()
    expect(page.locator("[data-estat]").get_by_text("Hi és")).to_be_visible()
    page.goto(
        f"{live_server.url}{reverse('administration:attendance_sessions')}?estat=sense-llista"
    )
    expect(page.get_by_text("No et queda cap sessió passada sense llista.")).to_be_visible()

    page.context.clear_cookies()
    login_admin(page, live_server.url, manager.login)
    entry = menu_entry(page, "Reforços")  # ENC-143: abans, un filtre de «Cursos i sortides»
    entry.click()
    expect(page.get_by_role("heading", name="Reforços")).to_be_visible()
    expect(entry).to_have_attribute("aria-current", "page")
    link = page.get_by_role("link", name=f"Classes de reforç : {activity.title}")
    expect(link).to_be_visible()
    review("activitats-reforc-per-resoldre")
    link.click()
    expect(page.get_by_text("Repetir la flotabilitat (inventat).")).to_be_visible()
    expect(entry).to_have_attribute("aria-current", "page")
    page.get_by_role("link", name="Tornar als reforços").click()
    expect(link).to_be_visible()
