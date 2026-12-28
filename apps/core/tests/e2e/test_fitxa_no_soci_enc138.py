"""ENC-138 (b) (RN-M01-109): del llistat de no socis a la fitxa, i dels participants a la fitxa amb
el responsable de l'activitat, que només hi veu el contacte i les inscripcions seves. Només dades
inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_place, outing_data
from apps.core.models import Charge, Person
from apps.payments import attempts
from apps.payments.tests.test_payments_list import SYSTEM, fee, in_progress

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


@pytest.fixture
def world(transactional_db):
    """Una alumna a un curs del responsable i a una sortida que no és seva, amb un càrrec pagat i
    un altre per pagar."""
    manager = make_admin("cursos.prova", "courses_manager")
    admin = make_admin("administracio.prova", "administrator")
    guest = Person.objects.create(
        first_name="Núria", last_name="Coll Inventada", origin="guest", phone="600000000",
        contact_email="nuria.coll@example.org", address="Carrer Inventat, 7",
        id_document_type="dni", id_document_number="00000000T",
    )  # fmt: skip
    place = a_place(admin, prices=None)
    for n, (title, who) in enumerate((("Curs inicial", manager), ("Neteja de fons", admin))):
        day = datetime.date(2027, 5, 9 + n)
        activity = Activity.objects.create(
            **outing_data(
                place, title=title, starts_on=day, ends_on=day, status="open",
                responsible=who.person,
            )
        )  # fmt: skip
        Enrolment.objects.create(
            activity=activity, person=guest, status="confirmed", channel="account",
            price_kind="non_member", price_cents=6000, created_at=timezone.now(),
        )  # fmt: skip
        charge = fee(guest, f"{title} (prova)", 6000)
        if n:
            attempts.transition(in_progress(charge), "paid", by=SYSTEM)
            Charge.objects.filter(pk=charge.pk).update(status=Charge.Status.PAID)
    return manager, guest


def test_from_the_list_to_the_file(page, live_server, world, review):
    login_admin(page, live_server.url, make_admin("tresoreria.prova", "treasurer").login)
    page.goto(f"{live_server.url}{reverse('administration:non_members')}")
    page.get_by_role("link", name="Núria Coll Inventada").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Núria Coll Inventada")
    main = page.locator("main")
    expect(main).to_contain_text("Encara no té compte")
    expect(main).not_to_contain_text("600000000")  # el tresorer no té P25
    expect(page.locator("#pagaments .seccio-resum")).to_contain_text("60,00 € pendents")
    owed = page.locator("#pendent")  # com el dibuix c2b: a la vista, sense obrir cap secció
    expect(owed).to_contain_text("60,00 € pendents")
    expect(owed).to_contain_text("Curs inicial (prova)")
    for key in ("activitats", "pagaments"):
        page.locator(f"#{key} > summary").focus()
        page.keyboard.press("Enter")
    expect(page.locator("#activitats tbody tr")).to_have_count(2)
    review("no-soci-tresoreria")
    page.get_by_role("link", name="Tornar al llistat de no socis").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("No socis")


def test_the_manager_arrives_from_the_participants(page, live_server, world, review):
    manager, guest = world
    activity = Activity.objects.get(title="Curs inicial")
    login_admin(page, live_server.url, manager.login)
    url = reverse("administration:activity_participants", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    page.get_by_role("link", name="Núria Coll Inventada").click()
    main = page.locator("main")
    expect(main).to_contain_text("600000000")
    page.locator("#activitats > summary").click()
    expect(page.locator("#activitats tbody tr")).to_have_count(1)
    expect(page.locator("#pendent")).to_have_count(0)  # sense B6, cap import
    expect(main).to_contain_text("Curs inicial")
    for hidden in ("Neteja de fons", "Pagaments", "00000000T"):
        expect(main).not_to_contain_text(hidden)
    review("no-soci-responsable")


def test_the_secretary_sends_the_account_invitation_again(page, live_server, world, review):
    """ENC-140 (b): la fitxa diu quan es va enviar l'última i la torna a enviar."""
    _manager, guest = world
    login_admin(page, live_server.url, make_admin("secretaria.prova", "secretary").login)
    url = reverse("administration:non_member_detail", args=[guest.pk])
    page.goto(f"{live_server.url}{url}")
    banner = page.locator("#sense-compte")
    expect(banner).to_contain_text("Encara no té compte.")
    banner.get_by_role("button", name="Envia la invitació del compte").focus()
    page.keyboard.press("Enter")
    expect(page.get_by_role("status")).to_contain_text("Invitació enviada")
    expect(page.locator("main")).to_contain_text("Última invitació:")
    expect(page).to_have_url(f"{live_server.url}{url}")
    expect(page.get_by_role("button", name="Torna a enviar la invitació")).to_be_visible()
    review("no-soci-invitacio")
