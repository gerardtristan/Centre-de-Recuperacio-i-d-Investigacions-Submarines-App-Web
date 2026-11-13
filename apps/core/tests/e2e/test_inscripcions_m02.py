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

    # És només per a socis: «Inscriu-m'hi» ho diu, porta a l'entrada i després torna a la
    # inscripció.
    press(page, "link", "Inscriu-m'hi")
    expect(page.get_by_text("Aquesta activitat és només per a socis.", exact=False)).to_be_visible()
    review("inscripcio-nomes-socis")
    audit(page, "inscripcio-nomes-socis", accessibility)
    press(page, "link", "Entra amb el teu compte")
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


def test_a_guest_enrols_without_an_account_and_the_manager_enrols_someone_in_person(
    page, live_server, manager, texts, review
):
    """T-M02-14 i T-M02-34: el formulari públic del convidat, amb les dues caselles obligatòries,
    i la inscripció presencial, que busca la persona pel correu."""
    from apps.activities import guests
    from apps.core import consents

    consents.publish_text(guests.ADULT_KIND, "Text de prova: soc major d'edat.", by=texts)
    outing = an_open_outing(
        manager, title="Immersió inventada oberta a tothom", open_to_non_members=True
    )
    accessibility = {}

    page.goto(f"{live_server.url}/activitats/{outing.pk}/")
    press(page, "link", "Inscriu-m'hi")
    expect(page.get_by_role("heading", name="Inscripció sense compte")).to_be_visible()
    review("convidat")
    audit(page, "convidat", accessibility)

    # Sense les caselles no s'envia: cada error surt al seu lloc.
    page.get_by_label("Nom", exact=True).fill("Laia")
    page.get_by_label("Cognoms").fill("Convidada Inventada")
    page.get_by_label("Correu electrònic").fill("laia.convidada@example.org")
    press(page, "button", "Inscriu-m'hi")
    expect(
        page.get_by_text("Per inscriure't has de ser major d'edat.", exact=False)
    ).to_be_visible()
    review("convidat-errors")
    assert not Enrolment.objects.exists()

    page.get_by_label("Soc major d'edat").check()
    page.get_by_role("checkbox", name="He llegit i accepto", exact=False).check()
    press(page, "button", "Inscriu-m'hi")
    expect(page.get_by_text("Hem rebut la teva petició.", exact=False)).to_be_visible()
    review("convidat-enviat")
    audit(page, "convidat-enviat", accessibility)
    row = Enrolment.objects.get()
    assert (row.channel, row.status) == (Enrolment.Channel.GUEST, S.PENDING_PAYMENT)
    assert row.person.contact_email == "laia.convidada@example.org"

    # El responsable inscriu una persona nova presencialment.
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}/{ADMIN}/activitats/{outing.pk}/participants/")
    press(page, "link", "Inscriu una persona")
    expect(page.get_by_role("heading", name="Inscriu una persona")).to_be_visible()
    page.get_by_label("Correu electrònic de la persona").fill("nova.persona@example.org")
    press(page, "button", "Busca la persona")
    expect(page.get_by_text("No hi ha ningú amb aquest correu.", exact=False)).to_be_visible()
    review("presencial")
    audit(page, "presencial", accessibility)
    page.get_by_label("Nom", exact=True).fill("Nova")
    page.get_by_label("Cognoms").fill("Persona Inventada")
    page.get_by_label("Ha acceptat la política de privacitat").check()
    page.get_by_label("M'ha dit que és major d'edat").check()
    press(page, "button", "Inscriu-la")
    expect(page.get_by_role("rowheader", name="Nova Persona Inventada")).to_be_visible()
    review("participants-amb-presencial")
    assert Enrolment.objects.filter(channel=Enrolment.Channel.DESK).count() == 1

    assert not problems(accessibility), "; ".join(problems(accessibility))


