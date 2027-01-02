"""«Ho porto tot» (ENC-180 e; §6.49): un botó marca tots els obligatoris com a «El porto», cada un
es pot canviar i no s'envia res fins que ho fa la persona. Sense JavaScript no hi és. Només dades
inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import a_member, an_open_outing
from apps.equipment.models import EquipmentNeed
from conftest import PASSWORD

from .conftest import make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def test_all_at_once_then_one_by_one(page, live_server, transactional_db, review, browser):
    """La llista «Busseig», amb 12 obligatoris."""
    outing = an_open_outing(
        make_admin("cursos.prova", "courses_manager"), title="Sortida inventada a l'Estartit",
        busseig=True,
    )  # fmt: skip
    account = a_member("Sòcia")
    account.set_password(PASSWORD)
    account.save()
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    enrol = f"{live_server.url}{reverse('activities:member_enrol', args=[outing.pk])}"
    page.goto(enrol)
    own, checked = page.locator('input[value="own"]'), page.locator('input[value="own"]:checked')
    expect(own).to_have_count(12)
    expect(checked).to_have_count(0)
    review("abans")

    plain = browser.new_context(
        java_script_enabled=False, storage_state=page.context.storage_state()
    ).new_page()
    plain.goto(enrol)
    expect(plain.get_by_role("row", name="Jaquet")).to_be_visible()
    expect(plain.get_by_text("Ho porto tot")).to_be_hidden()
    plain.context.close()

    page.evaluate(  # qui escolti un canvi de la tria se n'assabenta, com si s'hagués clicat
        "() => { window.canvis = 0; document.addEventListener('change', () => window.canvis++); }"
    )
    page.get_by_role("button", name="Ho porto tot").click()
    expect(page.get_by_role("status").filter(has_text="12 materials")).to_be_visible()
    expect(checked).to_have_count(12)
    assert page.evaluate("window.canvis") == 12
    assert page.url == enrol and not EquipmentNeed.objects.exists()  # encara no s'ha enviat res
    expect(page.locator('input[name="opcional"]:checked')).to_have_count(0)

    jacket = page.get_by_role("row", name="Jaquet")
    jacket.get_by_text("El necessito").click()
    jacket.get_by_label("Talla: Jaquet").fill("M")
    review("un-de-canviat")
    page.get_by_role("button", name="Inscriu-me").click()
    expect(page.get_by_text("Inscripció feta.")).to_be_visible()
    assert EquipmentNeed.objects.filter(brings_own=True).count() == 11
    needed = EquipmentNeed.objects.get(brings_own=False)
    assert (needed.equipment_type.name, needed.size) == ("Jaquet", "M")

    # «Canvia el material» fa servir la mateixa peça.
    page.goto(f"{live_server.url}{reverse('equipment:needs_change', args=[needed.enrolment_id])}")
    expect(checked).to_have_count(11)
    page.get_by_role("button", name="Ho porto tot").click()
    expect(checked).to_have_count(12)
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_role("button", name="Desa els canvis")).to_have_count(0)
    assert EquipmentNeed.objects.filter(brings_own=True).count() == 12
