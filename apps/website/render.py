"""Un sol renderitzador de blocs per a la web pública i la vista prèvia (T-M07-04, decisió 106).

`render_blocks(blocks, page)`: cada bloc es pinta amb `website/blocs/<kind>.html` (DISSENY,
T-M07-19) o, mentre no existeix, amb `website/blocs/_provisional/<kind>.html`, amb el context
`{block, page}`. Contracte amb DISSENY:
- Els blocs amb `hidden` no es passen mai a cap plantilla.
- Els camps «md» arriben com a HTML segur (`blocks.render_markdown`) amb el mateix nom.
- Les fotos (`media`, `thumbnail`) arriben com a `Image` (`url`, `alt_text`, `width`, `height`,
  `focal_x`, `focal_y`, `credit`), ja retallades si el bloc ho diu (RN-M07-28): `url` porta el
  retall i el punt central, de 0 a 100, és sobre el que se'n veu. A la vista prèvia, `camp` són
  els atributs `data-foto…` que diuen quina foto és i on va (ENC-161). Una foto que ja no es pot
  publicar, o totes amb `website.public_images_enabled` apagat, arriben com a `None`. `credit` és el
  crèdit (`media.credit`, T-M07-40) i la galeria porta `credits`, cadascun una vegada
  i els autors en un sol «Fotos: A, B i C» (T-M07-40b).
- Les columnes d'una secció arriben ja pintades (una cadena HTML per columna).
- Dades del club, `block.items` ja resolt i sense noms de persones: les activitats (properes,
  destacades i fetes), `{title, url, start, kind_label, price, photo, places_left}`
  (`url` és `None` a les fetes: el seu detall públic ja no hi és)
  (`price`, text ja formatat com a la fitxa pública, «30,00 €», o `None`; `places_left` 0 vol
  dir «Places exhaurides»); les
  notícies, `{title, url, date, photo}`. `faq_topic` porta `topic_name` i `questions`
  (`{question, answer}`, la resposta com a Markdown segur) i `featured_trip`, `block.activity`
  (o `None`). Sense dades, `items` buit: la plantilla pinta l'estat buit. Les destacades surten
  de `featured.items` i les fetes de `activities.public_past_list` (T-M07-29, RN-M07-21).

El vídeo de YouTube porta `embed_url` (només `youtube-nocookie.com`, que obre el clic) i `notice`
(l'avís, P-574), i surt només amb `website.youtube_enabled`; el vídeo propi porta `video` com una
foto (`url`). El bloc de fitxer porta `file`, un PDF de la biblioteca, igual (`url`), i surt només
amb els PDF encesos (P-691). El butlletí i el contacte, amb el seu ajust encès (`switched_off`).
"""

import uuid
from dataclasses import dataclass, replace

from django.http import Http404
from django.template.loader import select_template
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from apps.activities import public as activities
from apps.core import business_settings, money

from . import blocks as catalog
from . import featured, library, media, news, video
from . import help as faq
from .models import ActivityPhoto, FaqTopic, MediaAsset

IMAGES = "website.public_images_enabled"
SWITCHES = {
    "newsletter": "website.newsletter_enabled",
    "contact_form": "website.contact_enabled",
    "file": media.PDF_SWITCH,
}
PHOTO_ONLY = {"image", "gallery", "carousel", "map"}  # sense foto, no pinten res


def switched_off(block: dict) -> bool:
    """El bloc no surt a la web perquè el seu interruptor és apagat (ENC-030). El vídeo propi, com
    les fotos; el de YouTube, amb el seu (CA-M07-25)."""
    kind = block["kind"]
    if kind == "video":
        key = IMAGES if block.get("source") == "own" else video.ENABLED
    else:
        key = IMAGES if kind in PHOTO_ONLY else SWITCHES.get(kind)
    return key is not None and not business_settings.get(key)


def addable(kind: str) -> bool:
    """El bloc es pot afegir a l'editor: surt a la web o només porta fotos (una pàgina es prepara
    abans d'encendre-les; el revisor ho diu)."""
    return (
        kind in PHOTO_ONLY
        or not switched_off({"kind": kind})
        or (kind == "video" and not switched_off({"kind": kind, "source": "own"}))
    )


