"""T-M07-19: les plantilles dels blocs de la web segueixen el contracte amb el renderitzador del 07
(design-system §6.27): reben `block`, escapen el text cru i les variants són classes tancades."""

from django.template.loader import render_to_string
from django.utils.safestring import mark_safe


def _render(block):
    return render_to_string(f"website/blocs/{block['kind']}.html", {"block": block, "page": None})


def test_raw_text_is_escaped_in_every_text_block():
    raw = "<script>alert(1)</script>"
    for block in (
        {"kind": "heading", "text": raw, "level": 2},
        {"kind": "text", "title": raw, "body": raw},
        {"kind": "quote", "text": raw, "attribution": raw},
        {"kind": "list", "title": raw, "items": [raw]},
        {"kind": "disclosure", "question": raw, "answer": raw},
        {"kind": "callout", "title": raw, "body": raw},
    ):
        html = _render(block)
        assert "<script>" not in html, block["kind"]
        assert "&lt;script&gt;" in html, block["kind"]


def test_variants_become_closed_classes():
    assert "<h3" in _render({"kind": "heading", "text": "T", "level": 3})
    assert "<h2" in _render({"kind": "heading", "text": "T", "level": 2})
    assert "<ol" in _render({"kind": "list", "items": ["a"], "style": "numbers"})
    assert "es-comprovacio" in _render({"kind": "list", "items": ["a"], "style": "checks"})
    assert "bloc-fons-marine" in _render({"kind": "quote", "text": "T", "background": "marine"})
    assert "bloc-fons-none" in _render({"kind": "quote", "text": "T"})
    assert "avis-avis" in _render({"kind": "callout", "body": "T", "tone": "warning"})
    assert "avis-info" in _render({"kind": "callout", "body": "T"})
    assert "bloc-amplada-normal" in _render({"kind": "text", "body": "T"})


def test_a_section_shows_the_columns_the_renderer_already_painted():
    html = _render(
        {"kind": "section", "columns": [mark_safe("<h3>Un</h3>"), "<b>cru</b>"]}  # noqa: S308
    )
    assert "bloc-columnes-2" in html
    assert '<div class="bloc-columna"><h3>Un</h3></div>' in html
    assert "&lt;b&gt;cru&lt;/b&gt;" in html  # una columna que no és segura s'escapa


def test_action_blocks_escape_the_label_and_mark_one_primary():
    button = {"kind": "button", "label": "<i>x</i>", "target": "/activitats/", "style": "primary"}
    html = _render(button)
    assert "&lt;i&gt;x&lt;/i&gt;" in html and "boto-principal" in html
    assert "boto-principal" not in _render({"kind": "button", "label": "x", "target": "/"})
    assert "/fer-se-soci/" in _render({"kind": "join_cta", "title": "T", "body": "B"})


def test_the_catalog_paints_its_section_columns_like_the_renderer():
    from apps.previews.screens.blocs_web import _Columna

    html = _render(
        {"kind": "section", "columns": [_Columna({"kind": "heading", "text": "<i>", "level": 3})]}
    )
    assert '<h3 class="bloc bloc-heading">&lt;i&gt;</h3>' in html
    assert "object at" not in html


def test_media_blocks_take_the_alt_text_from_the_photo_and_load_nothing_from_google():
    foto = {"url": "/static/img/web/x.jpg", "alt_text": "<b>Alt</b>", "width": 1600, "height": 900}
    html = _render({"kind": "image", "media": foto, "caption": "Peu"})
    assert 'alt="&lt;b&gt;Alt&lt;/b&gt;"' in html and 'width="1600"' in html
    video = _render(
        {
            "kind": "video",
            "source": "youtube",
            "embed_url": "https://www.youtube-nocookie.com/embed/abcdefghijk",
            "notice": (
                "En prémer, es carrega el vídeo des de YouTube (Google), que pot desar galetes i "
                "saber que l'has vist."
            ),
            "title": "T",
            "thumbnail": foto,
        }
    )
    assert "<iframe" not in video and "data-video-carrega" in video
    assert 'src="https://www.youtube' not in video  # l'adreça només la fa servir el clic
    assert (
        "En prémer, es carrega el vídeo des de YouTube (Google), que pot desar galetes i saber "
        "que l&#x27;has vist."
    ) in video
    assert "bloc-galeria-2" in _render({"kind": "gallery", "media": [foto, foto], "columns": 2})
    # Sense cap foto publicable (o a mig fer, a la vista prèvia), no surt cap <img src="">.
    for kind in ("image", "gallery", "image_text"):
        assert "<img" not in _render({"kind": kind, "media": None, "title": "T"})


def test_every_section_of_the_block_css_starts_outside_any_media_query():
    """Una clau perduda deixava tots els estils de Mitjans dins d'un `@media (min-width: 768px)`."""
    from pathlib import Path

    from django.conf import settings

    css = (Path(settings.BASE_DIR) / "static" / "css" / "blocs-web.css").read_text(encoding="utf-8")
    seccions = css.split("/* ----------")
    for i in range(1, len(seccions)):
        abans = "/* ----------".join(seccions[:i])
        assert abans.count("{") == abans.count("}"), seccions[i][:30]
    assert css.count("{") == css.count("}")


def test_club_data_blocks_show_an_empty_state_and_escape_the_items():
    buit = _render({"kind": "past_activities", "title": "Fetes", "items": [], "layout": "cards"})
    assert "Encara no hi ha cap crònica." in buit
    item = {
        "title": "<b>x</b>",
        "kind_label": "Sortida",
        "url": "/a/",
        "start": None,
        "places_left": 0,
    }
    html = _render({"kind": "upcoming_activities", "items": [item], "layout": "cards"})
    assert (
        "&lt;b&gt;x&lt;/b&gt;" in html and "desfile-pista" in html and "Places exhaurides" in html
    )
    assert "bloc-llista-activitats" in _render({"kind": "featured_activities", "items": [item]})
    assert _render({"kind": "featured_trip", "activity": None}).strip() == ""
    xifres = _render({"kind": "key_figures", "items": [{"value": "1954", "label": "Any"}] * 3})
    assert "bloc-xifres-3" in xifres


def test_club_data_follows_the_renderer_contract():
    """Les fetes arriben sense `url` (cap enllaç trencat); les preguntes, a `questions`."""
    fet = {"title": "Neteja", "kind_label": "Sortida", "url": None, "start": None}
    html = _render({"kind": "past_activities", "items": [fet], "layout": "list"})
    assert "Neteja" in html and 'href="None"' not in html and "<a " not in html.split("<h3>")[1]
    faq = _render(
        {
            "kind": "faq_topic",
            "topic_name": "Quotes",
            "questions": [{"question": "<i>Q</i>", "answer": "R"}],
        }
    )
    assert "&lt;i&gt;Q&lt;/i&gt;" in faq and "Encara no hi ha preguntes" not in faq
    assert "<h2>" not in _render({"kind": "faq_topic", "topic_name": "", "questions": []})
