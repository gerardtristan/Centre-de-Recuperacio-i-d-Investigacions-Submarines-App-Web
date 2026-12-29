"""Fotos d'una sortida de medi ambient al navegador (T-M02-20; CA-M02-22; P-41 oberta, aquí amb
l'interruptor encès només per a la prova): la responsable puja una foto sense autor conegut (es desa
«C.R.I.S.», T-M02-57) i amb el permís per a la web (T-M02-58, P-845), la veu a la llista i la
retira amb motiu. Una foto pujada amb el text antic, hi registra que l'autor ha autoritzat el text
nou. L'autor de la plataforma es tria amb el selector de persones (T-M02-61, decisió 112).
Pantalles a 1280, 390 i 320 px. Dades inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import environment, environment_photos
from apps.activities.models import (
    Activity,
    EnvironmentalPhoto,
    EnvironmentalSubtype,
    OutingType,
)
from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_card_photos import JPEG
from apps.core import consents
from apps.core.models import Person, Setting
from apps.members.settings import PEOPLE_SEARCH_PER_HOUR

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def _photos_page(page, live_server, tmp_path):
    """La responsable, a la pantalla de resultats d'una sortida feta; torna la foto per pujar."""
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(
        manager, title="Neteja inventada del port",
        outing_type=OutingType.objects.get(name="Sortida de medi ambient"),
        subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
    )  # fmt: skip
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.DONE)
    environment.record_results(outing, by=manager, waste_grams=12500)
    photo = tmp_path / "foto.jpg"
    photo.write_bytes(JPEG)
    login_admin(page, live_server.url, manager.login)
    page.goto(
        f"{live_server.url}{reverse('administration:activity_environment', args=[outing.pk])}"
    )
    return photo


def test_the_manager_uploads_and_retires_a_photo(
    page, live_server, transactional_db, review, tmp_path
):
    photo = _photos_page(page, live_server, tmp_path)
    expect(page.get_by_role("heading", name="Fotos de la sortida")).to_be_visible()
    page.get_by_label("Foto (JPEG o PNG)").set_input_files(str(photo))
    # T-M02-57 (P-41, decisió 110): si no se sap l'autor, es deixa buit i es desa «C.R.I.S.».
    expect(page.get_by_text("Si no se sap, deixa-ho buit o escriu-hi «C.R.I.S.»")).to_be_visible()
    # T-M02-58 (P-845): el permís és per a la web del club, amb el nom de crèdit.
    expect(
        page.get_by_text("Si no vol que hi surti el nom, sortirà «Foto: C.R.I.S.»")
    ).to_be_visible()
    expect(page.get_by_text("Ús intern del club")).to_have_count(0)
    # T-M02-61 (P-880 B): l'autor de la plataforma és opcional; aquí no se sap.
    expect(page.get_by_role("group", name="O tria la persona a la plataforma")).to_be_visible()
    expect(page.locator("[data-sp-valor]")).to_have_value("")
    page.get_by_label(
        "L'autor ha donat permís perquè la foto es publiqui a la web del club"
    ).check()
    page.get_by_role("button", name="Desa la foto").click()
    expect(page.get_by_text("Foto desada.")).to_be_visible()
    expect(page.get_by_role("cell", name="C.R.I.S.")).to_be_visible()
    expect(page.locator(".estat-ok", has_text="Donat")).to_be_visible()
    review("fotos-medi-ambient")
    # Una foto pujada amb el text antic: falta el permís nou fins que l'autor ho autoritza.
    EnvironmentalPhoto.objects.update(web_permission_at=None)
    page.reload()
    expect(page.get_by_text("Cal tornar-ho a autoritzar")).to_be_visible()
    review("fotos-medi-ambient-text-antic")
    page.get_by_label("Confirmo que l'autor ha autoritzat el text nou").check()
    page.get_by_role("button", name="L'autor ha autoritzat el text nou").click()
    expect(page.get_by_text("Permís per a la web desat.")).to_be_visible()
    expect(page.locator(".estat-ok", has_text="Donat")).to_be_visible()
    page.get_by_label("Motiu de la retirada").fill("Foto equivocada (inventat)")
    page.get_by_role("button", name="Retira-la").click()
    expect(page.get_by_text("Foto retirada.")).to_be_visible()
    expect(page.get_by_text("Encara no hi ha cap foto.")).to_be_visible()


