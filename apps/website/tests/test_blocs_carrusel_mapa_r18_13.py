"""Blocs «Carrusel d'imatges» i «Mapa» (R18-13, P-1109, RN-M07-27, RN-M07-09, decisions 106 i
126): sense tercers. El carrusel és un conjunt de fotos de la biblioteca amb text alternatiu
obligatori; el mapa, una imatge estàtica amb un enllaç `https:` (mai un mapa incrustat). Només
dades inventades."""

import re

import pytest
from django.core.exceptions import ValidationError
from django.template.loader import render_to_string

from apps.core import business_settings
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import blocks as catalog
from apps.website import editor_forms, media, pages, render
from apps.website.models import MediaAsset
from apps.website.tests.test_blocks_106 import KEY, block
from apps.website.tests.test_media_07 import COMPLETE, _photo

pytestmark = pytest.mark.django_db
MAP_URL = "https://mapes.exemple.cat/local"


@pytest.fixture
def editor(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def page(editor):
    return pages.save_page(None, actor=editor, slug="carrusel-inventat", title="Carrusel")[0]


@pytest.fixture
def two(editor):
    business_settings.change("website.public_images_enabled", True, editor, "Prova")
    return [str(_photo(editor, **COMPLETE).key), str(_photo(editor, **COMPLETE).key)]


# ---------- Esquema i validació (RN-M07-15, RN-M07-27) ----------


@pytest.mark.parametrize(
    "bad",
    [
        block("map", url="javascript:alert(1)"),
        block("map", url="JAVASCRIPT:alert(1)"),
        block("map", url="data:text/html,<script>alert(1)</script>"),
        block("map", url="http://mapes.exemple.cat/local"),  # només https
        block("map", url="//mapes.exemple.cat/local"),
        block("map", url="/activitats/"),  # una pàgina de mapes pública, no una interna
        block("map", url="https://mapes exemple.cat"),
        block("map", url=5),
        block("map", html="<iframe src='https://mapes.exemple.cat/embed'></iframe>"),
        block("map", embed="https://mapes.exemple.cat/embed"),
        block("map", width="gegant"),
        block("carousel", media=[KEY] * 25),
        block("carousel", media=["no-és-una-clau", KEY]),
        block("carousel", autoplay=True),  # cap reproducció automàtica: no és al catàleg
        block("carousel", colour="red"),
    ],
)
def test_out_of_schema_is_rejected_on_save_and_publish(bad):
    for publishing in (False, True):
        with pytest.raises(ValidationError):
            catalog.validate([bad], publishing=publishing)


def test_a_map_needs_its_photo_and_its_link_to_publish_but_not_to_save():
    for unfinished in ({"kind": "map"}, block("map", url=""), block("map", media="")):
        catalog.validate([unfinished], publishing=False)  # el desat automàtic no perd la feina
        with pytest.raises(ValidationError):
            catalog.validate([unfinished], publishing=True)


def test_a_carousel_needs_at_least_two_photos_to_publish():
    catalog.validate([block("carousel", media=[KEY])], publishing=False)
    with pytest.raises(ValidationError):
        catalog.validate([block("carousel", media=[KEY])], publishing=True)


def test_the_map_link_accepts_a_public_https_page():
    catalog.validate([block("map", url="https://www.openstreetmap.org/?mlat=41.38&mlon=2.17")],
                     publishing=True)  # fmt: skip


def test_the_photos_of_both_blocks_are_collected_and_hidden_ones_skipped():
    other = "00000000-0000-0000-0000-000000000001"
    found = media.block_media_keys(
        [block("carousel", media=[KEY, other]), block("map"),
         block("map", media=other, hidden=True)],
        public_only=True,
    )  # fmt: skip
    assert found == [KEY, other, KEY]


# ---------- Text alternatiu obligatori: el de la foto de la biblioteca (RN-M07-22) ----------


def test_a_photo_without_alt_text_cannot_be_published_in_either_block(editor, page, two):
    MediaAsset.objects.filter(key=two[0]).update(alt_text="  ")
    for blk in (block("carousel", media=two), block("map", media=two[0])):
        with pytest.raises(ValidationError):
            pages.publish_page(page, [blk], editor)


def test_the_picker_of_both_blocks_only_offers_publishable_photos(editor):
    _photo(editor, **COMPLETE)
    _photo(editor)  # sense autor ni permís d'ús: no es pot publicar
    for kind in ("carousel", "map"):
        field = editor_forms.BlockForm(kind).fields["media"]
        assert len(field.choices) == 1, kind


def test_the_editor_lists_both_blocks_in_the_media_group_and_validates_the_link(editor, two):
    media_group = next(kinds for label, kinds in editor_forms.GROUPS if str(label) == "Mitjans")
    assert {"carousel", "map"} <= set(media_group)
    good = editor_forms.BlockForm("map", {"media": two[0], "url": MAP_URL, "width": "normal"})
    assert good.is_valid(), good.errors
    new = good.to_block({"kind": "map"})
    assert new["url"] == MAP_URL and new["media"] == two[0]
    catalog.validate([new], publishing=True)
    assert editor_forms.summary({"kind": "map"}) == "Mapa"
    assert editor_forms.summary({"kind": "carousel"}) == "Carrusel d'imatges"
    bad = editor_forms.BlockForm(
        "map", {"media": two[0], "url": "javascript:alert(1)", "width": "normal"}
    )
    assert bad.is_valid()  # el formulari només comprova els tipus…
    with pytest.raises(ValidationError):  # …qui rebutja l'adreça és l'esquema, en desar
        catalog.validate([bad.to_block({"kind": "map"})], publishing=False)


# ---------- Renderitzat públic i a la vista prèvia (sense tercers) ----------


def test_the_carousel_is_a_list_of_photos_that_works_without_javascript(page, two):
    html = render.render_blocks([block("carousel", media=two, caption="Fauna del fons")], page)
    assert html.count("<img") == 2 and html.count('alt="Una barca"') == 2
    assert html.count('<li class="bloc-carrusel-diapo">') == 2  # una sota l'altra sense JS
    assert 'aria-label="Fauna del fons"' in html
    # Navegació i punts al marcatge, amagats fins que el JS propi els mostri.
    assert "data-carrusel-controls hidden" in html and html.count("data-carrusel-punt") == 2
    assert "carrusel-web.js" in html and "autoplay" not in html.lower()


def test_the_carousel_shows_nothing_with_images_off_and_no_controls_for_one_photo(page, editor):
    asset = str(_photo(editor, **COMPLETE).key)
    blocks = [block("carousel", media=[asset, asset])]
    assert "bloc-carousel" not in render.render_blocks(blocks, page)  # imatges apagades
    business_settings.change("website.public_images_enabled", True, editor, "Prova")
    one = render.render_blocks([block("carousel", media=[asset, "x" * 3])], page)
    assert "bloc-carousel" in one and "data-carrusel-controls" not in one


def test_the_map_is_a_static_image_with_a_safe_external_link(page, two):
    html = render.render_blocks([block("map", media=two[0], url=MAP_URL, caption="El local")], page)
    assert html.count("<img") == 1 and 'alt="Una barca"' in html
    link = re.search(r"<a [^>]*>", html)[0]
    assert f'href="{MAP_URL}"' in link and 'target="_blank"' in link
    assert 'rel="noopener noreferrer"' in link
    assert "Obre el mapa" in html and "pestanya nova" in html  # el text ho diu, no només la icona


@pytest.mark.parametrize("kind", ["carousel", "map"])
def test_no_third_party_embed_in_the_rendered_html(page, two, kind):
    raw = block(kind, media=two if kind == "carousel" else two[0], caption="<script>x()</script>")
    html = render.render_blocks([raw], page)
    for forbidden in ("<iframe", "<script>", "<embed", "<object", "<style", "onerror=", "style="):
        assert forbidden not in html, forbidden
    assert "&lt;script&gt;x()&lt;/script&gt;" in html  # tota entrada s'escapa
    # L'únic script és el propi, del servidor (cap adreça externa).
    for src in re.findall(r'<script[^>]*src="([^"]+)"', html):
        assert src.startswith("/static/") or src.startswith("static/"), src


def test_the_map_template_refuses_a_link_that_is_not_https_even_if_one_slipped_in():
    photo = {"url": "/a.png", "alt_text": "Plànol", "credit": ""}
    for url in ("javascript:alert(1)", "http://x.cat", "//x.cat", "/activitats/", ""):
        html = render_to_string("website/blocs/map.html", {"block": {"media": photo, "url": url}})
        assert "<a " not in html and "<img" not in html, url
    ok = render_to_string("website/blocs/map.html", {"block": {"media": photo, "url": MAP_URL}})
    assert 'rel="noopener noreferrer"' in ok


def test_the_preview_paints_both_blocks_inside_their_selectable_frame(page, two):
    html = render.render_blocks(
        [block("carousel", media=two), block("map", media=two[0], url=MAP_URL)], page, preview=True
    )
    assert 'data-bloc="0"' in html and 'data-bloc="1"' in html
    assert html.count("<iframe") == 0