def test_a_member_cancels_and_the_treasurer_resolves_the_refund_proposal(
    page, live_server, manager, builder, member, review
):
    """T-M02-15: la sòcia cancel·la una inscripció pagada (sense escriure cap motiu), en queda
    una proposta de devolució i el tresorer la rebutja amb motiu. Cap diner es torna des d'aquí."""
    from apps.activities import charges as activity_charges
    from apps.activities.models import RefundProposal
    from apps.activities.tests.helpers import pay

    outing = an_open_outing(manager, title="Immersió inventada per cancel·lar")
    account = builder.personal(member.person)
    row = enrolment.enrol(outing, member.person, channel=Enrolment.Channel.ACCOUNT, actor=account)
    pay(row.charge)
    activity_charges.on_charge_paid({"charge_id": row.charge_id})
    treasurer = make_admin("tresoreria.prova", "treasurer")
    accessibility = {}

    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    press(page, "button", "Entrar")
    press(page, "link", "Les meves activitats")
    press(page, "link", "Detall", exact=False)
    expect(page.get_by_text("Confirmada")).to_be_visible()
    review("inscripcio-confirmada")
    press(page, "link", "Cancel·la la inscripció…")
    expect(page.get_by_role("heading", name="Cancel·la la inscripció")).to_be_visible()
    review("cancella-la-meva")
    audit(page, "cancella-la-meva", accessibility)
    assert not RefundProposal.objects.exists()
    press(page, "button", "Cancel·la la meva inscripció")
    expect(page.get_by_text("Inscripció cancel·lada.", exact=False)).to_be_visible()
    review("inscripcio-cancellada")
    proposal = RefundProposal.objects.get()
    assert proposal.amount_cents == 4500 and proposal.charge.status == "paid"
    press(page, "button", "Surt")
    expect(page.get_by_label("Correu electrònic")).to_be_visible()

    login_admin(page, live_server.url, treasurer.login)
    press(page, "link", "Propostes de devolució")
    expect(page.get_by_role("heading", name="Propostes de devolució")).to_be_visible()
    expect(page.get_by_role("rowheader", name="Pere Prova Inventat")).to_be_visible()
    review("devolucions")
    audit(page, "devolucions", accessibility)
    press(page, "link", "Obre", exact=False)
    expect(page.get_by_role("heading", name="Proposta de devolució")).to_be_visible()
    press(page, "button", "Rebutja la proposta")
    expect(page.get_by_text("Cal escriure el motiu", exact=False)).to_be_visible()
    review("devolucio")
    audit(page, "devolucio", accessibility)
    page.get_by_label("Motiu").fill("Motiu inventat de proves.")
    press(page, "button", "Rebutja la proposta")
    expect(page.get_by_text("Proposta rebutjada.", exact=False)).to_be_visible()
    review("devolucio-rebutjada")
    proposal.refresh_from_db()
    assert proposal.status == "rejected" and proposal.charge.status == "paid"

    assert not problems(accessibility), "; ".join(problems(accessibility))


def test_the_manager_messages_the_enrolled_and_opens_the_reports(
    page, live_server, manager, builder, member, review
):
    """T-M02-21 i T-M02-24: el responsable escriu als inscrits i obre l'horari per imprimir i
    l'ocupació. Cap d'aquestes pantalles ensenya correus ni dades d'altres persones."""
    from apps.activities import sessions
    from apps.core.models import OutgoingEmail

    outing = an_open_outing(manager, title="Immersió inventada amb informes", max_places=4)
    sessions.set_programme(
        outing,
        [
            {"starts_at": datetime.time(8, 0), "label": "Trobada inventada"},
            {"starts_at": datetime.time(9, 30), "label": "Immersió inventada"},
        ],
        by=manager,
    )
    account = builder.personal(member.person)
    enrolment.enrol(outing, member.person, channel=Enrolment.Channel.ACCOUNT, actor=account)
    OutgoingEmail.objects.all().delete()
    accessibility = {}

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}/{ADMIN}/activitats/{outing.pk}/participants/")
    press(page, "link", "Envia un missatge als inscrits")
    expect(page.get_by_role("heading", name="Missatge als inscrits")).to_be_visible()
    expect(page.get_by_text("El rebrà 1 persona, per correu.", exact=False)).to_be_visible()
    page.get_by_label("Missatge").fill("Porteu roba d'abric: farà vent (missatge inventat).")
    review("missatge")
    audit(page, "missatge", accessibility)
    press(page, "button", "Envia el missatge")
    expect(page.get_by_text("Missatge enviat a 1 persona.")).to_be_visible()
    review("participants-amb-informes")
    assert OutgoingEmail.objects.filter(template="missatge-activitat").count() == 1

    press(page, "link", "Horari per imprimir")
    expect(page.get_by_role("rowheader", name="08:00")).to_be_visible()
    review("horari")
    audit(page, "horari", accessibility)

    press(page, "link", "Ocupació de les activitats")
    expect(page.get_by_role("rowheader", name="Immersió inventada amb informes")).to_be_visible()
    review("ocupacio")
    audit(page, "ocupacio", accessibility)

    assert not problems(accessibility), "; ".join(problems(accessibility))
