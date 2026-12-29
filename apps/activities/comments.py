"""Comentaris amb fitxers d'una activitat de medi ambient (ENC-146, decisió 134; RN-M02-68).

- **Qui el llegeix i n'obre els fitxers:** AC14, també amb «Cons.», i AC7 amb «Sí».
- **Qui comenta i adjunta:** AC14 o AC7 amb «Sí», abans o després de la data, si no és cancel·lada.
- **Qui retira un comentari:** AC14 amb «Sí», amb un motiu. Ja no el veu ningú ni se n'obren els
  fitxers, que no s'esborren.
- **Fitxers:** els formats de l'ajust VC-87, comprovats pel contingut (`files.validate_upload`) i
  xifrats (`core.files`, tipus `activity_file`). D'una foto se'n treu la ubicació. O es desa tot el
  comentari o res.
- **Al fil** també hi ha els documents d'abans (`research_documents`), amb el seu permís (AC14).
- Tot és intern: ni la web, ni la consulta «Medi ambient» (RN-M02-60), ni el fitxer CSV.
"""

import hashlib
import logging
import uuid
from pathlib import PurePath

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.db import IntegrityError, transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import audit, business_settings, files, photos
from apps.core.models import PrivateFile

from . import environment, research_documents
from .card_photos import strip_jpeg, strip_png
from .models import Activity, ActivityComment, ActivityCommentFile
from .permissions import ENVIRONMENT, MANAGE, can, require

logger = logging.getLogger(__name__)

PUBLISHED = "activities.comment.published"
WITHDRAWN = "activities.comment.withdrawn"
TYPES_KEY = "activities.comment_file_types"  # VC-87
MAX_FILES = 10  # per comentari: un límit tècnic, com el de `licences.documents`
# Un camp de Django treu els espais i rebutja un caràcter NUL, que PostgreSQL no admet.
_TEXT = forms.CharField(
    required=False, max_length=2000,
    error_messages={
        "max_length": gettext_lazy("El text és massa llarg (màxim, %(limit_value)s caràcters).")
    },
)  # fmt: skip


def _comments(account, activity) -> bool:
    return can(account, ENVIRONMENT, activity) or can(account, MANAGE, activity)


def can_see(account, activity) -> bool:
    return environment.is_environmental(activity) and (
        _comments(account, activity) or can(account, ENVIRONMENT, activity, write=False)
    )


def can_publish(account, activity) -> bool:
    return research_documents.can_attach(activity) and _comments(account, activity)


def can_open(account, file) -> bool:
    """La pantalla on es veu el fitxer (`files.register_access_check`)."""
    comment = _live().filter(files__file=file).first()
    return comment is not None and can_see(account, comment.activity)


def _live():
    return ActivityComment.objects.filter(withdrawn_at=None).select_related(
        "activity__outing_type", "author__person"
    )


def for_activity(activity):
    return _live().filter(activity=activity).prefetch_related("files__file")


def extensions() -> list[str]:
    return business_settings.get(TYPES_KEY)


def _check_open(activity, by) -> None:
    if not environment.is_environmental(activity) or not _comments(by, activity):
        raise Http404
    if not research_documents.can_attach(activity):
        raise ValidationError(_("L'activitat s'ha cancel·lat: ja no s'hi pot comentar."))


