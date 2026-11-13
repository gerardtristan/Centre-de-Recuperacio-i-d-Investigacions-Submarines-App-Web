"""Avaluació, reforç i certificat al navegador (T-M02-17, T-M02-18 i T-M02-19; P-M02-F): la
instructora avalua una pràctica, proposa reforç i posa apta l'alumna; el responsable confirma el
reforç i emet el certificat; l'alumna veu el seu progrés i el certificat. Tot amb el teclat.

Pantalles a 1280, 390 i 320 px, en clar i en fosc, amb l'auditoria automàtica d'accessibilitat.
No hi ha wireframe d'aquestes pantalles (T-M02-01): la revisió visual és de la T-F1-01. Només
dades inventades.
"""

import datetime

import pytest
from django.conf import settings
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import catalogue, sessions, states
from apps.activities import charges as activity_charges
from apps.activities import enrolment as enrolments
from apps.activities.models import (
    Activity,
    CourseOutcome,
    Enrolment,
    PracticeAssessment,
    ReinforcementRequest,
    Session,
)
from apps.activities.tests.helpers import a_course, an_entry, pay
from conftest import PASSWORD

from .conftest import login_admin, make_admin
from .test_accessibilitat_028 import audit, problems
from .test_activitats_m02 import press

pytestmark = pytest.mark.e2e

ADMIN = settings.ADMIN_URL_PATH


@pytest.fixture(autouse=True)
def _no_motion(page):
    page.emulate_media(reduced_motion="reduce")


def a_running_course(manager, teacher, account):
    """Un curs en marxa amb una pràctica d'avui i una alumna confirmada. Es crea amb dates
    futures, pels serveis, i després es posa a avui."""
    start = timezone.localdate() + datetime.timedelta(days=40)
    entry = an_entry(
        manager,
        name="Curs inventat de nivell 1",
        level="Nivell inventat 1",
        reinforcement_price_cents=3000,
    )
    course = a_course(
        manager,
        entry,
        title="Curs inventat amb avaluació",
        starts_on=start,
        ends_on=start,
        registration_closes_at=timezone.now() + datetime.timedelta(days=30),
    )
    first = timezone.make_aware(datetime.datetime.combine(start, datetime.time(9, 0)))
    practice = sessions.add_session(
        course,
        by=manager,
        kind=Session.Kind.POOL,
        starts_at=first,
        ends_at=first + datetime.timedelta(hours=2),
        is_practice=True,
        instructors=[teacher.person],
    )
    states.publish(course, by=manager)
    row = enrolments.enrol(course, account.person, channel=Enrolment.Channel.ACCOUNT, actor=account)
    pay(row.charge)
    activity_charges.on_charge_paid({"charge_id": row.charge_id})
    began = timezone.now() - datetime.timedelta(hours=2)
    today = timezone.localdate()
    Activity.objects.filter(pk=course.pk).update(
        starts_on=today, ends_on=today, status=Activity.Status.IN_PROGRESS
    )
    Session.objects.filter(pk=practice.pk).update(
        starts_at=began, ends_at=began + datetime.timedelta(hours=1)
    )
    return course, practice, row


