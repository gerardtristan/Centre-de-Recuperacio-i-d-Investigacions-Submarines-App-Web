"""Inscripció d'un no soci al navegador. Des del web demana el compte personal (T-M02-54;
decisió 108, C.1): sense sessió, «Inscriu-te sense ser soci» porta a entrar i, en entrar, torna a
l'activitat, a la inscripció de l'àrea personal amb el preu de no soci, on escriu la data de
naixement. El responsable n'inscriu una altra en persona, per passos (ENC-144), sempre amb la
data de naixement i contra l'edat mínima (T-M02-63; P-458); aquesta persona rep la invitació, crea
el compte i hi troba la inscripció (ENC-140). Pantalles a 1280, 390 i 320 px (clar
i fosc). Només dades inventades."""

import datetime
import re

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import catalogue, services, states
from apps.activities.models import Enrolment, Place
from apps.activities.tests.helpers import POLICY_PUBLISHED, a_personal_account, own_type
from apps.core.models import LegalText, OutgoingEmail, Person
from conftest import PASSWORD, send_new_invitations

from .conftest import login_admin, make_admin
from .test_carnet_079 import login_personal

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def new_person(page, live_server, activity, first, last):
    """ENC-144: de la fitxa de l'activitat a les dades d'un no soci nou."""
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[activity.pk])}")
    page.get_by_role("link", name="Inscripció presencial").click()
    page.get_by_role("link", name="Crea un no soci").click()
    page.get_by_label("Nom", exact=True).fill(first)
    page.get_by_label("Cognoms", exact=True).fill(last)
    page.get_by_label("Dia que ha signat en paper").fill("2026-12-01")


def go_on(page, step):
    page.get_by_role("button", name="Continua").click()
    expect(page.locator(".tramite-columnes [aria-current=step]")).to_contain_text(step)


def test_a_guest_online_and_another_at_the_desk(page, live_server, transactional_db, review):
    LegalText.objects.create(
        kind="privacy", version=1, content="Política inventada.", published_at=POLICY_PUBLISHED
    )
    manager = make_admin("cursos.prova", "courses_manager")
    outing = services.create_outing(
        by=manager, outing_type=own_type(),
        title="Sortida inventada oberta", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=4500, price_non_member_cents=6000, open_to_non_members=True,
        meeting_point="Port inventat", place=catalogue.create_place(by=manager, name="Cala"),
    )  # fmt: skip
    states.publish(outing, by=manager)

    account = a_personal_account()  # una persona no sòcia amb compte personal
    account.set_password(PASSWORD)
    account.save()
    page.goto(f"{live_server.url}{reverse('activities:public_detail', args=[outing.pk])}")
    expect(
        page.get_by_text("Per inscriure't cal entrar amb el teu compte personal.")
    ).to_be_visible()
    review("inscripcio-no-soci-detall")
    page.get_by_role("link", name="Inscriu-te sense ser soci").click()
    expect(page).to_have_url(re.compile(r"/entrar/\?next="))
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    enrol = reverse("activities:member_enrol", args=[outing.pk])
    expect(page).to_have_url(f"{live_server.url}{enrol}")
    expect(page.get_by_role("heading", name="Sortida inventada oberta")).to_be_visible()
    review("inscripcio-no-soci-amb-sessio")
    page.get_by_label("Data de naixement").fill("1990-05-01")
    page.get_by_role("button", name="Inscriu-me").click()
    expect(page).to_have_url(re.compile(r"/pagaments/\d+/"))
    assert Enrolment.objects.filter(channel=Enrolment.Channel.ACCOUNT).count() == 1

    login_admin(page, live_server.url, manager.login)
    new_person(page, live_server, outing, "Pau", "Presencial Inventat")
    expect(page.get_by_text("major d'edat")).to_have_count(0)
    page.get_by_label("Correu electrònic").fill("pau@example.org")
    page.get_by_role("button", name="Continua").click()
    expect(page.get_by_text("Escriu la data de naixement.").first).to_be_visible()
    review("inscripcio-presencial-sense-data")
    page.get_by_label("Data de naixement").fill("1992-03-08")
    go_on(page, "Material")
    expect(page.get_by_text("Aquesta activitat no demana cap material.")).to_be_visible()
    go_on(page, "Opcions")
    go_on(page, "Resum")
    page.get_by_role("button", name="Confirma la inscripció").click()
    expect(page.get_by_text("Inscripció feta.")).to_be_visible()
    review("inscripcio-presencial")
    assert Enrolment.objects.filter(channel=Enrolment.Channel.DESK).count() == 1

    # Una activitat amb edat mínima: qui no hi arriba el dia que comença no s'inscriu.
    young = services.create_outing(
        by=manager, outing_type=own_type(),
        title="Sortida inventada amb edat mínima", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=4500, price_non_member_cents=6000, open_to_non_members=True,
        meeting_point="Port inventat", place=Place.objects.get(name="Cala"), min_age=18,
    )  # fmt: skip
    states.publish(young, by=manager)
    new_person(page, live_server, young, "Jana", "Jove Inventada")
    page.get_by_label("Correu electrònic").fill("jana@example.org")
    page.get_by_label("Data de naixement").fill("2009-06-15")  # fa 18 anys l'endemà
    page.get_by_role("button", name="Continua").click()
    expect(page.get_by_text("com a mínim 18 anys el dia que comença").first).to_be_visible()
    review("inscripcio-presencial-massa-jove")
    assert not Enrolment.objects.filter(activity=young).exists()

    # ENC-140 (decisió 134): en Pau ha rebut sola la invitació; en activar el compte, hi troba la
    # inscripció i el pagament pendent.
    page.context.clear_cookies()
    send_new_invitations()  # a les proves no hi ha cap procés que faci la feina de la cua
    email = OutgoingEmail.objects.get(template="invitacio-no-soci", to_address="pau@example.org")
    path = re.search(r"/compte/invitacio/\S+", email.body_text).group(0)
    page.goto(f"{live_server.url}{path}")
    page.get_by_label("Contrasenya nova").fill(PASSWORD)
    page.get_by_label("Torna-la a escriure").fill(PASSWORD)
    review("invitacio-no-soci")
    page.get_by_role("button", name="Crear el compte").click()
    expect(page.get_by_text("Compte creat")).to_be_visible()
    page.goto(f"{live_server.url}{reverse('activities:mine')}")  # demana entrar i hi torna
    page.get_by_label("Correu electrònic").fill("pau@example.org")
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_text("Sortida inventada oberta").first).to_be_visible()
    review("invitacio-no-soci-activitats")


