"""ENC-161 (decisió 134, lot J; RN-M07-28): fotos sense sortir de la pàgina. Qui edita una pàgina hi
puja fotos, les hi posa, les retalla i en tria el punt central, sense cap altre permís de la
biblioteca. Al servidor; la pantalla, a DISSENY. Només dades i imatges inventades."""

import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import Http404
from django.urls import reverse
from PIL import Image

from apps.activities import public as activities
from apps.core.models import Role, RolePermission, Setting
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import blocks, media, pages, render
from apps.website.editor_forms import BlockForm
from apps.website.models import MediaAsset, PageEditor, PageVersion
from apps.website.tests.test_editor_sense_recarregar_enc158 import act, draft, preview, url
from apps.website.tests.test_uploads_106 import GPS_IFD, heic_with_gps, picture, stored

pytestmark = pytest.mark.django_db
R = Role.Code
ANSWERS = {
    "alt_text": "Una barca inventada", "licence_note": "Cedida al club", "shows_people": "no",
}  # fmt: skip
PEOPLE = {"shows_people": "si", "people_consent": "on", "shows_minors": "no"}
RIGHT_HALF = "50-0-50-100"


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def writer(make_admin):  # noqa: F811
    """Només edita les pàgines que té assignades: ni WP3 ni cap altra pàgina."""
    role = RolePermission.objects.filter(role__code=R.COMMUNICATIONS_MANAGER)
    role.filter(permission_code__in=["website.pages", "website.publish"]).update(
        scope=SCOPE_OWN_PAGES
    )
    role.filter(permission_code=media.PERMISSION).delete()
    return make_admin(R.COMMUNICATIONS_MANAGER)


@pytest.fixture
def page(admin, writer):
    page = pages.save_page(None, actor=admin, slug="amb-fotos", title="Inventada")[0]
    PageEditor.objects.create(page=page, account=writer)
    return page


