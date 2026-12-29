"""Una foto pujada, neta de metadades: la fan servir els documents d'una llicència (RN-M06-29) i els
fitxers dels comentaris d'una activitat (ENC-146)."""

import io

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from PIL import Image, ImageOps

MAX_SIDE = 2000  # px del costat llarg: prou per llegir el document (mida tècnica)
# Mida original: un JPEG progressiu guarda tots els coeficients, encara que en surti reduït.
MAX_SOURCE_PIXELS = 60_000_000
MAX_PIXELS = 20_000_000  # imatge descodificada: més, i unes quantes alhora esgoten la memòria
JPEG = "image/jpeg"
PIL_FORMAT = {JPEG: "JPEG", "image/png": "PNG", "image/webp": "WEBP"}


def clean_photo(data: bytes, content_type: str) -> bytes:
    """La imatge sobre un full nou: cap metadada (EXIF, GPS, XMP, comentaris) no hi passa."""
    try:
        with Image.open(io.BytesIO(data), formats=[PIL_FORMAT[content_type]]) as source:
            if source.width * source.height > MAX_SOURCE_PIXELS:
                raise Image.DecompressionBombError
            # Un JPEG gran es descodifica ja reduït. La mida, proporcional: amb un quadrat, una foto
            # apaïsada no es reduiria.
            side = max(source.size)
            source.draft(None, tuple(max(1, n * MAX_SIDE // side) for n in source.size))
            if source.width * source.height > MAX_PIXELS:
                raise Image.DecompressionBombError
            image = ImageOps.exif_transpose(source).convert("RGBA")
    except Image.DecompressionBombError:
        raise ValidationError(
            _("La imatge és massa gran. Torna-la a fer amb menys resolució."), code="big"
        ) from None
    except Exception:  # un fitxer malmès fa fallar Pillow de moltes maneres (TypeError, struct…)
        raise ValidationError(_("No s'ha pogut llegir la imatge."), code="broken") from None
    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    page = Image.new("RGB", image.size, "white")
    page.paste(image, mask=image)
    return to_jpeg(page)


def to_jpeg(image) -> bytes:
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90)
    return out.getvalue()