def test_enc_025_a_child_goes_to_the_desk_with_the_representative(
    page, live_server, transactional_db, review
):
    """ENC-025 (P-1052 B, decisió 128): el web només diu que es contacti amb el club; el taulell
    l'inscriu amb el representant, i «Gestiona» en deixa corregir les dades."""
    LegalText.objects.create(
        kind="privacy", version=1, content="Política inventada.", published_at=POLICY_PUBLISHED
    )
    manager = make_admin("cursos.prova", "courses_manager")
    outing = services.create_outing(
        by=manager, outing_type=own_type(),
        title="Bateig inventat", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=4500, price_non_member_cents=6000, open_to_non_members=True,
        meeting_point="Port inventat", place=catalogue.create_place(by=manager, name="Cala"),
    )  # fmt: skip
    states.publish(outing, by=manager)
    account = a_personal_account()
    account.set_password(PASSWORD)
    account.save()
    login_personal(page, live_server.url, account)
    page.goto(f"{live_server.url}{reverse('activities:member_enrol', args=[outing.pk])}")
    page.get_by_label("Data de naixement").fill("2016-05-01")
    page.get_by_role("button", name="Inscriu-me").click()
    expect(page.get_by_text("Posa't en contacte amb el club").first).to_be_visible()
    review("menor-web")
    assert not Enrolment.objects.exists()

    page.context.clear_cookies()
    login_admin(page, live_server.url, manager.login)
    new_person(page, live_server, outing, "Nil", "Petit Inventat")
    page.get_by_label("Data de naixement").fill("2016-05-01")
    page.get_by_role("button", name="Continua").click()
    page.get_by_label("Nom i cognoms del representant").fill("Montse Representant Inventada")
    review("menor-taulell")
    page.get_by_label("Correu electrònic del representant").fill("montse@example.org")
    page.get_by_label("Telèfon del representant").fill("600000001")
    page.get_by_label("El pare, la mare o el tutor legal autoritza").check()
    for step in ("Material", "Opcions", "Resum"):
        go_on(page, step)
    page.get_by_role("button", name="Confirma la inscripció").click()
    expect(page.get_by_text("Inscripció feta.")).to_be_visible()
    row = Enrolment.objects.get()
    assert row.guardian.email == "montse@example.org"

    page.goto(
        live_server.url
        + reverse("administration:activity_participant_manage", args=[outing.pk, row.pk])
    )
    expect(page.get_by_role("heading", name="Representant")).to_be_visible()
    page.get_by_label("Telèfon del representant").fill("600000002")
    page.get_by_label("El pare, la mare o el tutor legal autoritza").check()
    review("menor-gestiona")
    page.get_by_role("button", name="Desa el representant").click()
    expect(page.get_by_text("Representant desat.")).to_be_visible()
    row.guardian.refresh_from_db()
    assert row.guardian.phone == "600000002"


