"""ENC-115 al navegador (MAN-65, decisió 133; RN-M05b-04): mentre un pagament és «a revisar», cap
dels vuit llocs que oferien pagar-lo no ho fa, i tots diuen «No tornis a pagar». Quan el tresorer el
tanca com a no cobrat, el botó torna. Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.db import transaction
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import enrolment
from apps.activities.tests.helpers import an_open_outing
from apps.core import audit, charges, guest_links
from apps.core.models import Charge, Department, Person
from apps.licences.models import Licence, LicenceType
from apps.payments import reviews
from apps.payments.tests.test_under_review_enc102 import DONT_PAY
from apps.payments.tests.test_under_review_enc102 import review as to_review

from .conftest import make_admin
from .test_enllacos_convidat import EMAIL, last_token
from .test_pas_a_simpatitzant_073 import login_personal

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
SYSTEM = audit.system("proves-e2e")
NOTE = "No consta al proveïdor (inventat)."


def a_charge(person, kind, concept):
    return charges.create_charge(
        person, kind=kind, amount_cents=9000, concept=concept, origin="proves", by=SYSTEM,
        department=Department.objects.get(name=Department.GENERAL),
    )  # fmt: skip


def test_no_screen_offers_to_pay_a_charge_under_review(page, live_server, builder, review):
    member, account, change = builder.supplement_case(
        "Oriol", "Serrà Inventat", "oriol.revisat@example.org"
    )
    fee = change.supplement_fee
    outing = an_open_outing(make_admin("cursos.revisio", "courses_manager"))
    with transaction.atomic():
        row = enrolment.enrol(outing, account.person, channel="account", actor=account)
    kind = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    licence = Licence.objects.create(
        person=member.person, licence_type=kind, status="requested",
        validity_rule=kind.validity_rule, origin="club", starts_on="2027-03-15",
        expires_on="2027-12-31", price_kind="member", price_cents=9000,
        charge=a_charge(member.person, Charge.Kind.LICENCE, "Llicència federativa (inventada)"),
    )  # fmt: skip
    attempts = [to_review(charge) for charge in (fee.charge, row.charge, licence.charge)]
    places = [
        ("1-quotes", reverse("members:fees"), "Paga ara"),
        ("2-detall-quota", reverse("members:fee_detail", args=[fee.pk]), "Paga ara"),
        ("3-canvi-tipus", reverse("members:change_type"), "Paga ara"),
        ("4-activitats", reverse("activities:mine"), "Paga-la"),
        ("5-inscripcio", reverse("activities:member_enrol", args=[outing.pk]), "Paga-la"),
        ("6-llicencia", reverse("licences:mine"), "Paga-la"),
    ]
    login_personal(page, live_server.url, account)
    main, menu = page.locator("main"), page.get_by_role("navigation", name="Àrea de socis")
    for name, url, _button in places:
        page.goto(live_server.url + url)
        expect(main).to_contain_text(DONT_PAY)
        expect(page.get_by_role("link", name="Paga")).to_have_count(0)  # ni a la pàgina ni al menú
        expect(menu).to_contain_text("No tornis a pagar la quota")
        review(name)
    page.goto(live_server.url + reverse("payments:charge", args=[fee.charge_id]))
    expect(main).to_contain_text(DONT_PAY)
    expect(main).not_to_contain_text("confirmació del banc")
    review("7-pantalla-de-pagament")

    treasurer = make_admin("tresoreria.revisio", "treasurer")
    for attempt in attempts:
        reviews.close(attempt, outcome="failed", note=NOTE, by=treasurer)
    for _name, url, button in places:
        page.goto(live_server.url + url)
        expect(main.get_by_role("link", name=button).first).to_be_visible()
        expect(menu.get_by_role("link", name="Paga ara")).to_be_visible()
        expect(main).not_to_contain_text(DONT_PAY)


def test_nor_does_the_guest_page(page, live_server, texts, review):
    person = Person.objects.create(
        first_name="Mar", last_name="Convidada Inventada", origin="web", contact_email=EMAIL
    )
    charge = a_charge(person, Charge.Kind.ENROLMENT, "Curs Open Water (prova inventada)")
    guest_links.create(person, charge, by=SYSTEM)
    attempt = to_review(charge)
    page.goto(f"{live_server.url}/convidat/{last_token()}/")
    main = page.locator("main")
    expect(main).to_contain_text(DONT_PAY)
    expect(page.get_by_role("link", name="Paga ara")).to_have_count(0)
    review("8-convidat")

    treasurer = make_admin("tresoreria.revisio", "treasurer")
    reviews.close(attempt, outcome="failed", note=NOTE, by=treasurer)
    page.goto(f"{live_server.url}/convidat/{last_token()}/")  # l'enllaç nou que ha rebut
    expect(page.get_by_role("link", name="Paga ara")).to_be_visible()
