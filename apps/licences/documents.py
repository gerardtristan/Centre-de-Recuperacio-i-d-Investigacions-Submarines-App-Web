"""Documents d'una llicència i còpia del DNI (ENC-134; RN-M06-29; LC12 i C2).

- **Qui:** el titular, amb el seu compte personal, i qui té LC12. El document d'identitat demana, a
  més, C2. El representant d'un menor no hi té accés, com a la resta del 06: el puja la secretaria.
- **Què:** una foto (JPEG, PNG o WebP) o un PDF, comprovat pel contingut. La foto es torna a
  codificar sempre com a JPEG, sense metadades i amb el costat llarg de `MAX_SIDE` px com a màxim.
  El PDF es desa tal qual, com els de les titulacions: netejar-lo trencaria la signatura d'un
  justificant. Un HEIC no es pot obrir amb el que hi ha instal·lat, i es rebutja.
- **Document d'identitat:** només una foto i mentre el tràmit la demana (`identity_requested`).
  Se serveix sempre amb la marca d'aigua, que no es desa: sense marca no surt.
- **Com es desa:** xifrat (`core.files`, tipus `licence_document`). Només s'obre amb
  `open_document`, que deixa registre; la vista general de fitxers privats no l'obre mai.
- **Conservació** (`purge_expired`, cada dia): el d'identitat, quan el tràmit ja no el demana o al
  cap de `licences.identity_copy_days`; els altres, `licences.document_retention_months` mesos
  després que caduqui la llicència. En acabar el tràmit, `close_identity` ho fa al moment.
"""

import datetime
import io
import logging

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _
from PIL import Image, ImageDraw, ImageFont, ImageOps

from apps.accounts.models import Account
from apps.core import audit, business_settings, files
from apps.core.models import Person, PrivateFile
from apps.core.permissions import effective_permissions, has_perm

from .dates import add_months
from .models import IN_PROGRESS, Licence, LicenceAttachment, LicenceDocumentType

PERMISSION = "licences.documents"  # LC12
IDENTITY_FIELD = "members.field.identity"  # C2
RETENTION_KEY = "licences.document_retention_months"  # VC-82
IDENTITY_DAYS_KEY = "licences.identity_copy_days"  # VC-83
FILING_KEY = "activities.filing_identity_copy"  # VC-84
ACTION_UPLOADED = "licences.document_uploaded"
ACTION_REMOVED = "licences.document_removed"
SYSTEM = audit.system("licences.purge_documents")
Removal = LicenceAttachment.Removal

