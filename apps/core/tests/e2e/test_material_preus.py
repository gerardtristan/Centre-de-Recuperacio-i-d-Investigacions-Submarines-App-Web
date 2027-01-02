"""«Costos i preus» del material d'una activitat al navegador (ENC-151 b): tots alhora, un a un i
l'avís quan el preu és més baix que el cost. I el preu que puja, que respon el participant, amb el
compte o amb l'enllaç de convidat. A 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.accounts.models import Account
from apps.activities.tests.helpers import an_open_course, an_outing
from apps.activities.tests.test_attendance import enrolled
from apps.core.tests.test_guest_links import last_token
from apps.equipment import assignments, inventory, prices, rental_charges
from apps.equipment.models import (
    CentreRate,
    DiveCentre,
    EquipmentAssignment,
    EquipmentType,
    UsageRate,
)

from .conftest import PASSWORD, login_admin, make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_enc_151_b_costs_and_prices_together_and_one_by_one(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresorer.prova", "treasurer", "courses_manager")
    activity, jacket = an_outing(treasurer), EquipmentType.objects.get(name="Jaquet")
    centre = DiveCentre.objects.create(name="Centre inventat")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=treasurer,
    )  # fmt: skip
    UsageRate.objects.create(
        equipment_type=jacket, cost_per_day_cents=200, valid_from=activity.starts_on
    )
    for name in ("Alumna", "Benet"):
        assignments.assign_rented(enrolled(activity, name), jacket, centre, by=treasurer)
    piece = inventory.create_item(equipment_type=jacket, by=treasurer, size="M")
    assignments.assign_club(enrolled(activity, "Carla"), piece, by=treasurer)
    login_admin(page, live_server.url, treasurer.login)

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    page.get_by_role("link", name="Costos i preus").click()
    expect(page.get_by_text("El club hi guanya 2,00")).to_be_visible()
    review("material-costos")
    row = page.get_by_role("row", name="Centre inventat")
    row.get_by_label("Preu per unitat").fill("9")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("Cal el motiu: algun import no és el predeterminat.")).to_be_visible()
    page.get_by_label("Motiu del canvi").fill("Oferta inventada")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("El club hi perd 1,00")).to_be_visible()
    review("material-costos-perdua")
    page.get_by_role("button", name="Desa igualment").click()
    expect(page.get_by_text("S'han desat els imports de 2 assignacions.")).to_be_visible()

    page.get_by_role("row", name="Centre inventat").get_by_role("link", name="Un a un").click()
    expect(page.get_by_role("heading", name="Jaquet, un a un")).to_be_visible()
    page.get_by_role("row", name="Benet").get_by_label("Cost per unitat").fill("8,50")
    page.get_by_label("Motiu del canvi").fill("Descompte inventat")
    review("material-costos-un-a-un")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("S'han desat els imports d'1 assignació.")).to_be_visible()
    expect(page.get_by_text("No tots tenen el mateix import")).to_be_visible()
    rows = EquipmentAssignment.objects.filter(origin="rented").order_by("pk")
    assert list(rows.values_list("cost_cents", "participant_price_cents")) == [
        (1000, 900), (850, 900),
    ]  # fmt: skip


@pytest.fixture
def rises(transactional_db, monkeypatch):
    """Dos jaquets de 12,00 € que pugen a 15,00 €, amb els càrrecs encesos (només aquí): una
    alumna amb compte i un convidat amb l'enllaç."""
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)
    treasurer = make_admin("tresorer.prova", "treasurer", "courses_manager")
    activity, jacket = an_outing(treasurer), EquipmentType.objects.get(name="Jaquet")
    centre = DiveCentre.objects.create(name="Centre inventat")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=treasurer,
    )  # fmt: skip
    rows = []
    for name in ("Alumna", "Convidat"):
        who = enrolled(activity, name)
        who.person.contact_email = f"{name.lower()}@example.org"
        who.person.save()
        if name == "Alumna":
            account = Account.objects.create_personal(
                who.person, who.person.contact_email, PASSWORD
            )
            Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
        rows.append(assignments.assign_rented(who, jacket, centre, by=treasurer))
    screen = prices.screen(activity, by=treasurer)
    typed = {f"preu_{line.key}": "15" for line in screen.lines} | {"motiu": "Prova"}
    assert prices.save(activity, typed, by=treasurer, token=screen.token)[0] == 2
    return rows


def test_enc_151_b_the_member_accepts_a_price_that_rises(page, live_server, rises, review):
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill("alumna@example.org")
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.wait_for_load_state()
    page.goto(f"{live_server.url}{reverse('activities:mine')}")
    expect(page.get_by_role("heading", name="El preu ha pujat: Jaquet")).to_be_visible()
    review("material-preu-puja")
    page.get_by_role("button", name="Accepto pagar 15,00").click()
    expect(page.get_by_text("Preu acceptat: 15,00")).to_be_visible()
    expect(page.get_by_role("heading", name="El preu ha pujat")).to_have_count(0)
    review("material-preu-acceptat")
    rises[0].charge.refresh_from_db()
    rises[1].charge.refresh_from_db()
    assert (rises[0].charge.amount_cents, rises[1].charge.amount_cents) == (1500, 1200)


def test_enc_151_b_the_guest_does_not_want_it(page, live_server, rises, review):
    page.goto(f"{live_server.url}{reverse('core:guest_link', args=[last_token()])}")
    expect(page.get_by_role("heading", name="El preu ha pujat: Jaquet")).to_be_visible()
    review("material-preu-convidat")
    page.get_by_role("button", name="No el vull llogar").click()
    expect(page.get_by_text("aquest material ja no és a la teva llista")).to_be_visible()
    review("material-preu-convidat-no")
    rises[1].refresh_from_db()
    assert rises[1].status == "cancelled"


def test_enc_180_c_in_a_course_the_club_material_is_included(
    page, live_server, transactional_db, review, monkeypatch
):
    """P-1371: la graella i «Costos i preus» ho diuen, i el preu no s'hi pot escriure."""
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)
    treasurer = make_admin("tresorer.prova", "treasurer", "courses_manager", "equipment_manager")
    course, jacket = an_open_course(treasurer), EquipmentType.objects.get(name="Jaquet")
    piece = inventory.create_item(equipment_type=jacket, by=treasurer, size="M")
    assignments.assign_club(enrolled(course, "Alumna"), piece, by=treasurer)
    login_admin(page, live_server.url, treasurer.login)

    url = reverse("administration:equipment_activity_assignments", args=[course.pk])
    page.goto(f"{live_server.url}{url}")
    expect(page.get_by_text("el material del club va inclòs al preu")).to_be_visible()
    review("material-curs-graella")
    page.get_by_role("link", name="Costos i preus").click()
    expect(page.get_by_text("Va inclòs al preu del curs")).to_be_visible()
    expect(page.get_by_label("Preu per unitat")).to_be_disabled()
    expect(page.get_by_label("Preu per unitat")).to_have_css("border-top-style", "dashed")
    review("material-curs-costos")