def test_enc_013_the_desk_finds_an_existing_member(page, live_server, transactional_db, review):
    """ENC-013 (P-1203 = A) i ENC-144: primer es busca la persona; una sòcia que ja existeix
    s'inscriu amb el preu de soci i no se'n crea cap de nova. Pas a pas, amb el material."""
    from apps.activities.tests.helpers import a_member
    from apps.equipment.models import EquipmentNeed
    from apps.equipment.tests.helpers import default_line

    for kind in ("Jaquet", "Ampolla", "Ploms"):
        default_line(kind, outing_type=own_type())
    for kind in ("Llanterna", "Aletes"):  # ENC-148: opcionals
        default_line(kind, required=False, outing_type=own_type())
    manager = make_admin("cursos.prova", "courses_manager")
    outing = services.create_outing(
        by=manager, outing_type=own_type(),
        title="Sortida inventada per a socis", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=10, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=4500, price_non_member_cents=6000, open_to_non_members=False,
        meeting_point="Port inventat", place=catalogue.create_place(by=manager, name="Cala"),
    )  # fmt: skip
    states.publish(outing, by=manager)
    member = a_member("Martina", account=False)
    people = Person.objects.count()

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    page.get_by_role("link", name="Inscripció presencial").click()
    expect(page.get_by_role("heading", name="Qui s'inscriu?")).to_be_visible()
    expect(page.get_by_role("link", name="Crea un no soci")).to_have_count(0)  # només per a socis
    sp = page.get_by_role("group", name="Persona")
    expect(sp.locator(".selector-persones-opcio")).to_have_count(0)  # cap llista abans d'escriure
    sp.get_by_label("Nom o número de soci").fill("mart")
    option = sp.get_by_role("button", name=re.compile("Martina Prova"))
    expect(option).to_be_visible()
    review("inscripcio-persona-cerca")
    option.click()
    expect(sp.get_by_role("button", name=re.compile("^Treu"))).to_be_focused()
    review("inscripcio-pas-persona")
    go_on(page, "Material")
    for kind, choice in (("Jaquet", "need"), ("Ampolla", "need"), ("Ploms", "own")):
        label = {"need": "El necessito", "own": "El porto"}[choice]
        page.get_by_role("group", name=kind).get_by_text(label).click()
    summary = page.locator("[data-resum-tria]")  # P-1421 C: ja s'omple, encara sense talles
    expect(summary.locator("div")).to_have_text(
        ["AmpollaEl necessita", "JaquetEl necessita", "PlomsEl porta"]
    )
    page.get_by_role("button", name="Continua").click()
    error = page.get_by_text("Escriu la talla.")
    expect(error).to_be_visible()
    field = page.get_by_label("Talla: Jaquet")
    expect(field).to_have_attribute("aria-invalid", "true")
    page.set_viewport_size({"width": 390, "height": 844})
    gap = error.bounding_box()["y"] - sum(field.bounding_box()[k] for k in ("y", "height"))
    assert 0 <= gap < 16  # ENC-144: l'error va just a sota del camp que falta
    right = [sum(part.bounding_box()[k] for k in ("x", "width")) for part in (field, error)]
    assert abs(right[0] - right[1]) < 2  # i a la mateixa vora que ell, com els altres valors
    review("inscripcio-pas-material-error")
    page.get_by_label("Talla: Jaquet").fill("M")
    page.get_by_label("Litres: Ampolla").fill("12")
    page.get_by_label("Llanterna en vull").check()
    expect(summary).to_contain_text("JaquetEl necessita · talla M")
    expect(summary).to_contain_text("AmpollaEl necessita · 12 litres")
    expect(summary).to_contain_text("LlanternaEn vol")
    review("inscripcio-pas-material")
    go_on(page, "Opcions")
    review("inscripcio-pas-opcions")
    page.get_by_role("link", name="Enrere").click()  # no perd res
    expect(page.get_by_label("Talla: Jaquet")).to_have_value("M")
    go_on(page, "Opcions")
    go_on(page, "Resum")
    expect(page.get_by_text("En vol")).to_have_count(1)
    review("inscripcio-pas-resum")
    assert not Enrolment.objects.exists() and "artina" not in page.url + page.title()
    page.get_by_role("button", name="Confirma la inscripció").click()
    expect(page.get_by_text("Inscripció feta.")).to_be_visible()
    review("inscripcio-persona-feta")
    row = Enrolment.objects.get(activity=outing)
    assert row.person == member and row.price_kind == Enrolment.PriceKind.MEMBER
    assert Person.objects.count() == people and EquipmentNeed.objects.count() == 4

    # Sense triar ningú, el missatge; i si es torna a triar, que ja hi és.
    page.get_by_role("button", name="Continua").click()
    expect(page.get_by_text("Tria la persona de la llista de la cerca.")).to_be_visible()
    review("inscripcio-persona-sense-triar")
    assert Enrolment.objects.filter(activity=outing).count() == 1


