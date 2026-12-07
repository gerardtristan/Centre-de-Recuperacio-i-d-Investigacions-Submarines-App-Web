"""Fotos d'una sortida de medi ambient al navegador (T-M02-20; CA-M02-22; P-41 oberta, aquí amb
l'interruptor encès només per a la prova): la responsable puja una foto sense autor conegut (es desa
«C.R.I.S.», T-M02-57) i amb el permís per a la web (T-M02-58, P-845), la veu a la llista i la
retira amb motiu. Una foto pujada amb el text antic, hi registra que l'autor ha autoritzat el text
nou. Pantalles a 1280, 390 i 320 px. Dades inventades."""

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
from apps.core.models import Setting

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_the_manager_uploads_and_retires_a_photo(
    page, live_server, transactional_db, review, tmp_path
):
    Setting.objects.filter(key=environment_photos.SWITCH).update(initial_value=True)
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_outing(
        manager, title="Neteja inventada del port",
        outing_type=OutingType.objects.get(name="Medi ambient"),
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
    expect(page.get_by_role("heading", name="Fotos de la sortida")).to_be_visible()
    page.get_by_label("Foto (JPEG o PNG)").set_input_files(str(photo))
    # T-M02-57 (P-41, decisió 110): si no se sap l'autor, es deixa buit i es desa «C.R.I.S.».
    expect(page.get_by_text("Si no se sap, deixa-ho buit o escriu-hi «C.R.I.S.»")).to_be_visible()
    # T-M02-58 (P-845): el permís és per a la web del club, amb el nom de crèdit.
    expect(
        page.get_by_text("Si no vol que hi surti el nom, sortirà «Foto: C.R.I.S.»")
    ).to_be_visible()
    expect(page.get_by_text("Ús intern del club")).to_have_count(0)
    # T-M02-59 (P-849): la foto es pot lligar a qui la puja; aquí l'autor no se sap.
    expect(page.get_by_label("Soc jo l'autor de la foto")).not_to_be_checked()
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
