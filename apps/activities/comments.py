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

import uuid
from pathlib import PurePath

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings, files, photos
from apps.core.models import PrivateFile

from . import environment, research_documents
from .card_photos import strip_jpeg, strip_png
from .models import Activity, ActivityComment, ActivityCommentFile
from .permissions import ENVIRONMENT, MANAGE, can, require

PUBLISHED = "activities.comment.published"
WITHDRAWN = "activities.comment.withdrawn"
TYPES_KEY = "activities.comment_file_types"  # VC-87
MAX_FILES = 10  # per comentari: un límit tècnic, com el de `licences.documents`
MAX_TEXT = 2000
MAX_REASON = 300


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


@transaction.atomic
def publish(activity, *, by, text, uploads=(), submission=None, request=None) -> ActivityComment:
    """`submission`: la clau del formulari. Un segon enviament igual torna el comentari desat."""
    if not environment.is_environmental(activity) or not _comments(by, activity):
        raise Http404
    # Bloquejada: un doble clic s'espera i troba el comentari que ha fet el primer.
    activity = (
        Activity.objects.select_for_update(of=("self",), no_key=True)
        .select_related("outing_type")
        .get(pk=activity.pk)
    )
    if not research_documents.can_attach(activity):
        raise ValidationError(_("L'activitat s'ha cancel·lat: ja no s'hi pot comentar."))
    text = (text or "").strip()
    if not text:
        raise ValidationError(
            _("Escriu què hi adjuntes.") if uploads else _("Escriu el comentari.")
        )
    if len(text) > MAX_TEXT:
        raise ValidationError(
            _("El text és massa llarg (màxim, %(max)s caràcters).") % {"max": MAX_TEXT}
        )
    if len(uploads) > MAX_FILES:
        raise ValidationError(
            _("Hi pots adjuntar %(max)s fitxers com a màxim. La resta, en un altre comentari.")
            % {"max": MAX_FILES}
        )
    if saved := ActivityComment.objects.filter(submission=submission).first():
        if (saved.activity_id, saved.author_id, saved.text) == (activity.pk, by.pk, text):
            return saved
        submission = None  # un text nou des d'una pàgina antiga: és un altre comentari
    content_types = _check(uploads)
    comment = ActivityComment.objects.create(
        activity=activity, text=text, author=by, submission=submission or uuid.uuid4()
    )
    for number, (uploaded, content_type) in enumerate(zip(uploads, content_types, strict=True), 1):
        _save(comment, number, uploaded, content_type, by)
    audit.record(
        PUBLISHED, actor=by, target=comment, request=request,
        details={"activity": activity.pk, "files": len(uploads)},
    )  # fmt: skip
    return comment


def _of_file(uploaded, error) -> list[str]:
    return [f"«{uploaded.name}»: {message}" for message in error.messages]


def _check(uploads) -> list[str]:
    """Els tipus dels fitxers o, si algun no val, tots els errors alhora, cada un amb el nom."""
    allowed, found, errors = files.types_of(extensions()), [], []
    for uploaded in uploads:
        try:
            found.append(files.validate_upload(uploaded, allowed=allowed))
        except ValidationError as error:
            errors += _of_file(uploaded, error)
    if errors:
        raise ValidationError(errors)
    return found


def _save(comment, number, uploaded, content_type, by) -> None:
    uploaded.seek(0)
    content, name = uploaded.read(), PurePath(uploaded.name)
    try:
        if content_type == "image/jpeg":
            content = strip_jpeg(content)
        elif content_type == "image/png":
            content = strip_png(content)
        elif content_type == "image/webp":  # es desa com a JPG
            content, content_type = photos.clean_photo(content, content_type), photos.JPEG
            name = name.with_suffix(".jpg")
        file = files.store(
            content, owner=by.person, kind=PrivateFile.Kind.ACTIVITY_FILE,
            content_type=content_type,
            download_name=f"comentari-{comment.pk}-{number}{name.suffix.lower()}",
        )  # fmt: skip
    except ValidationError as error:
        raise ValidationError(_of_file(uploaded, error)) from None
    ActivityCommentFile.objects.create(comment=comment, file=file, name=str(name))


@transaction.atomic
def withdraw(comment, *, by, reason: str, request=None) -> None:
    """AC14 amb «Sí». No s'esborra res."""
    require(by, ENVIRONMENT, comment.activity, request=request)
    reason = (reason or "").strip()
    if not reason or len(reason) > MAX_REASON:
        raise ValidationError(
            _("Cal el motiu de la retirada, de %(max)s caràcters com a màxim.")
            % {"max": MAX_REASON}
        )
    if not ActivityComment.objects.filter(pk=comment.pk, withdrawn_at=None).update(
        withdrawn_at=timezone.now(), withdrawn_by=by, withdrawn_reason=reason
    ):
        raise ValidationError(_("Aquest comentari ja s'ha retirat."))
    audit.record(
        WITHDRAWN, actor=by, target=comment, reason=reason,
        details={"activity": comment.activity_id}, request=request,
    )  # fmt: skip