def test_enc_144_a_full_activity_offers_the_waitlist(page, live_server, transactional_db, review):
    from apps.activities import guests
    from apps.activities.tests.helpers import a_member

    manager = make_admin("cursos.prova", "courses_manager")
    outing = services.create_outing(
        by=manager, outing_type=own_type(),
        title="Sortida inventada plena", starts_on=datetime.date(2027, 6, 14),
        ends_on=datetime.date(2027, 6, 14), max_places=1, responsible=manager.person,
        registration_closes_at=timezone.make_aware(datetime.datetime(2027, 6, 10, 20)),
        price_member_cents=4500, price_non_member_cents=6000, open_to_non_members=True,
        meeting_point="Port inventat", place=catalogue.create_place(by=manager, name="Cala"),
    )  # fmt: skip
    states.publish(outing, by=manager)
    guests.enrol_existing(outing, a_member("Primera", account=False).pk, by=manager)
    LegalText.objects.create(
        kind="privacy", version=1, content="Política inventada.", published_at=POLICY_PUBLISHED
    )

    login_admin(page, live_server.url, manager.login)
    new_person(page, live_server, outing, "Berta", "Nova Inventada")
    page.get_by_label("Correu electrònic").fill("berta@example.org")
    page.get_by_label("Data de naixement").fill("1992-03-08")
    review("inscripcio-pas-persona-nova")
    for step in ("Material", "Opcions", "Resum"):
        go_on(page, step)
    expect(page.get_by_text("L'activitat és plena.")).to_be_visible()
    review("inscripcio-pas-resum-plena")
    page.get_by_role("button", name="Apunta-la a la llista d'espera").click()
    expect(page.get_by_text("La persona és a la llista d'espera.")).to_be_visible()
    assert Enrolment.objects.get(person__first_name="Berta").status == "waitlisted"

    # ENC-144 (c): un no soci que ja té fitxa, però sense data de naixement (RN-M02-35).
    guest = Person.objects.create(
        first_name="Nil", last_name="Convidat Inventat", contact_email="nil@example.org",
        origin="guest",
    )  # fmt: skip
    page.wait_for_load_state()  # la cerca és d'un script: abans no respon
    page.get_by_label("Nom o número de soci").fill("convidat")
    page.get_by_role("button", name=re.compile("Nil Convidat")).click()
    page.get_by_role("button", name="Continua").click()
    expect(page.get_by_text("Escriu la data de naixement.")).to_be_visible()
    review("inscripcio-pas-persona-data")
    page.get_by_label("Data de naixement").fill("1992-03-08")
    for step in ("Material", "Opcions", "Resum"):
        go_on(page, step)
    review("inscripcio-pas-resum-data")
    page.get_by_role("button", name="Apunta-la a la llista d'espera").click()
    expect(page.get_by_text("La persona és a la llista d'espera.")).to_be_visible()
    guest.refresh_from_db()
    assert guest.birth_date == datetime.date(1992, 3, 8)
