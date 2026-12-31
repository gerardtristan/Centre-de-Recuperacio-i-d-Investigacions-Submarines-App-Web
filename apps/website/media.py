"""Fotos i fitxers de la web (T-M07-07; P-M07-C, RN-M07-05 i 14; CA-M07-05; P-489).

- `upload`, `update_details` i `retire`: WP3 (`website.media`, «Sí») al servidor (catàleg i
  matriu inicial, T-M07-02). Qui edita una pàgina també hi puja fotos (`pages.upload_photo`,
  RN-M07-28), sense cap altre permís de la biblioteca; de les seves en corregeix `OWN_FIELDS`.
- `ensure_crops(blocks)`: els retalls que porten els blocs, com una mida més de cada foto.
- `check_publishable(keys)`: la crida `pages.publish_page`; cap foto en un bloc publicat sense
  autor, permís d'ús, text alternatiu i, si s'hi veuen persones, el consentiment. Una foto
  d'activitat (`activitat-<n>`, T-M07-30), només si el 02 encara la dona com a publicable.
- `public_asset(key)` i `open_content(asset)`: per a la vista pública declarada (P-489). Una foto
  retirada, o que no surt a la versió vigent de cap pàgina publicada ni a cap notícia publicada,
  és «no trobat» a la petició següent, sense cap memòria cau.

**Pujades (RN-M07-19; CA-M07-28; T-M07-07b i ENC-161):** JPEG, PNG i WebP (cap SVG; un HEIC es
rebutja i es demana en JPG, P-1374) i PDF, fins a `website.upload_max_mb`. El tipus surt del
contingut i l'extensió hi ha de correspondre (`core.files.validate_upload`); Pillow ha de poder
obrir la imatge com a aquest format i la torna a codificar, cosa que en treu l'EXIF, el GPS, els
comentaris i qualsevol altra metadada (la rotació de l'EXIF s'aplica abans). Un WebP es desa com a
JPEG o, si té transparència, com a PNG; d'un fitxer amb diverses imatges, només la principal. Es
desen també les mides en WebP de `RENDITION_WIDTHS` més petites que l'original. El
punt focal (`focal_x`, `focal_y`, en %) s'edita amb `update_details`. D'un PDF se'n treuen les
metadades (hi pot sortir el nom de qui l'ha fet), els adjunts i el JavaScript (`pdf_clean`, P-691 A
de la decisió 131), i la vista pública el serveix com a descàrrega. La pujada de PDF continua
darrere de `website.pdf_uploads_enabled`, apagat.
"""

import io
import logging
import subprocess  # noqa: S404 (només executa `pdf_clean`, sense cap argument de fora)
import sys
import uuid
import warnings

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.utils.text import get_text_list
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext, pgettext
from PIL import Image, ImageOps

from apps.activities import public as activities
from apps.core import audit, business_settings, files
from apps.core.models import Setting
from apps.core.permissions import has_perm
from apps.core.photos import PIL_FORMAT
from apps.members import services as people

from . import blocks as catalog
from . import pdf_clean
from .models import (
    ActivityPhoto,
    MediaAsset,
    NewsItem,
    Page,
    PageDraft,
    PageVersion,
    PatternVersion,
    SharedBlockVersion,
    Tutorial,
)

logger = logging.getLogger(__name__)

