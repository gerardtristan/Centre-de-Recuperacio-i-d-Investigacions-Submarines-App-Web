"""Reenviar un enllaç de pagament al navegador (ENC-032; B7): el tresorer hi arriba des de
«Pagaments», reenvia l'enllaç d'una convidada i un segon clic no envia res més. Pantalles a 1280,
390 i 320 px. Dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core import guest_links
from apps.core.models import OutgoingEmail, Person
from apps.payments.tests.test_guest_payment import EMAIL, SYSTEM, guest_charge

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_treasurer_resends_a_payment_link(page, live_server, transactional_db, review):
    person = Person.objects.create(
        first_name="Mar", last_name="Convidada", contact_email=EMAIL, origin="web"
    )
    charge = guest_charge(lambda *names, **data: person)
    guest_links.create(person, charge, by=SYSTEM)
    make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, "tresoreria.prova")

    page.goto(live_server.url + reverse("administration:payments_list"))
    review("pagaments-amb-reenvia")
    page.get_by_role("link", name="Reenvia un enllaç de pagament").click()
    row = page.get_by_role("row", name="Curs Open Water (inventat)")
    expect(row).to_contain_text("Enllaç per a qui no té compte")
    expect(row).to_contain_text("Mar Convidada")
    expect(page.locator("main")).not_to_contain_text(EMAIL)
    review("reenvia-enllac")
    page.get_by_role("button", name="Reenvia · Curs Open Water").click()
    expect(page.get_by_text("Enllaç reenviat al correu de contacte.")).to_be_visible()
    review("reenvia-enllac-fet")
    page.get_by_role("button", name="Reenvia · Curs Open Water").click()
    expect(page.get_by_text("Ja s'ha reenviat fa un moment: no cal repetir-ho.")).to_be_visible()
    assert OutgoingEmail.objects.filter(template=guest_links.EMAIL_TEMPLATE).count() == 2