MAX_SIDE = 2000  # px del costat llarg: prou per llegir el document (mida tècnica)
# Mida original: un JPEG progressiu guarda tots els coeficients, encara que en surti reduït.
MAX_SOURCE_PIXELS = 60_000_000
MAX_PIXELS = 20_000_000  # imatge descodificada: més, i unes quantes alhora esgoten la memòria
# Quants documents desats alhora, com a màxim (P-1284): per llicència i, a part, del d'identitat.
MAX_FILES = 10
MAX_IDENTITY = 2  # el davant i el darrere
JPEG = "image/jpeg"
_PIL_FORMAT = {JPEG: "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
_FONT = settings.BASE_DIR / "static/fonts/source-sans-3/SourceSans3-Semibold.ttf.woff2"

logger = logging.getLogger(__name__)


def may(account, person, *, identity: bool, write: bool = False, permissions=None) -> bool:
    if not isinstance(account, Account) or not account.is_active:
        return False
    if account.kind == Account.Kind.PERSONAL:
        return account.person_id == person.pk
    if permissions is None:
        permissions = effective_permissions(account)
    return has_perm(account, PERMISSION, person, write=write, permissions=permissions) and (
        not identity or has_perm(account, IDENTITY_FIELD, person, permissions=permissions)
    )


def live():
    """Els documents que encara tenen el fitxer."""
    return LicenceAttachment.objects.filter(file__isnull=False).select_related(
        "document_type", "file", "licence__person", "licence__licence_type", "filing__person"
    )


def _of(target):
    return {"licence" if isinstance(target, Licence) else "filing": target}


def identity_requested(target) -> bool:
    """El tràmit demana ara la còpia del DNI? `target`: una llicència o una tramitació del 02."""
    if isinstance(target, Licence):
        asked = target.status in IN_PROGRESS and target.licence_type.requires_identity_copy
    else:
        asked = (
            target.kind == target.Kind.HOMOLOGATION
            and target.status in target.OPEN
            and bool(business_settings.get(FILING_KEY))
        )
    return asked and target.person.status == Person.Status.ACTIVE


def missing_identity(targets) -> set[int]:
    """«Falta la còpia del DNI»: de quins tràmits, tots llicències o tots homologacions. Un cop
    enviat a la federació ja no falta, però encara s'hi pot pujar, per si la torna a demanar."""
    asked = [
        target for target in targets
        if target.status != target.Status.FILED and identity_requested(target)
    ]  # fmt: skip
    if not asked:
        return set()
    (name,) = _of(asked[0])
    copies = live().filter(document_type__is_identity=True, **{f"{name}__in": asked})
    return {target.pk for target in asked} - set(copies.values_list(name, flat=True))


def identity_missing(target) -> bool:
    return bool(missing_identity([target]))


def uploadable_types(account, target):
    """Els tipus de document que el compte pot pujar ara en aquest tràmit."""
    person, wanted = target.person, []
    if person.status == Person.Status.ACTIVE:
        if isinstance(target, Licence) and may(account, person, identity=False, write=True):
            wanted.append(False)
        if identity_requested(target) and may(account, person, identity=True, write=True):
            wanted.append(True)
    # El d'identitat, encara que el tipus sigui inactiu: el mateix criteri que `upload`.
    return LicenceDocumentType.objects.filter(
        Q(active=True) | Q(is_identity=True), is_identity__in=wanted
    ).order_by("-is_identity", "pk")


def shown(account, person, **where) -> list[dict]:
    """Els documents de la persona que el compte pot veure (`where`: d'una llicència o d'una
    homologació), també els que ja no tenen fitxer: diuen quan i per què es va esborrar."""
    personal = account.kind == Account.Kind.PERSONAL
    perms = {} if personal else effective_permissions(account)  # un cop, no per document
    allowed = [
        kind for kind in (False, True) if may(account, person, identity=kind, permissions=perms)
    ]
    found = (
        LicenceAttachment.objects.filter(document_type__is_identity__in=allowed, **where)
        .select_related(
            "document_type", "file", "licence__person", "licence__licence_type",
            "filing__person", "uploaded_by__person",
        )
        .order_by("-uploaded_at", "-pk")
    )  # fmt: skip
    today = timezone.localdate()
    return [
        {
            "attachment": row,
            "by_holder": row.uploaded_by.kind == Account.Kind.PERSONAL,
            "can_open": row.file_id and not (row.document_type.is_identity and _due(row, today)),
            "can_withdraw": row.file_id and _may_withdraw(account, row, permissions=perms),
        }
        for row in found
    ]


def _clean_photo(data: bytes, content_type: str) -> bytes:
    """La imatge sobre un full nou: cap metadada (EXIF, GPS, XMP, comentaris) no hi passa."""
    try:
        with Image.open(io.BytesIO(data), formats=[_PIL_FORMAT[content_type]]) as source:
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
    return _jpeg(page)


def _jpeg(image) -> bytes:
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90)
    return out.getvalue()