def test_assessment_reinforcement_and_certificate_from_start_to_end(
    page, live_server, builder, member, review, transactional_db
):
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructora.prova", "instructor")
    account = builder.personal(member.person)
    catalogue.create_level(by=manager, name="Nivell inventat 1", rank=10)
    course, practice, row = a_running_course(manager, teacher, account)
    accessibility = {}

    # La instructora avalua la pràctica.
    login_admin(page, live_server.url, teacher.login)
    page.goto(f"{live_server.url}/{ADMIN}/activitats/{course.pk}/avaluacio/")
    expect(page.get_by_role("heading", name="Les teves pràctiques")).to_be_visible()
    review("avaluacio")
    audit(page, "avaluacio", accessibility)
    press(page, "link", "Avalua", exact=False)
    page.get_by_label("Resultat").select_option(label="Necessita reforç")
    page.get_by_label("Observació").fill("Li costa la flotabilitat (dada inventada).")
    review("full-avaluacio")
    audit(page, "full-avaluacio", accessibility)
    press(page, "button", "Desa l'avaluació")
    expect(page.get_by_text("Avaluació desada.")).to_be_visible()
    assert PracticeAssessment.objects.get().result == "needs_reinforcement"

    # Proposa una classe de reforç des de la fitxa de l'alumna.
    page.goto(f"{live_server.url}/{ADMIN}/activitats/{course.pk}/alumnes/{row.pk}/")
    expect(page.get_by_role("heading", name="Pere Prova Inventat")).to_be_visible()
    page.get_by_label("Motiu").first.fill("Reforçar la flotabilitat (dada inventada).")
    review("fitxa-alumna")
    audit(page, "fitxa-alumna", accessibility)
    press(page, "button", "Proposa el reforç")
    expect(page.get_by_text("Proposta de reforç enviada al responsable.")).to_be_visible()
    proposal = ReinforcementRequest.objects.get()
    # I, quan l'alumna està preparada, la posa apta (un codi TOTP no es pot fer servir dues
    # vegades: cada compte d'administració entra una sola vegada en aquesta prova).
    page.get_by_label("Apte", exact=True).check()
    press(page, "button", "Desa el resultat")
    expect(page.get_by_text("Resultat desat.")).to_be_visible()
    press(page, "button", "Surt")
    expect(page.get_by_label("Nom d'usuari")).to_be_visible()

    # El responsable confirma el reforç i hi posa la data.
    login_admin(page, live_server.url, manager.login)
    press(page, "link", "Propostes de reforç")
    expect(page.get_by_role("rowheader", name="Pere Prova Inventat")).to_be_visible()
    review("propostes-reforc")
    audit(page, "propostes-reforc", accessibility)
    press(page, "link", "Resol", exact=False)
    day = (timezone.localdate() + datetime.timedelta(days=7)).isoformat()
    page.get_by_label("Comença").fill(f"{day}T18:00")
    page.get_by_label("Acaba").fill(f"{day}T20:00")
    review("resol-reforc")
    audit(page, "resol-reforc", accessibility)
    press(page, "button", "Confirma el reforç")
    expect(page.get_by_text("Reforç confirmat.", exact=False)).to_be_visible()
    proposal.refresh_from_db()
    assert proposal.status == "confirmed" and proposal.charge.amount_cents == 3000

    # El mateix responsable emet el certificat.
    page.goto(f"{live_server.url}/{ADMIN}/activitats/{course.pk}/certificats/")
    expect(page.get_by_role("heading", name="Resultats i certificats")).to_be_visible()
    review("certificats")
    audit(page, "certificats", accessibility)
    press(page, "button", "Emet el certificat", exact=False)
    expect(page.get_by_text("Certificat emès:", exact=False)).to_be_visible()
    number = CourseOutcome.objects.get().certificate_number
    assert number.startswith("C-")
    press(page, "button", "Surt")
    expect(page.get_by_label("Nom d'usuari")).to_be_visible()

    # L'alumna veu el seu progrés i el certificat.
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    press(page, "button", "Entrar")
    expect(page.get_by_role("link", name="Les meves activitats")).to_be_visible()  # ja ha entrat
    page.goto(f"{live_server.url}/socis/activitats/{row.pk}/")
    expect(page.get_by_role("heading", name="El meu progrés")).to_be_visible()
    expect(page.get_by_role("heading", name="Classes de reforç")).to_be_visible()
    review("el-meu-progres")
    audit(page, "el-meu-progres", accessibility)
    press(page, "link", "Veure el certificat")
    expect(page.get_by_text(number)).to_be_visible()
    expect(page.get_by_role("button", name="Desa com a PDF")).to_be_visible()
    review("certificat")
    audit(page, "certificat", accessibility)

    assert not problems(accessibility), "; ".join(problems(accessibility))