PERMISSION = "website.media"  # WP3
ACTION_CHANGED = "website.media_changed"
ACTION_RETIRED = "website.media_retired"
# RN-M07-19 (ENC-161, decisió 134; canvia la P-633): JPEG, PNG i WebP (cap SVG), i els PDF.
PDF = "application/pdf"
MP4 = "video/mp4"
HEIC = "image/heic"  # es reconeix per dir què cal fer, però no s'admet (P-1374)
WEB_IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
UPLOAD_TYPES = WEB_IMAGE_TYPES | {PDF}
MAX_MB_KEY = "website.upload_max_mb"
PDF_SWITCH = "website.pdf_uploads_enabled"  # apagat
PDF_SECONDS = 20  # límit tècnic: menys que els 30 s de gunicorn, que tallaria la petició
# P-41 (decisió 110): l'autor que es registra quan no se sap; el crèdit és «Foto: C.R.I.S.».
UNKNOWN_AUTHOR = "website.unknown_author"
MAX_MB_FALLBACK = 10  # shortcut: fins que el carril E creï la clau (`website/0011`); llavors fora
RENDITION_WIDTHS = (480, 960, 1600)  # format de les mides automàtiques, no un valor de negoci
CROPS_KEPT = 20  # límit tècnic: si una foto en té més, els que ningú no fa servir s'esborren
DETAIL_FIELDS = (
    "alt_text", "author", "author_person", "licence_note", "shows_people", "people_consent",
    "shows_minors", "credit", "focal_x", "focal_y", "folder",
)  # fmt: skip
# P-1378 B (decisió 142): el que corregeix qui la va pujar i no té WP3 (`photo_library.correct`).
OWN_FIELDS = ("alt_text", "author", "licence_note")
NOT_AN_IMAGE = gettext_lazy("El fitxer no és una imatge vàlida.")
HEIC_PHOTO = gettext_lazy(
    "Les fotos HEIC no es poden obrir aquí: desa-la com a JPG, o fes-ne una captura de pantalla, i "
    "torna-la a pujar."
)
NOT_A_PDF = gettext_lazy("Aquest PDF està malmès o no es pot llegir. Torna'l a desar i prova-ho.")
PDF_ENCRYPTED = gettext_lazy("Aquest PDF està protegit. Desa'n una còpia sense contrasenya.")
PDF_INLINE_PHOTO = gettext_lazy(
    "Aquest PDF porta una foto desada d'una manera que no deixa treure'n les dades amagades, com "
    "el lloc on s'ha fet. Obre'l, imprimeix-lo a PDF i puja la còpia."
)
PDF_TOO_COMPLEX = gettext_lazy(
    "Aquest PDF costa massa de processar. Prova de dividir-lo o de desar-lo amb menys detall."
)
NOT_PUBLISHABLE = gettext_lazy(
    "Una foto no té autor, permís d'ús o text alternatiu, s'hi veuen persones sense el seu "
    "consentiment o menors d'edat, o és retirada."
)


def unknown_author() -> str:
    return business_settings.get(UNKNOWN_AUTHOR)


def credit(author: str, own: str = "") -> str:
    """El crèdit d'una foto publicada (RN-M07-05): el seu, si en té, o «Foto: autor»."""
    return own or credits([author])


def credits(authors: list[str]) -> str:
    """«Foto: A» o, amb més d'un autor, «Fotos: A, B i C» (T-M07-40b)."""
    names = get_text_list(authors, pgettext("darrer element d'una llista", "i"))
    return ngettext("Foto: %(authors)s", "Fotos: %(authors)s", len(authors)) % {"authors": names}


def require(actor):
    if not has_perm(actor, PERMISSION, write=True):
        raise Http404


def upload(uploaded, *, actor, alt_text, shows_people, **details) -> MediaAsset:
    """Desa la foto. El text alternatiu és obligatori; l'autor, el permís i el consentiment es
    poden completar després, però sense ells no es pot publicar."""
    require(actor)
    return store(uploaded, actor=actor, alt_text=alt_text, shows_people=shows_people, **details)


def store_image(content: bytes, *, actor, alt_text, shows_people, **details) -> MediaAsset:
    """Una imatge que obté el servidor (la miniatura d'un vídeo, T-M07-23), amb la mateixa
    validació i neteja que una pujada. Demana WP3, com una pujada."""
    require(actor)
    name = "imatge.png" if content.startswith(b"\x89PNG") else "imatge.jpg"
    uploaded = SimpleUploadedFile(name, content)
    return store(uploaded, actor=actor, alt_text=alt_text, shows_people=shows_people, **details)


VIDEO_UPLOADS = "website.video_upload_enabled"
MP4_BRANDS = {b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"M4V "}


def upload_video(uploaded, *, actor, alt_text, shows_people, **details) -> MediaAsset:
    """RN-M07-26 i P-610: només MP4, comprovat pel contingut, i com a màxim
    `website.upload_max_mb`. Darrere de `website.video_upload_enabled`, apagat (P-687: les
    metadades d'un MP4, com el lloc, encara no se'n treuen)."""
    require(actor)
    if not business_settings.get(VIDEO_UPLOADS):
        raise ValidationError(_("La pujada de vídeos no està activada."))
    uploaded.seek(0)
    head = uploaded.read(12)
    if head[4:8] != b"ftyp" or head[8:12] not in MP4_BRANDS:
        raise ValidationError(_("Només es poden pujar vídeos MP4."))
    if uploaded.size > business_settings.get(MAX_MB_KEY) * 1024 * 1024:
        raise ValidationError(_("El vídeo és massa gran."))
    uploaded.seek(0)
    content = ContentFile(uploaded.read())
    return _save(content, MP4, {}, actor=actor, alt_text=alt_text,
                 shows_people=shows_people, **details)  # fmt: skip