@dataclass(frozen=True)
class Image:
    url: str
    alt_text: str
    width: int | None = None  # shortcut: sense mides fins que les desi la T-M07-07
    height: int | None = None
    focal_x: int = 50
    focal_y: int = 50
    credit: str = ""  # «Foto: autor» (T-M07-40, P-41), al `figcaption` del bloc
    ref: str = ""  # la clau de la biblioteca o `activitat-<n>`
    crop: str = ""  # el retall del bloc, com a `blocks.CROP`
    centre: str = "50-50"  # el punt central sobre la foto sencera, com a `blocks.FOCAL`
    camp: str = ""  # només a la vista prèvia
    author: str = ""  # buit si la foto porta un crèdit propi: la galeria l'afegeix tal qual


def _key(value):
    try:
        return uuid.UUID(value)
    except (TypeError, ValueError, AttributeError):
        return None


def _images(blocks) -> dict:
    """Les fotos que es poden publicar (RN-M07-05), en una sola consulta; cap amb
    `website.public_images_enabled` apagat (com les notícies)."""
    if not business_settings.get(IMAGES):
        return {}
    wanted = media.block_media_keys(blocks, public_only=True)
    keys = {_key(k) for k in wanted} - {None}
    found = MediaAsset.objects.filter(key__in=keys)
    images = {str(a.key): _image(a) for a in found if a.publishable}
    # Les fotos d'activitat (`activitat-<n>`, T-M07-30), si el 02 encara les dona com a publicables.
    for key in {k for k in wanted if catalog.activity_photo(k)}:
        photo = activities.publishable_photo(catalog.activity_photo(key))
        if photo is not None:
            images[key] = _photo(photo)
    return images


def _framed(images: dict, framing) -> dict:
    """Les fotos d'un bloc amb el retall i el punt central que hi té cada una (RN-M07-28)."""
    images = dict(images)
    for key, frame in (framing or {}).items():
        if key in images:
            images[key] = _frame(images[key], frame.get("crop", ""), frame.get("focal", ""))
    return images


def _frame(image: Image, crop: str, focal: str) -> Image:
    x, y = catalog.focal_point(focal) or (image.focal_x, image.focal_y)
    image = replace(image, crop=crop, centre=f"{x}-{y}", focal_x=x, focal_y=y)
    if not crop:
        return image
    left, top, width, height = catalog.crop_box(crop)
    # Del punt sobre la foto sencera al punt sobre el tros que es veu.
    return replace(
        image,
        url=f"{image.url}?w={crop}",
        focal_x=min(max(round((x - left) * 100 / width), 0), 100),
        focal_y=min(max(round((y - top) * 100 / height), 0), 100),
    )


def _spot(image: Image | None, field: str | None, position="") -> Image | None:
    """A la vista prèvia, la foto diu quina és i a quin camp del formulari va (ENC-161)."""
    if image is None or field is None:
        return image
    text = (' data-foto="{}" data-foto-camp="{}" data-foto-posicio="{}" data-foto-retall="{}"'
            ' data-foto-centre="{}"')  # fmt: skip
    marks = format_html(text, image.ref, field, position, image.crop, image.centre)
    return replace(image, camp=marks)


def _files(blocks) -> dict:
    """Els PDF publicables dels blocs de fitxer, amb els PDF encesos (RN-M07-19, P-691)."""
    keys = {_key(k) for k in media.block_file_keys(blocks, public_only=True)} - {None}
    if not keys or not business_settings.get(media.PDF_SWITCH):
        return {}
    found = MediaAsset.objects.filter(key__in=keys, content_type=media.PDF)
    return {str(a.key): _image(a) for a in found if a.publishable}