def publish(activity, *, by, text, uploads=(), submission=None, request=None) -> ActivityComment:
    """`submission`: la clau del formulari. Un segon enviament igual torna el comentari desat.

    Els fitxers es miren i es pugen abans de bloquejar l'activitat, perquè una inscripció no s'hagi
    d'esperar. Si després una comprovació falla, s'esborren. Amb qualsevol altre error, no: la base
    de dades pot haver confirmat el comentari encara que la resposta no arribi. Els que quedin
    sense cap registre els esborra `files.purge_orphan_files`."""
    _check_open(activity, by)
    text = _TEXT.clean(text)
    if not text:
        raise ValidationError(
            _("Escriu què hi adjuntes.") if uploads else _("Escriu el comentari.")
        )
    if len(uploads) > MAX_FILES:
        raise ValidationError(
            _("Hi pots adjuntar %(max)s fitxers com a màxim. La resta, en un altre comentari.")
            % {"max": MAX_FILES}
        )
    ready = _ready(uploads)
    key = _key(submission or uuid.uuid4(), activity, by, text, uploads)
    if saved := ActivityComment.objects.filter(submission=key).first():
        return saved
    stored = []
    try:
        with transaction.atomic():
            for number, (source, content_type, name) in enumerate(ready, 1):
                source.seek(0)
                stored.append(files.store(
                    source.read(), owner=by.person, kind=PrivateFile.Kind.ACTIVITY_FILE,
                    content_type=content_type,
                    download_name=f"comentari-{key.hex[:8]}-{number}{name.suffix.lower()}",
                ))  # fmt: skip
            # Mentre es pujaven, algú la pot haver cancel·lat o canviat de tipus, o haver
            # desactivat el compte.
            by.refresh_from_db(fields=["status"])
            _check_open(
                Activity.objects.select_for_update(of=("self",), no_key=True)
                .select_related("outing_type")
                .get(pk=activity.pk),
                by,
            )
            comment = ActivityComment.objects.create(
                activity=activity, text=text, author=by, submission=key
            )
            for file, (_source, _type, name) in zip(stored, ready, strict=True):
                ActivityCommentFile.objects.create(comment=comment, file=file, name=str(name))
            audit.record(
                PUBLISHED, actor=by, target=comment, request=request,
                details={"activity": activity.pk, "files": len(stored)},
            )  # fmt: skip
    except (ValidationError, Http404):
        _discard(stored)
        raise
    except IntegrityError:  # l'altre clic ha acabat abans: la clau és única
        _discard(stored)
        if saved := ActivityComment.objects.filter(submission=key).first():
            return saved
        raise
    return comment


def _discard(stored) -> None:
    for file in stored:
        try:
            storages["private"].delete(file.storage_key)
        except Exception:  # no ha de tapar l'error de debò
            logger.warning("No s'ha pogut esborrar un fitxer: ho farà `purge_orphan_files`.")


def _key(submission, activity, by, text, uploads) -> uuid.UUID:
    """La clau del formulari amb tot el que s'hi envia: des d'una pàgina antiga, un altre text o uns
    altres fitxers són un altre comentari."""
    digest = hashlib.sha256(repr((activity.pk, by.pk, text)).encode())
    for uploaded in uploads:
        digest.update(repr((uploaded.name, uploaded.size)).encode())
        for chunk in uploaded.chunks():
            digest.update(chunk)
    return uuid.uuid5(submission, digest.hexdigest())


def _ready(uploads) -> list:
    """El contingut per desar, el tipus i el nom de cada fitxer o, si algun no val, tots els errors
    alhora, cada un amb el nom. Una foto ja hi és neta; un document el refà `files.store`, amb la
    mateixa comprovació que ha passat aquí."""
    allowed, ready, errors = files.types_of(extensions()), [], []
    for uploaded in uploads:
        source, name = uploaded, PurePath(uploaded.name)
        try:
            content_type = files.validate_upload(uploaded, allowed=allowed)
            uploaded.seek(0)
            if content_type == "image/jpeg":
                source = ContentFile(strip_jpeg(uploaded.read()))
            elif content_type == "image/png":
                source = ContentFile(strip_png(uploaded.read()))
            elif content_type == "image/webp":  # es desa com a JPG
                source = ContentFile(photos.clean_photo(uploaded.read(), content_type))
                content_type, name = photos.JPEG, name.with_suffix(".jpg")
        except ValidationError as error:
            errors += [f"«{uploaded.name}»: {message}" for message in error.messages]
        else:
            ready.append((source, content_type, name))
    if errors:
        raise ValidationError(errors)
    return ready


@transaction.atomic
def withdraw(comment, *, by, reason: str, request=None) -> None:
    """AC14 amb «Sí». No s'esborra res."""
    require(by, ENVIRONMENT, comment.activity, request=request)
    reason = research_documents.REASON.clean(reason)
    if not ActivityComment.objects.filter(pk=comment.pk, withdrawn_at=None).update(
        withdrawn_at=timezone.now(), withdrawn_by=by, withdrawn_reason=reason
    ):
        raise ValidationError(_("Aquest comentari ja s'ha retirat."), code="withdrawn")
    audit.record(
        WITHDRAWN, actor=by, target=comment, reason=reason,
        details={"activity": comment.activity_id}, request=request,
    )  # fmt: skip