def store(uploaded, *, actor, alt_text, shows_people, allowed=UPLOAD_TYPES, **details):
    """Comprova, neteja i desa el fitxer. No mira cap permís: ho ha de fer qui ho crida."""
    _check_size(uploaded)
    content_type = files.validate_upload(uploaded, allowed=allowed | {HEIC})
    if content_type == HEIC:
        raise ValidationError(HEIC_PHOTO, code="heic")
    if content_type == PDF and not business_settings.get(PDF_SWITCH):
        raise ValidationError(_("Ara mateix no es poden pujar PDF a la web."), code="type")
    uploaded.seek(0)
    data, renditions = uploaded.read(), {}
    if content_type == PDF:
        data = _clean_pdf(data)
    else:
        data, content_type, renditions = _reencode(data, content_type)
    return _save(ContentFile(data), content_type, renditions, actor=actor, alt_text=alt_text,
                 shows_people=shows_people, **details)  # fmt: skip


def _save(clean, content_type, renditions, *, actor, alt_text, shows_people, **details):
    unknown = set(details) - set(DETAIL_FIELDS)
    if unknown:
        raise ValueError(f"Camps desconeguts: {sorted(unknown)}")
    _check_author_person(details.get("author_person"))
    # P-849: amb l'autor lligat a una persona i sense text, el seu nom en el moment de pujar-la.
    if details.get("author_person") and not (details.get("author") or "").strip():
        details["author"] = str(details["author_person"])
    asset = MediaAsset(
        content_type=content_type,
        size_bytes=clean.size,
        alt_text=alt_text.strip(),
        shows_people=shows_people,
        uploaded_by=actor,
        **details,
    )
    asset.full_clean(exclude=["storage_key", "uploaded_by"])
    storage = storages["private"]
    saved = []
    try:
        asset.storage_key = storage.save(uuid.uuid4().hex, clean)
        saved.append(asset.storage_key)
        for width, content in renditions.items():
            saved.append(storage.save(uuid.uuid4().hex, ContentFile(content)))
            asset.renditions[str(width)] = saved[-1]
        asset.save()
    except Exception:
        for key in saved:
            storage.delete(key)
        raise
    return asset


def _check_size(uploaded) -> None:
    try:
        max_mb = business_settings.get(MAX_MB_KEY)
    except Setting.DoesNotExist:
        max_mb = MAX_MB_FALLBACK
    if uploaded.size > max_mb * 1024 * 1024:
        raise ValidationError(
            _("El fitxer supera la mida màxima de %(mb)s MB.") % {"mb": max_mb}, code="too_large"
        )


def _clean_pdf(data: bytes) -> bytes:
    """El PDF sense metadades, adjunts ni JavaScript (RN-M07-19), en un procés a part amb temps
    màxim. Un que té contrasenya, que no es pot llegir o que costa massa es rebutja."""
    try:
        done = subprocess.run(  # noqa: S603 (ordre fixa; el PDF hi va per l'entrada estàndard)
            [sys.executable, "-I", pdf_clean.__file__],
            input=data, capture_output=True, timeout=PDF_SECONDS, check=False,
        )  # fmt: skip
    except subprocess.TimeoutExpired:
        raise ValidationError(PDF_TOO_COMPLEX, code="too_complex") from None
    if done.returncode == pdf_clean.ENCRYPTED_EXIT:
        raise ValidationError(PDF_ENCRYPTED, code="encrypted")
    if done.returncode == pdf_clean.INLINE_PHOTO_EXIT:
        raise ValidationError(PDF_INLINE_PHOTO, code="inline_photo")
    if done.returncode or not done.stdout:
        logger.warning("PDF de la web rebutjat: el procés ha acabat amb %s", done.returncode)
        raise ValidationError(NOT_A_PDF, code="type")
    return done.stdout