def _fields(schema: dict, data: dict, images: dict, prefix: str | None = None) -> dict:
    """Markdown convertit i fotos resoltes, amb el mateix nom de camp. `prefix` (només a la vista
    prèvia, ENC-159): `camp.<nom>` és l'atribut que diu quin camp del formulari s'escriu allà."""
    out = dict(data)
    if prefix is not None:
        out["camp"] = {n: format_html(' data-camp="{}{}"', prefix, n) for n in schema}
    for name, field in schema.items():
        value = data.get(name)
        if field.type == "md":
            out[name] = catalog.render_markdown(value, source=prefix is not None)
        elif field.type == "media" or name in ("video", "file"):  # com una foto: `url`
            out[name] = _spot(images.get(value), None if prefix is None else f"{prefix}{name}")
        elif field.type == "items" and isinstance(field.item, dict):
            out[name] = [
                _fields(field.item, item, images, None if prefix is None else f"{name}_{i}_")
                for i, item in enumerate(value or [])
            ]
        elif field.type == "items" and field.item.type == "media":  # galeria
            field_name = None if prefix is None else f"{prefix}{name}"
            out[name] = [_spot(images[k], field_name, i) for i, k in enumerate(value or [])
                         if k in images]  # fmt: skip
            # Un cop cada autor, sense mirar majúscules ni espais, la primera forma, en un sol
            # «Fotos: A, B i C» (T-M07-40b); després, els crèdits propis.
            authors, own = {}, {}
            for i in out[name]:
                text = (i.author or i.credit).strip()
                if text:
                    (authors if i.author else own).setdefault(text.casefold(), text)
            out["credits"] = [media.credits(list(authors.values()))] if authors else []
            out["credits"] += own.values()
    return out


def _image(asset) -> Image:
    return Image(reverse("website:media", args=[asset.key]), asset.alt_text,
                 ref=str(asset.key), focal_x=asset.focal_x, focal_y=asset.focal_y,
                 centre=f"{asset.focal_x}-{asset.focal_y}",
                 credit=media.credit(asset.author, asset.credit),
                 author="" if asset.credit else asset.author)  # fmt: skip


def _photo(photo) -> Image:
    """Una foto d'activitat del 02 (`PublicPhoto`), per la seva vista pública."""
    return Image(reverse("website:activity_photo", args=[photo.pk]), photo.alt_text,
                 ref=f"activitat-{photo.pk}",
                 credit=media.credit(photo.author), author=photo.author)  # fmt: skip


def activity_photos(pks) -> dict[int, Image]:
    """La foto de la biblioteca de cada activitat (ENC-178), si ara es pot publicar i les imatges
    són enceses."""
    if not business_settings.get(IMAGES):
        return {}
    rows = ActivityPhoto.objects.filter(activity_ref__in=pks).select_related("photo")
    return {row.activity_ref: _image(row.photo) for row in rows if row.photo.publishable}


def _activities(found) -> list[dict]:
    chosen = activity_photos([a.pk for a in found])
    return [_activity(a, chosen.get(a.pk)) for a in found]


def _activity(a, photo=None) -> dict:
    """Contracte amb DISSENY: només dades de l'activitat, cap nom de persona (RN-M07-21)."""
    # La triada a la biblioteca o, a les fetes, la primera publicable del 02 (P-683).
    if photo is None and a.photo and business_settings.get(IMAGES):
        photo = _photo(a.photo)
    return {"title": a.title, "url": reverse("activities:public_detail", args=[a.pk]),
            "start": a.starts_on, "kind_label": a.kind_label,
            "places_left": a.free_places if a.has_enrolment else None,
            "price": money.price(a.price_cents) if a.price_cents is not None else None,
            "photo": photo}  # fmt: skip