def test_the_manager_finds_the_author_and_the_credit_is_their_name(
    page, live_server, transactional_db, review, tmp_path
):
    """T-M02-61 (P-880 B, decisió 112): 3 lletres, una persona triada i, en desar, el crèdit."""
    Person.objects.create(first_name="Martina", last_name="Roca Inventada", origin="in_person")
    photo = _photos_page(page, live_server, tmp_path)
    sp = page.get_by_role("group", name="O tria la persona a la plataforma")
    expect(sp.get_by_role("button", name="Soc jo l'autor de la foto")).to_be_visible()
    expect(sp.locator(".selector-persones-opcio")).to_have_count(0)  # cap llista abans d'escriure
    sp.get_by_label("Nom o número de soci").fill("mart")
    option = sp.get_by_role("button", name=re.compile("Martina Roca Inventada"))
    expect(option).to_be_visible()
    # T-DX-209: el camp de cerca, de l'amplada dels altres camps del formulari
    author = page.get_by_label("Autor de la foto", exact=True).bounding_box()["width"]
    search = sp.get_by_label("Nom o número de soci").bounding_box()["width"]
    assert abs(author - search) <= 1, (author, search)
    review("autor-cerca")
    option.click()
    expect(sp.get_by_role("button", name=re.compile("^Treu"))).to_be_focused()
    page.get_by_label("Foto (JPEG o PNG)").set_input_files(str(photo))
    page.get_by_label(
        "L'autor ha donat permís perquè la foto es publiqui a la web del club"
    ).check()
    page.get_by_role("button", name="Desa la foto").click()
    expect(page.get_by_text("Foto desada.")).to_be_visible()
    expect(page.get_by_role("cell", name="Martina Roca Inventada")).to_be_visible()
    assert EnvironmentalPhoto.objects.get().author_person.first_name == "Martina"
    review("autor-credit")


def test_too_many_searches_the_neutral_message(
    page, live_server, transactional_db, review, tmp_path
):
    """T-M02-62 (P-895, decisió 113): passat el límit de cerques del compte (aquí, 1 per hora),
    el missatge neutre i cap resultat; la cerca va per POST, mai a l'adreça."""
    Person.objects.create(first_name="Martina", last_name="Roca Inventada", origin="in_person")
    Setting.objects.filter(key=PEOPLE_SEARCH_PER_HOUR).update(initial_value=1)
    _photos_page(page, live_server, tmp_path)
    sp = page.get_by_role("group", name="O tria la persona a la plataforma")
    with page.expect_request(re.compile(r"/fotos/autor/$")) as asked:
        sp.get_by_label("Nom o número de soci").fill("mart")
    assert asked.value.method == "POST" and "mart" not in asked.value.url
    expect(sp.get_by_role("button", name=re.compile("Martina Roca Inventada"))).to_be_visible()
    sp.get_by_label("Nom o número de soci").fill("martina")
    expect(sp.get_by_text("Has fet massa cerques; torna-ho a provar més tard.")).to_be_visible()
    expect(sp.locator(".selector-persones-opcio")).to_have_count(0)
    review("autor-massa")


def test_a_photo_with_minors_says_who_appears(page, live_server, texts, review, tmp_path):
    """ENC-024 (P-1050 B, decisió 128): la responsable marca que hi surten menors, diu quines
    persones hi surten i veu qui no té el consentiment d'imatges registrat."""
    ona = Person.objects.create(first_name="Ona", last_name="Prova Inventada", origin="in_person")
    Person.objects.create(first_name="Pol", last_name="Prova Inventat", origin="in_person")
    consents.publish_text("images", "Text de prova: ús d'imatges.", by=texts)
    consents.grant(ona, "images", channel="web")
    photo = _photos_page(page, live_server, tmp_path)
    page.get_by_label("Foto (JPEG o PNG)").set_input_files(str(photo))
    page.get_by_label("L'autor ha donat permís perquè la foto es publiqui").check()
    page.get_by_label("S'hi veuen persones").check()
    page.get_by_label("Hi surten menors d'edat").check()
    page.get_by_role("button", name="Desa la foto").click()
    expect(page.get_by_text("Foto desada. Digues quines persones hi surten.")).to_be_visible()
    expect(page.get_by_text("Encara no diu quines persones hi surten.")).to_be_visible()
    for name in ("Ona Prova Inventada", "Pol Prova Inventat"):
        page.wait_for_load_state()  # sense selector-persones.js, escriure no busca (ENC-060)
        sp = page.get_by_role("group", name="Persona que surt a la foto")
        sp.get_by_label("Nom o número de soci").fill(name[:9])
        sp.get_by_role("button", name=re.compile(name)).click()
        page.get_by_role("button", name="Afegeix la persona").click()
        expect(page.get_by_role("row", name=re.compile(name))).to_be_visible()
    expect(page.get_by_role("row", name=re.compile("^Ona .* Registrat"))).to_be_visible()
    expect(page.get_by_role("row", name=re.compile("^Pol .* No en té"))).to_be_visible()
    expect(page.get_by_text("Menors, falten consentiments")).to_be_visible()
    review("fotos-amb-menors")
    page.get_by_role("button", name="Treu Pol Prova Inventat").click()
    expect(page.get_by_text("Menors, amb tots els consentiments")).to_be_visible()