def _reencode(data: bytes, content_type: str) -> tuple[bytes, str, dict[int, bytes]]:
    """La imatge codificada de nou, sense cap metadada, el tipus amb què es desa i les mides en
    WebP. Una imatge que Pillow no obre com al format detectat, o massa gran (bomba de
    descompressió: la mida es mira a la capçalera, abans de descodificar res), es rebutja."""
    fmt = PIL_FORMAT[content_type]
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=[fmt]) as source:
                source.load()
                icc = source.info.get("icc_profile")
                image = ImageOps.exif_transpose(source)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning):  # fmt: skip
        raise ValidationError(NOT_AN_IMAGE, code="type") from None
    # Pillow torna a escriure algunes metadades de `info` (el comentari del JPEG, l'XMP): fora totes
    # menys la transparència.
    image.info = {k: v for k, v in image.info.items() if k == "transparency"}
    if fmt == "WEBP":
        # Es desa en un format que també obren els programes i els correus antics (ENC-161).
        transparent = image.mode == "RGBA" and image.getextrema()[3][0] < 255
        fmt, content_type = ("PNG", "image/png") if transparent else ("JPEG", "image/jpeg")
        image = image if transparent else image.convert("RGB")
    out = io.BytesIO()
    options = {"icc_profile": icc} if icc else {}  # el perfil de color no és cap dada personal
    if fmt == "JPEG":
        options["quality"] = 90
    image.save(out, fmt, **options)
    renditions = {w: _webp(image, w) for w in RENDITION_WIDTHS if w < image.width}
    return out.getvalue(), content_type, renditions


