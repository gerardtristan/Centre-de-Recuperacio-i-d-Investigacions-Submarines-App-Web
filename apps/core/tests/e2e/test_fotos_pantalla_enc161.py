"""ENC-161 (§6.59): fotos sense sortir de la pàgina. Es deixa anar una foto a la vista prèvia, es
substitueix amb el teclat i es retalla i centra. Imatges i dades inventades."""

import base64
import io

import pytest
from django.urls import reverse
from PIL import Image
from playwright.sync_api import expect

from apps.core.models import Setting
from apps.website import pages
from apps.website.models import MediaAsset, PageDraft

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

# Deixa anar un fitxer inventat damunt d'un element de la vista prèvia, com des de l'ordinador.
DROP = """(node, data) => {
  const bytes = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
  const files = new DataTransfer();
  files.items.add(new File([bytes], "inventada.png", { type: "image/png" }));
  for (const type of ["dragover", "drop"]) {
    const options = { dataTransfer: files, bubbles: true, cancelable: true };
    node.dispatchEvent(new DragEvent(type, options));
  }
}"""


def picture(color) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (800, 500), color).save(out, "PNG")
    return out.getvalue()


def blocks_of(web):
    return PageDraft.objects.get(page=web).blocks


def fill(dialog, description):
    dialog.get_by_label("Text alternatiu").fill(description)
    dialog.get_by_label("Permís d'ús").fill("Cedida al club (inventat)")
    dialog.get_by_label("No", exact=True).first.check()


def test_a_photo_is_dropped_replaced_and_cropped_without_leaving_the_page(
    page, live_server, transactional_db, review, page_checks
):
    # Les fotos de la web s'encenen amb un ajust; a la demo ja ho estan.
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)
    president = make_admin("presidencia.prova", "president")
    web = pages.save_page(None, actor=president, slug="fotos-inventades", title="Fotos")[0]
    pages.save_draft(web, [{"kind": "heading", "text": "Sortides", "level": 2}], president)
    page_checks.expect(400, reverse("administration:website_page_photo_add", args=[web.pk]))
    login_admin(page, live_server.url, president.login)
    page.goto(f"{live_server.url}{reverse('administration:website_page_editor', args=[web.pk])}")
    preview = page.frame_locator("[data-vista-previa]")
    dialog = page.get_by_role("dialog", name="Puja una foto")

    # Deixar anar la foto damunt d'un títol: es demana el que cal abans de pujar-la.
    preview.locator('[data-blocs] > [data-bloc="0"]').evaluate(
        DROP, base64.b64encode(picture("teal")).decode()
    )
    expect(dialog).to_be_visible()
    expect(dialog.get_by_label("Text alternatiu")).to_be_focused()
    dialog.get_by_role("button", name="Puja-la").press("Enter")
    expect(dialog.locator("[data-error-foto]").first).to_be_visible()
    expect(dialog.get_by_label("Text alternatiu")).to_have_attribute("aria-invalid", "true")
    fill(dialog, "Una cala inventada")
    review("fotos-dialeg")
    dialog.get_by_role("button", name="Puja-la").press("Enter")
    image = preview.get_by_role("img", name="Una cala inventada")
    expect(image).to_be_visible()
    expect(dialog).to_be_hidden()
    assert [b["kind"] for b in blocks_of(web)] == ["heading", "image"]
    first = blocks_of(web)[1]["media"]

    # Substituir-la: la foto té el focus, «Substitueix» és a un Tab, i el fitxer es tria.
    page.wait_for_load_state("networkidle")
    image.focus()
    expect(preview.get_by_role("button", name="Substitueix")).to_be_visible()
    review("fotos-eines")
    preview.get_by_role("button", name="Substitueix").press("Enter")
    expect(dialog).to_be_visible()
    dialog.get_by_label("Foto", exact=True).set_input_files(
        {"name": "altra.png", "mimeType": "image/png", "buffer": picture("navy")}
    )
    fill(dialog, "Una barca inventada")
    dialog.get_by_role("button", name="Puja-la").press("Enter")
    image = preview.get_by_role("img", name="Una barca inventada")
    expect(image).to_be_visible()
    assert blocks_of(web)[1]["media"] != first
    assert MediaAsset.objects.count() == 2  # la primera continua a la biblioteca

    # Retallar i centrar, amb el teclat.
    page.wait_for_load_state("networkidle")
    image.focus()
    preview.get_by_role("button", name="Retalla i centra").press("Enter")
    crop = page.get_by_role("dialog", name="Retalla i centra")
    expect(crop).to_be_visible()
    width = crop.get_by_label("Amplada")
    for _ in range(50):
        width.press("ArrowLeft")
    crop.get_by_label("Des de l'esquerra").press("End")
    crop.get_by_label("D'esquerra a dreta").press("End")
    review("fotos-retall")
    crop.get_by_role("button", name="Desa").press("Enter")
    expect(crop).to_be_hidden()
    expect(image).to_have_attribute("data-foto-retall", "50-0-50-100")
    block = blocks_of(web)[1]
    assert block["framing"][block["media"]] == {"crop": "50-0-50-100", "focal": "100-50"}

    # I des del panell, sense passar per la vista prèvia.
    page.wait_for_load_state("networkidle")
    with page.expect_response(lambda r: "bloc=" in r.url):  # mentre es tria, el panell és inert
        page.locator("[data-editor-blocs] a", has_text="Imatge").press("Enter")
    expect(page.get_by_role("button", name="Puja una foto nova")).to_be_visible()
    tile = page.locator(".fototeca-foto").first  # el nom va sota la foto, no al costat
    name, image_box = (
        tile.locator(c).bounding_box() for c in (".fototeca-nom", ".fototeca-imatge")
    )
    assert name["y"] >= image_box["y"] + image_box["height"]
    review("fotos-panell")
    page.get_by_role("button", name="Retalla i centra la foto").press("Enter")
    expect(crop).to_be_visible()
    expect(crop.get_by_label("Amplada")).to_have_value("50")
    page.keyboard.press("Escape")
    expect(crop).to_be_hidden()
