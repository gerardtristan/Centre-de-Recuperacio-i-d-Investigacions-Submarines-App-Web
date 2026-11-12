"""Inscripcions al navegador (T-M02-11, T-M02-12, T-M02-13 i T-M02-22; P-M02-C i P-M02-D): una
sòcia troba una sortida, entra amb el seu compte, s'hi inscriu i veu la seva inscripció; una
segona persona queda a la llista d'espera, i el responsable veu els participants i gestiona la
llista. Tot amb el teclat.

Pantalles a 1280, 390 i 320 px, en clar i en fosc, amb l'auditoria automàtica d'accessibilitat
(axe i recorregut amb el teclat). No hi ha wireframe d'aquestes pantalles (T-M02-01): la revisió
visual és de la T-F1-01. Només dades inventades.
"""

import datetime

import pytest
from django.conf import settings
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import enrolment, states
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import an_outing
from conftest import PASSWORD

from .conftest import login_admin, make_admin
from .test_accessibilitat_028 import audit, problems
from .test_activitats_m02 import press

pytestmark = pytest.mark.e2e

ADMIN = settings.ADMIN_URL_PATH
S = Enrolment.Status


@pytest.fixture(autouse=True)
def _no_motion(page):
    page.emulate_media(reduced_motion="reduce")


@pytest.fixture
def manager(transactional_db):
    return make_admin("cursos.prova", "courses_manager")


def an_open_outing(manager, **fields):
    """Oberta de debò avui: el navegador no pot fixar l'hora del servidor."""
    start = timezone.localdate() + datetime.timedelta(days=40)
    outing = an_outing(
        manager,
        starts_on=start,
        ends_on=start,
        registration_closes_at=timezone.now() + datetime.timedelta(days=30),
        **fields,
    )
    states.publish(outing, by=manager)
    return outing


def test_a_member_enrols_and_the_manager_handles_the_waiting_list(
    page, live_server, manager, builder, member, review
):
    outing = an_open_outing(
        manager, title="Immersió inventada amb una plaça", location="Port inventat", max_places=1
    )
    account = builder.personal(member.person)
    other = builder.paid_member(
        "Marta",
        "Prova Inventada",
        "marta.prova@example.org",
        builder.full,
        privacy=True,
        membership_terms=True,
    )
    other_account = builder.personal(other.person)
    accessibility = {}

    # Sense entrar: la pàgina pública diu quantes places queden i com inscriure-s'hi.
    page.goto(f"{live_server.url}/activitats/{outing.pk}/")
    expect(page.get_by_text("Places lliures")).to_be_visible()
    review("public-detall-amb-places")
    audit(page, "public-detall-amb-places", accessibility)

    # «Inscriu-m'hi» demana entrar amb el compte i, després, torna a la inscripció.
    press(page, "link", "Inscriu-m'hi")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    press(page, "button", "Entrar")
    expect(page.get_by_role("heading", name="Inscripció", exact=True)).to_be_visible()
    expect(page.get_by_text("preu de soci")).to_be_visible()
    review("inscripcio")
    audit(page, "inscripcio", accessibility)
    assert not Enrolment.objects.exists()

    press(page, "button", "Inscriu-m'hi")
    expect(page.get_by_text("Inscripció feta. Queda pendent de pagament.")).to_be_visible()
    expect(page.get_by_text("Cal pagar abans del")).to_be_visible()
    review("la-meva-inscripcio")
    audit(page, "la-meva-inscripcio", accessibility)
    mine = Enrolment.objects.get()
    assert (mine.person, mine.status) == (member.person, S.PENDING_PAYMENT)
    assert mine.charge.activity == outing

    press(page, "link", "Les meves activitats")
    expect(page.get_by_role("heading", name="Les meves activitats")).to_be_visible()
    expect(page.get_by_role("rowheader", name="Immersió inventada amb una plaça")).to_be_visible()
    review("les-meves-activitats")
    audit(page, "les-meves-activitats", accessibility)

    # Una altra sòcia arriba amb les places plenes: llista d'espera, i l'activitat continua oberta.
    waiting = enrolment.enrol(
        outing, other.person, channel=Enrolment.Channel.ACCOUNT, actor=other_account
    )
    assert waiting.status == S.WAITLISTED
    page.goto(f"{live_server.url}/activitats/{outing.pk}/")
    expect(page.get_by_text("Inscripcions obertes")).to_be_visible()
    expect(page.get_by_text("et pots apuntar a la llista d'espera")).to_be_visible()
    review("public-detall-ple")
    outing.refresh_from_db()
    assert outing.status == Activity.Status.OPEN

    press(page, "button", "Surt")
    expect(page.get_by_label("Correu electrònic")).to_be_visible()  # la sortida ha acabat

    # El responsable: participants i llista d'espera.
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}/{ADMIN}/activitats/{outing.pk}/")
    press(page, "link", "Participants i llista d'espera")
    expect(page.get_by_role("heading", name="Participants", exact=True)).to_be_visible()
    expect(page.get_by_role("rowheader", name="Pere Prova Inventat")).to_be_visible()
    expect(page.get_by_role("rowheader", name="Marta Prova Inventada")).to_be_visible()
    review("participants")
    audit(page, "participants", accessibility)

    press(page, "link", "Gestiona", exact=False)
    expect(page.get_by_role("heading", name="Marta Prova Inventada")).to_be_visible()
    expect(page.get_by_text("Ara no hi ha cap plaça lliure per oferir.")).to_be_visible()
    # Canviar l'ordre demana un motiu: sense, l'error surt al camp i no canvia res.
    press(page, "button", "Desa la posició")
    expect(page.get_by_text("Cal escriure el motiu del canvi d'ordre.")).to_be_visible()
    review("llista-espera")
    audit(page, "llista-espera", accessibility)

    assert not problems(accessibility), "; ".join(problems(accessibility))