def _data(block: dict) -> dict:
    kind, count = block["kind"], block.get("count") or 0
    filters = block.get("filters") or {}
    if kind == "upcoming_activities":
        found = activities.public_list(
            kind=filters.get("type", ""), department=filters.get("department")
        )
        return {"items": _activities(found[:count])}
    if kind == "featured_activities":
        return {"items": _activities(featured.items())}
    if kind == "past_activities":
        # El detall públic d'una activitat acabada és «no trobat»: cap enllaç (revisió).
        done = activities.public_past_list(filters)[:count]
        return {"items": [{**a, "url": None} for a in _activities(done)]}
    if kind == "featured_trip":
        try:
            (activity,) = _activities([activities.get_activity(block.get("activity"))])
        except activities.NotFound:
            return {"activity": None, "items": []}
        return {"activity": activity, "items": [activity]}
    if kind == "recent_news":
        on = business_settings.get(IMAGES)
        return {"items": [
            {"title": n.title, "url": reverse("website:news_detail", args=[n.slug]),
             "date": n.date, "photo": _image(n.image) if on and n.image and n.image.publishable
             else None} for n in news.published()[:count]
        ]}  # fmt: skip
    if kind == "video":
        return video.youtube_context(block)
    if kind == "faq_topic":
        topic_id = block.get("topic")
        topic = FaqTopic.objects.filter(pk=topic_id).first() if topic_id else None
        entries = faq.published_entries(topic) if topic else []
        questions = [{"question": e.question, "answer": catalog.render_markdown(e.answer)}
                     for e in entries]  # fmt: skip
        return {"topic_name": topic.name if topic else "", "questions": questions}
    return {}


def _shown(block: dict, images: dict) -> bool:
    """Amb l'interruptor encès i, el PDF i el vídeo propi (RN-M07-26), si es poden publicar."""
    if block.get("hidden") or switched_off(block):
        return False
    if block["kind"] == "file":
        return block.get("file") in images
    if block["kind"] == "video" and block.get("source") == "own":
        return block.get("video") in images
    return True


def _render(blocks, page, images, prefix: str | None = None, column: int | None = None) -> str:
    """`column` (només a la vista prèvia, ENC-162): cada bloc d'aquella columna, dins d'un
    `data-dins` amb la columna i la posició."""
    parts = []
    for position, block in enumerate(blocks):
        kind = block["kind"]
        if not _shown(block, images):
            continue
        framed = _framed(images, block.get("framing"))
        context = _fields(catalog.CATALOG[kind], block, framed, prefix) | _data(block)
        if kind == "section":
            # A la vista prèvia, s'hi editen els blocs de dins, si la secció no és compartida.
            context["editable"] = opened = prefix is not None and not block.get("from_shared")
            context["columns"] = [
                _render(c, page, images, *((prefix, i) if opened else ()))
                for i, c in enumerate(block.get("columns") or [])
            ]
        template = select_template(
            [f"website/blocs/{kind}.html", f"website/blocs/_provisional/{kind}.html"]
        )
        html = template.render({"block": context, "page": page})
        if column is not None:
            html = format_html('<div data-dins="{}.{}">{}</div>', column, position, html)
        parts.append(html)
    return mark_safe("".join(parts))  # noqa: S308 (plantilles amb l'escapament automàtic)


def _session_url(key: str) -> str:
    return reverse("administration:website_photo", args=[key])


def _served(key: str) -> bool:
    if catalog.activity_photo(key):  # ja comprovada amb el 02 a `_images`
        return True
    try:
        media.public_asset(key)
    except Http404:
        return False
    return True


def render_blocks(blocks, page, *, preview: bool = False) -> str:
    """`blocks`: els d'una versió o els de l'esborrany, tal com es van desar. `preview`: cada bloc
    dins d'un `data-bloc` amb el seu número (clic per triar-lo, RN-M07-23)."""
    # Els compartits: la versió fixada en publicar; a la vista prèvia de l'esborrany, la vigent.
    original = catalog.upgrade_all(blocks)
    blocks = library.resolve(original, latest=preview)
    images = _images(blocks) | _files(blocks)
    if not preview:
        return _render(blocks, page, images)
    # Una foto de l'esborrany que la web pública encara no serveix, per la vista amb sessió
    # (T-M07-30): la vista prèvia només s'obre amb sessió i WP1a.
    images = {
        key: image if _served(key) else replace(image, url=_session_url(key))
        for key, image in images.items()
    }
    parts = []
    for index, block in enumerate(blocks):
        if original[index].get("kind") == "shared":
            block = {**block, "from_shared": True}
        html = _render([block], page, images, prefix="")
        if html:
            parts.append(format_html('<div data-bloc="{}">{}</div>', index, html))
    return mark_safe("".join(parts))  # noqa: S308 (cada part ja és segura)