def _webp(image, width: int) -> bytes:
    """La imatge en WebP, de `width` px d'amplada com a màxim."""
    if image.mode not in ("RGB", "RGBA"):
        alpha = "transparency" in image.info or "A" in image.mode
        image = image.convert("RGBA" if alpha else "RGB")
    copy = image.copy()
    copy.thumbnail((width, image.height), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    copy.save(out, "WEBP", quality=80)
    return out.getvalue()


@transaction.atomic
def ensure_crops(blocks) -> None:
    """RN-M07-28: fa els retalls dels blocs (ja validats) que encara no existeixen. Cada un és una
    mida més de la foto, amb el retall com a nom; l'original no es toca."""
    wanted = {}
    for block in catalog.walk(blocks):
        for key, frame in (block.get("framing") or {}).items():
            if frame.get("crop"):
                wanted.setdefault(key, set()).add(frame["crop"])
    if not wanted:
        return
    # Bloquejades fins que es desa l'esborrany: ningú no n'esborra un retall mentrestant.
    assets = MediaAsset.objects.select_for_update().filter(
        key__in=wanted, status=MediaAsset.Status.ACTIVE, content_type__in=WEB_IMAGE_TYPES
    )
    for asset in assets.order_by("pk"):
        missing = sorted(wanted[str(asset.key)] - set(asset.renditions))
        if missing:
            _add_crops(asset, missing)


def _add_crops(asset: MediaAsset, names: list[str]) -> None:
    storage = storages["private"]
    crops = [name for name in asset.renditions if catalog.crop_box(name)]
    unused = []
    if len(crops) + len(names) > CROPS_KEPT:
        unused = [asset.renditions.pop(name) for name in crops if not _crop_used(asset, name)]
    saved = []
    try:
        for name in names:
            saved.append(storage.save(uuid.uuid4().hex, ContentFile(_crop(asset, name))))
            asset.renditions[name] = saved[-1]
        asset.save(update_fields=["renditions"])
    except Exception:
        for key in saved:
            storage.delete(key)
        raise
    transaction.on_commit(lambda: [storage.delete(key) for key in unused])


def _crop(asset: MediaAsset, name: str) -> bytes:
    x, y, width, height = catalog.crop_box(name)
    with open_content(asset) as handle, Image.open(handle) as source:
        left, top = source.width * x // 100, source.height * y // 100
        right = max(source.width * (x + width) // 100, left + 1)
        bottom = max(source.height * (y + height) // 100, top + 1)
        return _webp(source.crop((left, top, right, bottom)), RENDITION_WIDTHS[-1])


def _crop_used(asset: MediaAsset, name: str) -> bool:
    """Surt en un esborrany, en alguna versió d'una pàgina, en un patró o en un bloc compartit."""
    stored = ((PageDraft, "blocks"), (PageVersion, "blocks"), (PatternVersion, "blocks"),
              (SharedBlockVersion, "block"))  # fmt: skip
    return any(
        model.objects.filter(
            **{f"{field}__icontains": f'"{name}"'}
        ).filter(**{f"{field}__icontains": str(asset.key)}).exists()
        for model, field in stored
    )  # fmt: skip


def _check_author_person(person) -> None:
    """P-849 i P-880 B: l'autora ha de ser una persona que es pot triar al selector (ni
    anonimitzada ni tècnica)."""
    if person is not None and people.selectable_person(person.pk) is None:
        raise ValidationError(_("L'autor ha de ser una persona activa de la plataforma."))


def _pk(value):
    return getattr(value, "pk", value)


def update_details(asset: MediaAsset, *, actor, **fields) -> MediaAsset:
    """Autor, permís, persones i consentiment, amb el valor anterior al registre (RN-M07-14)."""
    require(actor)
    return change_details(asset, actor=actor, **fields)


@transaction.atomic
def change_details(asset: MediaAsset, *, actor, **fields) -> MediaAsset:
    """Com `store`, no mira cap permís: ho ha de fer qui ho crida."""
    if set(fields) - set(DETAIL_FIELDS):
        raise ValueError(f"Camps no editables: {sorted(set(fields) - set(DETAIL_FIELDS))}")
    asset = MediaAsset.objects.select_for_update().get(pk=asset.pk)
    if asset.status == MediaAsset.Status.RETIRED:
        raise ValidationError(_("Una foto retirada no es pot canviar."))
    _check_author_person(fields.get("author_person"))
    before = {name: getattr(asset, name) for name in fields}
    for name, value in fields.items():
        setattr(asset, name, value)
    asset.full_clean()
    asset.save(update_fields=list(fields))
    # La persona de l'autor (P-849) va al registre pel seu identificador.
    changes = {name: (_pk(before[name]), _pk(getattr(asset, name))) for name in fields}
    audit.record_changes(ACTION_CHANGED, actor=actor, target=asset, changes=changes)
    return asset


@transaction.atomic
def retire(asset: MediaAsset, *, actor, reason: str) -> MediaAsset:
    """La treu de totes les pàgines a la petició següent (RN-M07-05). Amb motiu i registre."""
    require(actor)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal el motiu de la retirada."))
    asset = MediaAsset.objects.select_for_update().get(pk=asset.pk)
    if asset.status == MediaAsset.Status.RETIRED:
        return asset
    asset.status, asset.retired_reason = MediaAsset.Status.RETIRED, reason
    asset.save(update_fields=["status", "retired_reason"])
    audit.record(
        ACTION_RETIRED, actor=actor, target=asset, field="status",
        old=MediaAsset.Status.ACTIVE, new=asset.status, reason=reason,
    )  # fmt: skip
    return asset


def block_media_keys(blocks, *, public_only: bool = False) -> list[str]:
    """Claus de les fotos dels blocs (també dins de seccions i targetes), ja validats amb
    `blocks.validate`. `public_only`: sense els blocs amagats, que no surten a la web."""
    keys = []
    for block in catalog.walk(blocks, public_only=public_only):
        kind = block["kind"]
        if kind in ("image", "image_text", "map") and block.get("media"):
            keys.append(block["media"])
        elif kind in ("gallery", "carousel"):
            keys.extend(k for k in block.get("media") or [] if k)  # un forat de l'esborrany, no
        elif kind == "video":  # la miniatura i, si és un vídeo propi, el vídeo (RN-M07-26)
            keys += [k for k in (block.get("thumbnail"), block.get("video")) if k]
        elif kind == "project_cards":
            keys.extend(item["media"] for item in block.get("items") or [] if item.get("media"))
    return keys


def block_file_keys(blocks, *, public_only: bool = False) -> list[str]:
    """Claus dels PDF dels blocs de fitxer (catàleg de la 106), també dins de seccions; ja
    validats amb `blocks.validate`. Només poden ser PDF (`check_publishable(kind="file")`)."""
    return [
        block["file"]
        for block in catalog.walk(blocks, public_only=public_only)
        if block["kind"] == "file" and block.get("file")
    ]


def _as_uuids(keys) -> set[uuid.UUID]:
    try:
        return {uuid.UUID(key) for key in keys}
    except ValueError:
        raise ValidationError(NOT_PUBLISHABLE) from None


def check_publishable(keys, *, kind: str = "image") -> None:
    """Cada clau és publicable i del tipus del camp: `image` (imatges) o `file` (PDF)."""
    photos = {catalog.activity_photo(key) for key in keys} - {None}
    if any(activities.publishable_photo(pk) is None for pk in photos):
        raise ValidationError(NOT_PUBLISHABLE)
    wanted = _as_uuids(k for k in keys if not catalog.activity_photo(k))
    assets = MediaAsset.objects.filter(key__in=wanted)
    assets = assets.filter(content_type=PDF) if kind == "file" else assets.exclude(content_type=PDF)
    ok = {a.key for a in assets if a.publishable}
    if wanted - ok:
        raise ValidationError(NOT_PUBLISHABLE)


def usable(ref) -> bool:
    """La foto (de la biblioteca o `activitat-<n>`) es pot posar en un bloc: és publicable."""
    if catalog.activity_photo(ref):
        return activities.publishable_photo(catalog.activity_photo(ref)) is not None
    try:
        key = uuid.UUID(ref)
    except ValueError:
        return False
    asset = MediaAsset.objects.filter(key=key, content_type__startswith="image/").first()
    return asset is not None and str(key) == ref and asset.publishable


def _is_published(asset: MediaAsset) -> bool:
    """Surt en una notícia publicada, amb una activitat que és a la web o en un bloc visible de la
    versió vigent d'una pàgina publicada. Només es miren les versions que contenen el text de la
    clau, no totes."""
    if NewsItem.objects.filter(status=NewsItem.Status.PUBLISHED, image=asset).exists():
        return True
    if Tutorial.objects.filter(Q(image=asset) | Q(video=asset), published=True).exists():
        return True
    placed = ActivityPhoto.objects.filter(photo=asset).values_list("activity_ref", flat=True)
    if placed and activities.on_web(list(placed)):
        return True
    from .library import resolve  # una foto dins d'un bloc compartit (T-M07-20a)

    key = str(asset.key)
    mentions = Q(blocks__icontains=key)
    if SharedBlockVersion.objects.filter(block__icontains=key).exists():
        mentions |= Q(blocks__icontains='"shared"')
    candidates = PageVersion.objects.filter(mentions, page__status=Page.Status.PUBLISHED)
    for version in candidates.select_related("page"):
        latest = version.page.versions.order_by("-number").values_list("number", flat=True)[0]
        blocks = resolve(catalog.upgrade_all(version.blocks))
        visible = block_media_keys(blocks, public_only=True) + block_file_keys(
            blocks, public_only=True
        )
        if version.number == latest and key in visible:
            return True
    return False


def public_asset(key: str) -> MediaAsset:
    """CA-M07-05: només una foto publicable que surt en una pàgina publicada; si no, «no trobat»
    (el mateix si no existeix)."""
    try:
        wanted = uuid.UUID(str(key))
    except ValueError:
        raise Http404 from None
    asset = MediaAsset.objects.filter(key=wanted).first()
    if asset is None or not asset.publishable or not _is_published(asset):
        raise Http404
    return asset


def open_content(asset: MediaAsset, width: str = ""):
    """El contingut; amb `width`, la mida en WebP si n'hi ha (si no, l'original)."""
    key = asset.renditions.get(width) or asset.storage_key
    return storages["private"].open(key, "rb")


def content_size(asset: MediaAsset) -> int:
    return storages["private"].size(asset.storage_key)


def open_range(asset: MediaAsset, start: int, length: int):
    """Un lector del tros `[start, start + length)` de l'original (P-774) sense baixar el fitxer
    sencer: a Scaleway, un GET amb `Range` (`S3File` el baixaria tot en fer `seek`); en local,
    `seek`."""
    handle = storages["private"].open(asset.storage_key, "rb")
    s3_object = getattr(handle, "obj", None)
    if s3_object is not None:
        return s3_object.get(Range=f"bytes={start}-{start + length - 1}")["Body"]
    handle.seek(start)
    return handle
