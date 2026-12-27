"""ENC-121 (c), decisió 134: l'inventari i les revisions amb el servei comú de llistats, al
navegador. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.equipment import inventory, reviews
from apps.equipment.models import EquipmentItem, EquipmentType

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


@pytest.fixture
def keeper(transactional_db):
    keeper = make_admin("material.llistats", "equipment_manager")
    today = timezone.localdate()
    for name, extra in (
        ("Jaquet", {"size": "M"}),
        ("Ampolla", {"litres": 12, "next_review_on": today - datetime.timedelta(days=3)}),
        ("Ampolla", {"litres": 15, "next_review_on": today + datetime.timedelta(days=5)}),
    ):
        item = inventory.create_item(
            equipment_type=EquipmentType.objects.get(name=name), by=keeper, **extra
        )
        reviews.schedule_review(item, kind="visual_inspection", due_on=today, by=keeper)
    return keeper


def search(page, label, text, summary):
    page.get_by_label(label, exact=True).fill(text)
    page.get_by_role("button", name="Filtra").click()
    # Sense JavaScript, la pàgina es torna a carregar sencera.
    expect(page.locator("#llistat-resum")).to_have_text(summary, timeout=15_000)
    assert text.lower() not in page.url.lower()


def sort(page, name):
    page.locator("#llistat").get_by_role("columnheader", name=name).get_by_role("button").click()
    expect(page.locator("th[aria-sort=ascending]")).to_contain_text(name)


def test_the_inventory_and_the_reviews(page, live_server, keeper, review):
    login_admin(page, live_server.url, keeper.login)
    page.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    review("inventari")
    search(page, "Codi o tipus", "ampòlla", "2 peces")
    sort(page, "Codi")
    expect(page.locator("#llistat tbody tr").first).to_contain_text("MAT-0002")
    review("inventari-cerca")
    # L'altre formulari de la pantalla: una alta amb errors ho diu i no és cap cerca.
    page.get_by_role("button", name="Afegeix la peça").click()
    expect(page.get_by_role("heading", name="Hi ha 1 error")).to_be_visible()

    page.goto(f"{live_server.url}{reverse('administration:equipment_reviews')}?estat=vencudes")
    expect(page.get_by_label("Peces que vencen")).to_have_value("vencudes")
    search(page, "Peça o tipus", "ampolla", "1 peça que venç · 2 revisions obertes")
    assert page.url.endswith("?estat=vencudes")
    sort(page, "Peça")
    review("revisions-cerca")


def test_the_two_forms_of_the_inventory_without_javascript(page, live_server, keeper):
    login_admin(page, live_server.url, keeper.login)
    context = page.context.browser.new_context(
        java_script_enabled=False, storage_state=page.context.storage_state()
    )
    plain = context.new_page()
    plain.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    search(plain, "Codi o tipus", "jaquet", "1 peça")
    plain.get_by_label("Tipus de material").select_option(label="Jaquet")
    plain.get_by_label("Talla", exact=True).fill("L")
    plain.get_by_role("button", name="Afegeix la peça").click()
    expect(plain.get_by_text("Peça MAT-0004 afegida.")).to_be_visible(timeout=15_000)
    assert EquipmentItem.objects.count() == 4
    context.close()