def two_halves(size=(1000, 600)) -> bytes:
    """Mitja foto vermella i mitja de blava: es veu quin tros en queda."""
    image = Image.new("RGB", size, "red")
    image.paste("blue", (size[0] // 2, 0, *size))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def add(admin, content=None, **details):
    file = SimpleUploadedFile("foto.png", content or two_halves())
    details = {"author": "Autora Inventada", "licence_note": "Cedida", **details}
    return media.upload(file, actor=admin, alt_text="Una barca", shows_people=False, **details)


def send(client, page, content=None, name="foto.jpg", **answers):
    data = {**ANSWERS, **answers}
    if name:
        data["photo"] = SimpleUploadedFile(name, content or picture())
    return client.post(url(page, "photo_add"), {k: v for k, v in data.items() if v is not None})


def test_criteria_2_and_4_a_photo_from_the_page_is_clean_and_stays_in_the_library(page, writer):
    client = admin_client(writer)
    response = send(client, page)
    assert response.status_code == 201
    asset = MediaAsset.objects.get()
    assert response.json() == {
        "ref": str(asset.key), "url": reverse("administration:website_photo", args=[asset.key]),
        "alt_text": "Una barca inventada", "credit": "Foto: C.R.I.S.",  # sense autor (P-41)
    }  # fmt: skip
    assert asset.publishable and asset.uploaded_by == writer
    assert not Image.open(io.BytesIO(stored(asset))).getexif().get_ifd(GPS_IFD)
    assert client.get(response.json()["url"]).status_code == 200
    pages.save_draft(page, [{"kind": "image"}], writer)
    response = client.get(url(page) + "?bloc=0")
    assert str(asset.key) in response.content.decode()  # al selector, per a tothom
    assert response.context["photo_form"].fields["photo"].required


@pytest.mark.parametrize(
    ("answers", "field", "text"),
    [
        ({"alt_text": "  "}, "alt_text", "sense text alternatiu no es pot publicar"),  # criteri 1
        ({"licence_note": ""}, "licence_note", "qui ens deixa"),
        ({"shows_people": None}, "shows_people", "Digues si"),
        ({**PEOPLE, "people_consent": None}, "people_consent", "consentiment"),
        ({**PEOPLE, "shows_minors": None}, "shows_minors", "menors"),
        ({**PEOPLE, "shows_minors": "si"}, "shows_minors", "menors"),
        ({"name": None}, "photo", "Tria una foto"),
        ({"name": "a.heic", "content": heic_with_gps()}, "photo", "desa-la com a JPG"),
        ({"name": "a.pdf", "content": b"%PDF-1.7 inventat"}, "photo", "no és permès"),
        ({"name": "a.png"}, "photo", "no és permès"),  # és un JPEG
    ],
)
def test_criterion_1_an_incomplete_photo_is_refused_and_says_why(
    page, writer, answers, field, text
):
    response = send(admin_client(writer), page, **answers)
    assert response.status_code == 400
    errors = response.json()["errors"]
    assert set(errors) == {field} and text in " ".join(errors[field])
    assert not MediaAsset.objects.exists()


def test_people_with_their_consent_and_no_minors_are_accepted(page, writer):
    assert send(admin_client(writer), page, **PEOPLE).status_code == 201
    asset = MediaAsset.objects.get()
    assert asset.shows_people and asset.people_consent and asset.shows_minors is False


def test_the_service_checks_it_too(page, writer):
    file = SimpleUploadedFile("foto.jpg", picture())
    with pytest.raises(ValidationError):
        pages.upload_photo(page, file, writer, alt_text="Barca", licence_note="Cedida",
                           shows_people=True, people_consent=False, shows_minors=False)  # fmt: skip
    assert not MediaAsset.objects.exists()


def test_criterion_1_nothing_is_published_with_a_photo_that_lost_its_alt_text(page, admin):
    asset = add(admin)
    pages.save_draft(page, [{"kind": "image", "media": str(asset.key)}], admin)
    MediaAsset.objects.update(alt_text="")
    with pytest.raises(ValidationError, match="text alternatiu"):
        pages.publish_draft(page, admin)
    assert not page.versions.exists()


def test_criterion_5_who_edits_a_page_gains_nothing_else(page, admin, writer):
    other = pages.save_page(None, actor=admin, slug="una-altra", title="Una altra")[0]
    client = admin_client(writer)
    assert send(client, other).status_code == 404 and not MediaAsset.objects.exists()
    assert client.get(url(page, "photo_add")).status_code == 405
    assert send(client, page).status_code == 201
    mine = MediaAsset.objects.get()
    for asset in (add(admin), mine):  # ni les seves, tret de tres camps (P-1378 B)
        with pytest.raises(Http404):
            media.retire(asset, actor=writer, reason="Inventat")
        with pytest.raises(Http404):
            media.update_details(asset, actor=writer, alt_text="Canviat")
    with pytest.raises(Http404):
        media.upload(SimpleUploadedFile("a.jpg", picture()), actor=writer, alt_text="A",
                     shows_people=False)  # fmt: skip


def test_dropping_a_photo_between_two_blocks_adds_an_image_there(page, admin, writer):
    ref, client = str(add(admin).key), admin_client(writer)
    texts = [{"kind": "heading", "text": t, "level": 2} for t in ("Un", "Dos")]
    pages.save_draft(page, texts, writer)
    response = act(client, page, action="add", kind="image", index=0, ref=ref)
    assert draft(page) == [texts[0], {"kind": "image", "media": ref}, texts[1]]
    assert 'data-triat="1"' in response.content.decode()


def test_replace_a_photo_in_each_kind_of_block(page, admin, writer):
    old, new = str(add(admin).key), str(add(admin).key)
    framing = {old: {"crop": RIGHT_HALF}}
    card = {"title": "Projecte", "media": old}
    before = [
        {"kind": "image", "media": old, "caption": "Peu", "framing": framing},
        {"kind": "gallery", "media": [old, new, old]},
        {"kind": "project_cards", "items": [{"title": "Un"}, card]},
        {"kind": "text", "body": "Text"},
    ]
    pages.save_draft(page, before, writer)
    client = admin_client(writer)

    def replace(index, field, position=""):
        data = {"action": "photo", "index": index, "field": field, "ref": new}
        return act(client, page, position=position, **data).status_code

    assert replace(0, "media") == replace(1, "media", 2) == replace(2, "items_1_media") == 200
    assert draft(page) == [
        {"kind": "image", "media": new, "caption": "Peu"},  # el retall era de l'altra foto
        {"kind": "gallery", "media": [old, new, new]},
        {"kind": "project_cards", "items": [{"title": "Un"}, {**card, "media": new}]},
        before[3],
    ]
    assert replace(1, "media") == 200 and len(draft(page)[1]["media"]) == 4  # al final
    act(client, page, action="undo")
    # Un camp que no és de foto, una posició o una targeta que no hi són: no es desa res.
    now = draft(page)
    assert replace(0, "caption") == replace(1, "media", 7) == replace(2, "items_4_media") == 409
    assert replace(3, "media") == 409 and draft(page) == now


def test_only_a_publishable_image_can_be_put_in_the_page(page, admin, writer):
    pages.save_draft(page, [{"kind": "image"}], writer)
    incomplete = add(admin, licence_note="")
    film = add(admin)
    MediaAsset.objects.filter(pk=film.pk).update(content_type=media.MP4)
    client = admin_client(writer)
    for ref in (incomplete.key, film.key, "no-és-cap-clau", "activitat-999999", ""):
        response = act(client, page, action="photo", index=0, field="media", ref=str(ref))
        assert response.status_code == 400 and "text alternatiu" in response.content.decode()
    assert draft(page) == [{"kind": "image"}]


@pytest.fixture
def images_on():
    Setting.objects.filter(key="website.public_images_enabled").update(initial_value=True)


def test_criterion_3_the_crop_keeps_the_original_and_the_other_pages(
    page, admin, writer, images_on
):
    asset = add(admin)
    original, ref = stored(asset), str(asset.key)
    block = {"kind": "image", "media": ref}
    other = pages.save_page(None, actor=admin, slug="una-altra", title="Una altra")[0]
    pages.publish_page(other, [block], admin)
    pages.save_draft(page, [block], writer)
    client = admin_client(writer)
    response = act(client, page, action="frame", index=0, ref=ref, crop=RIGHT_HALF, focal="75-50")
    assert draft(page) == [{**block, "framing": {ref: {"crop": RIGHT_HALF, "focal": "75-50"}}}]
    shown = preview(response.content.decode())
    assert f"/{ref}/?w={RIGHT_HALF}" in shown
    assert f'data-foto="{ref}" data-foto-camp="media" data-foto-posicio=""' in shown
    assert f'data-foto-retall="{RIGHT_HALF}" data-foto-centre="75-50"' in shown
    pages.publish_draft(page, writer)
    html = client.get(f"/{page.slug}/").content.decode()
    assert f"/web/fotos/{ref}/?w={RIGHT_HALF}" in html and "data-foto" not in html
    served = client.get(f"/web/fotos/{ref}/?w={RIGHT_HALF}")
    assert served["Content-Type"] == "image/webp"
    image = Image.open(io.BytesIO(b"".join(served.streaming_content))).convert("RGB")
    red, _green, blue = image.getpixel((5, 300))
    assert image.size == (500, 600) and blue > 200 and red < 50
    # L'original i l'altra pàgina, iguals; sense retall, la foto sencera.
    asset.refresh_from_db()
    assert stored(asset) == original and (asset.focal_x, asset.focal_y) == (50, 50)
    assert "?w=" not in client.get(f"/{other.slug}/").content.decode().split(ref)[1][:20]
    act(client, page, action="frame", index=0, ref=ref, crop="0-0-100-100", focal="")
    assert draft(page) == [block]


def test_the_focal_point_is_of_what_is_seen(page, admin, images_on):
    ref = str(add(admin, focal_x=20).key)

    def shown(framing):
        block = {"kind": "image", "media": ref, "framing": framing}
        image = render._framed(render._images([block]), framing)[ref]
        return image.focal_x, image.focal_y, image.centre

    assert shown({}) == (20, 50, "20-50")  # el de la biblioteca
    assert shown({ref: {"focal": "75-10"}}) == (75, 10, "75-10")
    assert shown({ref: {"focal": "75-10", "crop": RIGHT_HALF}}) == (50, 10, "75-10")
    assert shown({ref: {"crop": RIGHT_HALF}}) == (0, 50, "20-50")  # fora del tros: a la vora


@pytest.mark.parametrize(
    "crop", ["0-0-5-100", "60-0-50-100", "0-0-0100-100", "a-b-c-d", "0-0-100", "-1-0-50-50"]
)
def test_a_crop_outside_the_photo_is_refused(page, admin, writer, crop):
    asset = add(admin)
    ref = str(asset.key)
    pages.save_draft(page, [{"kind": "image", "media": ref}], writer)
    client = admin_client(writer)
    assert act(client, page, action="frame", index=0, ref=ref, crop=crop).status_code == 409
    with pytest.raises(ValidationError):
        pages.save_draft(page, [{"kind": "image", "media": ref, "framing": {ref: {"crop": crop}}}],
                         writer)  # fmt: skip
    asset.refresh_from_db()
    assert draft(page) == [{"kind": "image", "media": ref}]
    assert set(asset.renditions) == {"480", "960"}


@pytest.mark.parametrize(
    "framing", [[], {"no-és-cap-clau": {"focal": "1-1"}}, {"KEY": {}}, {"KEY": {"style": "x"}},
                {"KEY": {"focal": "101-0"}}, {"activitat-3": {"crop": RIGHT_HALF}}],
)  # fmt: skip
def test_the_schema_refuses_anything_else(framing):
    key = "11111111-1111-4111-8111-111111111111"
    if isinstance(framing, dict):
        framing = {key if k == "KEY" else k: v for k, v in framing.items()}
    with pytest.raises(ValidationError):
        blocks.validate([{"kind": "image", "media": key, "framing": framing}], publishing=False)


def test_an_activity_photo_has_a_focal_point_but_no_crop(page, writer, monkeypatch):
    """P-1379: del 02 mai no se'n desa cap còpia (RN-M07-22)."""
    monkeypatch.setattr(activities, "publishable_photo", lambda pk: None)
    ref = "activitat-3"
    pages.save_draft(page, [{"kind": "image", "media": ref}], writer)
    client = admin_client(writer)
    response = act(client, page, action="frame", index=0, ref=ref, crop=RIGHT_HALF, focal="1-2")
    assert response.status_code == 400 and "no es pot retallar" in response.content.decode()
    assert act(client, page, action="frame", index=0, ref=ref, focal="1-2").status_code == 200
    assert draft(page) == [{"kind": "image", "media": ref, "framing": {ref: {"focal": "1-2"}}}]


def test_saving_the_form_keeps_the_crop_of_the_photos_that_stay(admin):
    stays, leaves = str(add(admin).key), str(add(admin).key)
    frame = {"focal": "10-20"}
    old = {"kind": "gallery", "media": [stays, leaves], "framing": {stays: frame, leaves: frame}}
    form = BlockForm("gallery", {"media": [stays], "columns": "3"}, block=old)
    assert form.is_valid()
    assert form.to_block(old)["framing"] == {stays: frame}
    whole = BlockForm("gallery", {"media": [stays, leaves], "columns": "3"}, block=old)
    assert whole.is_valid() and whole.to_block(old) == old


def test_crops_nobody_uses_are_deleted_and_come_back_with_undo(
    page, admin, writer, monkeypatch, django_capture_on_commit_callbacks
):
    monkeypatch.setattr(media, "CROPS_KEPT", 2)
    asset = add(admin)
    ref = str(asset.key)
    pages.save_draft(page, [{"kind": "image", "media": ref}], writer)
    client = admin_client(writer)

    def crop(name):
        with django_capture_on_commit_callbacks(execute=True):
            act(client, page, action="frame", index=0, ref=ref, crop=name)
        asset.refresh_from_db()
        return {n for n in asset.renditions if blocks.crop_box(n)}

    assert crop("0-0-50-50") == {"0-0-50-50"}
    pages.publish_draft(page, writer)  # una versió el fa servir: es queda sempre
    assert crop("1-0-50-50") == {"0-0-50-50", "1-0-50-50"}
    unused = asset.renditions["1-0-50-50"]
    crop("2-0-50-50")
    # el «2» encara és a l'esborrany mentre es fa el «3»: només cau l'«1»
    assert crop("3-0-50-50") == {"0-0-50-50", "2-0-50-50", "3-0-50-50"}
    assert not storages["private"].exists(unused)
    act(client, page, action="undo")
    act(client, page, action="undo")
    asset.refresh_from_db()
    assert storages["private"].exists(asset.renditions["1-0-50-50"])
    assert PageVersion.objects.get().blocks[0]["framing"] == {ref: {"crop": "0-0-50-50"}}


def test_a_page_that_changed_meanwhile_is_not_cropped(page, admin, writer):
    asset = add(admin)
    ref = str(asset.key)
    pages.save_draft(page, [{"kind": "image", "media": ref}], writer)
    client = admin_client(writer)
    response = act(client, page, action="frame", index=0, ref=ref, crop=RIGHT_HALF, revision="0")
    asset.refresh_from_db()
    assert response.status_code == 409 and RIGHT_HALF not in asset.renditions
