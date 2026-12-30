"""ENC-153 (RN-M01-110): la cerca global amb la vista de debò, des de la capçalera. Només amb
teclat; el text no surt ni a l'adreça ni al navegador; les obertes fa poc, amb el títol del
servidor; sense permís, no hi surten; sense JavaScript, l'administració funciona com abans."""

from datetime import date

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.core.models import Person, RolePermission
from apps.equipment.models import EquipmentItem, EquipmentType
from apps.members.models import Member, MembershipType

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

STORED = "JSON.stringify([{...localStorage}, {...sessionStorage}])"


@pytest.fixture
def member(transactional_db):
    person = Person.objects.create(first_name="Aina", last_name="Inventada", origin="in_person")
    full = MembershipType.objects.get(code="full")
    return Member.objects.create(
        person=person, type=full, member_number=42, status="active", joined_on=date(2026, 1, 10)
    )


def test_the_real_search_only_with_the_keyboard(page, live_server, member, review, page_checks):
    # la finestra anul·la la cerca d'abans a cada tecla i en marxar
    page_checks.ignore("/cerca/ (net::ERR_ABORTED)")
    login_admin(page, live_server.url, make_admin("cerca.prova", "administrator").login)
    ficha = reverse("administration:member_detail", args=[member.pk])
    page.goto(f"{live_server.url}{ficha}")
    dialog = page.get_by_role("dialog", name="Cerca-ho tot")
    box, options = dialog.get_by_role("combobox"), dialog.get_by_role("option")

    page.keyboard.press("Control+k")
    expect(options).to_have_count(1)
    expect(options.first).to_have_text("Soci 0042 · Aina Inventada")
    assert "Aina" not in page.evaluate(STORED)
    page.keyboard.type("tresoreria")
    expect(dialog.get_by_text("Pantalles i accions")).to_be_visible()
    review("cerca-de-debo")

    # (b): una persona, amb una lletra girada, i la seva fitxa
    box.fill("inevntada")
    expect(options).to_have_count(1)
    expect(options.first).to_contain_text("Soci 0042 · Aina Inventada")
    expect(options.first).to_have_attribute("href", ficha)
    review("cerca-persones")

    box.fill("moviments")
    expect(dialog.locator("mark").first).to_have_text("Moviments")
    expect(options.first).to_have_attribute("aria-selected", "true")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowUp")
    assert "moviments" not in page.url and "moviments" not in page.evaluate(STORED)
    page.keyboard.press("Enter")
    page.wait_for_url(f"**{reverse('administration:treasury_movements')}")
    page.wait_for_load_state()

    # sense permís ja no hi ha títol: la fitxa desapareix sense dir-ho
    RolePermission.objects.filter(permission_code="members.list").delete()
    page.keyboard.press("Control+k")
    expect(options).to_have_count(1)
    expect(options.first).to_have_text("Moviments")
    page.keyboard.press("Escape")

    # des d'un camp de text, sense perdre el que hi ha escrit
    page.goto(f"{live_server.url}{reverse('administration:audit_log')}")
    field = page.locator("main input[type=text], main input[type=search]").first
    field.fill("a mitges")
    page.keyboard.press("Control+k")
    expect(box).to_be_focused()
    page.keyboard.type("zirconi")
    expect(dialog.get_by_role("status")).to_contain_text("Cap resultat")
    page.keyboard.press("Escape")
    expect(field).to_be_focused()
    expect(field).to_have_value("a mitges")


def test_the_material_and_a_synonym(page, live_server, transactional_db, review, page_checks):
    """(c): «neopre» troba el tipus, la peça i, pel sinònim, la pantalla; la llista s'edita."""
    page_checks.ignore("/cerca/ (net::ERR_ABORTED)")
    kind = EquipmentType.objects.get(name="Neoprè")
    EquipmentItem.objects.create(code="PROVA-7", type=kind, size="M")
    login_admin(page, live_server.url, make_admin("cerca.sinonim", "administrator").login)
    dialog = page.get_by_role("dialog", name="Cerca-ho tot")
    box, options = dialog.get_by_role("combobox"), dialog.get_by_role("option")
    page.keyboard.press("Control+k")
    box.fill("neopre")
    expect(options.filter(has_text="PROVA-7 · Neoprè")).to_have_count(1)
    expect(options.filter(has_text="Inventari")).to_have_count(1)
    review("cerca-material-i-sinonim")

    url = reverse("administration:setting_detail", args=["core", "core.search_synonyms"])
    page.goto(f"{live_server.url}{url}")
    field = page.get_by_label("Valor nou")
    field.fill("cobrar = Pagaments\ncaixeta = No existeix")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_role("alert")).to_contain_text("Línia 2: cap pantalla del menú")
    review("cerca-ajust-sinonims-error")
    field.fill("cobrar = Pagaments\ncaixeta = Moviments")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.locator("#valor")).to_contain_text("caixeta = Moviments")
    review("cerca-ajust-sinonims")
    page.keyboard.press("Control+k")
    box.fill("caixeta")
    expect(options.first).to_contain_text("Moviments")
    page.keyboard.press("Enter")
    page.wait_for_url(f"**{reverse('administration:treasury_movements')}")


def test_without_javascript_the_administration_is_the_same(
    page, live_server, transactional_db, browser
):
    login_admin(page, live_server.url, make_admin("cerca.sensejs", "administrator").login)
    context = browser.new_context(
        java_script_enabled=False, storage_state=page.context.storage_state()
    )
    plain = context.new_page()
    plain.goto(f"{live_server.url}{reverse('administration:home')}")
    expect(plain.get_by_role("navigation").first).to_be_visible()
    expect(plain.get_by_role("button", name="Cerca-ho tot")).to_have_count(0)
    expect(plain.locator("[data-cerca]")).to_be_hidden()
    context.close()