def _watermarked(data: bytes, text: str) -> bytes:
    """El text, en diagonal i repetit per tota la imatge: no es pot retallar."""
    with Image.open(io.BytesIO(data), formats=["JPEG"]) as image:
        side = int((image.width**2 + image.height**2) ** 0.5) + 1
        font = ImageFont.truetype(_FONT, max(12, max(image.size) // 28))
        layer = Image.new("RGBA", (side, side), (255, 255, 255, 0))
        draw = ImageDraw.Draw(layer)
        width, step = int(font.getlength(text)) + font.size * 2, font.size * 4
        for row, y in enumerate(range(0, side, step)):
            for x in range(-(row % 2) * width // 2, side, width):
                draw.text((x, y), text, font=font, fill=(0, 0, 0, 110),
                          stroke_width=1, stroke_fill=(255, 255, 255, 110))  # fmt: skip
        layer = layer.rotate(30, resample=Image.Resampling.BICUBIC)
        left, top = (side - image.width) // 2, (side - image.height) // 2
        layer = layer.crop((left, top, left + image.width, top + image.height))
        page = image.convert("RGB")
        page.paste(layer, mask=layer)
    return _jpeg(page)


def _read(uploaded, *, identity: bool) -> tuple[bytes, str]:
    content_type = files.validate_upload(uploaded)
    if content_type == "image/heic":
        raise ValidationError(
            _("Les fotos HEIC no es poden obrir aquí: desa-la com a JPG, o fes-ne una captura de "
              "pantalla, i torna-la a pujar."),
            code="heic",
        )  # fmt: skip
    if identity and content_type not in _PIL_FORMAT:
        raise ValidationError(_("Del document d'identitat, puja'n una foto (JPG, PNG o WebP)."),
                              code="type")  # fmt: skip
    uploaded.seek(0)
    data = uploaded.read()
    if content_type in _PIL_FORMAT:
        return _clean_photo(data, content_type), JPEG
    return data, content_type


@transaction.atomic
def upload(target, document_type, uploaded, *, by, request=None) -> LicenceAttachment:
    """Desa un document d'una llicència o, si és el d'identitat, també d'una homologació."""
    # Bloquejats: si s'esborren les dades de la persona o acaba el tràmit alhora, res no hi entra
    # tard. La persona, primer: el mateix ordre que `anonymise_person`.
    person = Person.objects.select_for_update(no_key=True).get(pk=target.person_id)
    target = type(target)._base_manager.select_for_update().get(pk=target.pk)
    document_type = LicenceDocumentType.objects.get(pk=document_type.pk)
    identity = document_type.is_identity
    if person.status != Person.Status.ACTIVE or not may(by, person, identity=identity, write=True):
        raise Http404
    if identity and not identity_requested(target):
        raise ValidationError(_("Aquest tràmit no demana cap còpia del document d'identitat."))
    # El d'identitat, encara que el tipus sigui inactiu: si el tràmit el demana, s'ha de poder dur.
    if not identity and not (document_type.active and isinstance(target, Licence)):
        raise ValidationError(_("Aquest tipus de document no es pot pujar aquí."))
    limit = MAX_IDENTITY if identity else MAX_FILES
    saved = live().filter(**_of(target), document_type__is_identity=identity)
    if len(saved) >= limit:
        if any(_may_withdraw(by, row) for row in saved):
            message = _("Ja n'hi ha %(n)s, el màxim: retira'n un abans de pujar-ne cap més.")
        else:
            message = _("Ja n'hi ha %(n)s, el màxim: demana a la secretaria que en retiri un.")
        raise ValidationError(message % {"n": limit})
    content, content_type = _read(uploaded, identity=identity)
    extension = "jpg" if content_type == JPEG else "pdf"
    file = files.store(
        content, owner=person, kind=PrivateFile.Kind.LICENCE_DOCUMENT, content_type=content_type,
        download_name=f"document-{target.pk}-{document_type.pk}.{extension}",
    )  # fmt: skip
    attachment = LicenceAttachment.objects.create(
        **_of(target), document_type=document_type, file=file, uploaded_by=by
    )
    audit.record(ACTION_UPLOADED, actor=by, target=attachment, details=_details(attachment),
                 request=request)  # fmt: skip
    return attachment


def _details(attachment) -> dict:
    return {
        "licence": attachment.licence_id,
        "filing": attachment.filing_id,
        "document_type": attachment.document_type_id,
    }


def can_open_file(file) -> bool:
    """La condició de la vista general de fitxers privats (`files.register_access_guard`): mai. Allà
    no hi ha C2 ni marca d'aigua: només s'obren amb `open_document`."""
    return False


def open_document(account, attachment, *, request=None) -> tuple[bytes, PrivateFile]:
    """El contingut, amb la marca d'aigua si és el d'identitat; cada obertura, al registre."""
    attachment = live().filter(pk=attachment.pk).first()
    if attachment is None:
        raise Http404
    identity, file = attachment.document_type.is_identity, attachment.file
    if not may(account, attachment.target.person, identity=identity):
        raise Http404
    # Una còpia que ja s'hauria d'haver esborrat no s'obre, encara que la tasca no hagi corregut.
    if identity and _due(attachment, timezone.localdate()):
        raise Http404
    audit.record(
        audit.Action.FILE_OPENED, actor=account, target=file,
        details={"kind": file.kind, "attachment": attachment.pk, "identity": identity},
        request=request,
    )  # fmt: skip
    content = files.read_decrypted(file)
    if identity:
        content = _watermarked(content, (
            _("Només per a la tramitació de la llicència") if attachment.licence_id
            else _("Només per a la tramitació de l'homologació")
        ))  # fmt: skip
    return content, file


def _may_withdraw(account, attachment, *, permissions=None) -> bool:
    identity, person = attachment.document_type.is_identity, attachment.target.person
    if not may(account, person, identity=identity, write=True, permissions=permissions):
        return False
    personal = account.kind == Account.Kind.PERSONAL
    return not personal or identity or attachment.uploaded_by_id == account.pk


def withdraw(attachment, *, reason: str, by, request=None) -> None:
    """Retira un document, amb motiu, i n'esborra el fitxer: qui té LC12, o el titular si el va
    pujar amb el seu compte o és el seu document d'identitat."""
    if not _may_withdraw(by, attachment):
        raise Http404
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal el motiu de la retirada."))
    if not _remove(attachment, Removal.WITHDRAWN, by=by, reason=reason, request=request):
        raise ValidationError(_("Aquest document ja no hi és."))


@transaction.atomic(durable=True)  # el fitxer no torna si una transacció de fora es desfà
def _remove(attachment, cause, *, by=None, reason="", request=None) -> bool:
    """Esborra el fitxer i deixa la fila amb qui, quan i per què. `by`: un compte, un actor del
    registre (una tasca) o buit, la tasca diària."""
    row = live().select_for_update(of=("self",)).filter(pk=attachment.pk).first()
    if row is None:
        return False
    file, row.file = row.file, None
    row.removal, row.removal_reason = cause, reason
    row.removed_by = by if isinstance(by, Account) else None
    row.removed_at = timezone.now()
    row.save()
    audit.record(ACTION_REMOVED, actor=by or SYSTEM, target=row, reason=reason,
                 details={**_details(row), "cause": str(cause)}, request=request)  # fmt: skip
    files.destroy(file, actor=by or SYSTEM)  # si falla, es desfà tot i es torna a provar
    return True


def _due(attachment, today: datetime.date) -> str | None:
    """Per què s'ha d'esborrar ja, o `None`."""
    uploaded_on = timezone.localdate(attachment.uploaded_at)
    if attachment.document_type.is_identity:
        if not identity_requested(attachment.target):
            return Removal.COMPLETED
        days = datetime.timedelta(days=business_settings.get(IDENTITY_DAYS_KEY))
        return Removal.EXPIRED if uploaded_on + days <= today else None
    # Sense caducitat coneguda (RN-M06-24), o pujat quan ja havia caducat, des de la pujada.
    start = max(filter(None, (attachment.licence.expires_on, uploaded_on)))
    expired = add_months(start, business_settings.get(RETENTION_KEY)) < today
    return Removal.EXPIRED if expired else None


def _purge(attachments, today, *, by=None) -> int:
    count = 0
    for attachment in attachments:
        try:
            cause = _due(attachment, today)
            count += bool(cause) and _remove(attachment, cause, by=by)
        except Exception:  # una que falla no atura les altres: es torna a provar l'endemà
            logger.exception("No s'ha pogut esborrar el document de llicència %s.", attachment.pk)
    return count


def purge_expired(today=None) -> int:
    """La tasca diària. Torna quants documents ha esborrat."""
    return _purge(live(), today or timezone.localdate())


def close_identity(target, *, by=None) -> None:
    """El tràmit s'ha acabat (vigent, resolt, cancel·lat, rebutjat o no tramitat a temps): la còpia
    del DNI s'esborra tot seguit. Si falla, el tràmit no se'n ressent i ho fa la tasca diària."""
    copies = live().filter(**_of(target), document_type__is_identity=True)
    transaction.on_commit(lambda: _purge(copies, timezone.localdate(), by=by), robust=True)
