"""Fotos d'una sortida de medi ambient (T-M02-20; M02-6, M02-12; RN-M02-23; CA-M02-22).

La P-41 (autor, permís d'ús i drets d'imatge, junta) és oberta: per D2 és irreversible (imatges
de persones) i aquí hi ha l'opció **més conservadora**, darrere de l'interruptor
`activities.environment_photos_enabled`, **apagat**:
- **Qui:** AC14 per pujar, marcar i retirar; amb «Cons.» (la junta), només veure.
- **Què:** JPEG o PNG (`core.validate_upload`), sense metadades (EXIF, XMP, IPTC, comentaris i
  text del PNG; `card_photos.strip_*`), amb el permís d'ús de l'autor obligatori. Sense autor
  conegut, es desa el valor de l'ajust `website.unknown_author` (T-M02-57; P-41, decisió 110).
  Si l'autor és una persona de la plataforma, la foto s'hi lliga (`author_person`, P-849): en
  esborrar-ne les dades, el crèdit passa a l'autor desconegut (`privacy.anonymise`).
- **Com es desa:** xifrada a l'aplicació (`core.files`, tipus `environment_photo`, la clau que ja
  hi ha), mai amb adreça pública. Només l'obre la vista de fitxers amb AC14, amb registre, i
  amb l'interruptor encès; una foto retirada ja no s'obre.
- **Web** (P-845, decisió 111, provisional): el permís de l'autor diu que la foto es pot publicar
  a la web del club amb el seu nom de crèdit o, si no el vol, «Foto: <`website.unknown_author`>».
  Es desa quan (`web_permission_at`). Les fotos pujades amb el text antic («ús intern») no en
  tenen i no surten a la web fins que AC14 registra que l'autor ho ha tornat a autoritzar
  (`reauthorise`). El 02 no publica res (RN-M02-23); el 07 ho fa pel servei públic.
- **Retirar** amb motiu: la fila i el fitxer es queden (traça), però no surt ni s'obre.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings, files
from apps.core.models import PrivateFile
from apps.members import services as people

from . import environment, permissions
from .card_photos import strip_jpeg, strip_png
from .models import EnvironmentalPhoto

SWITCH = "activities.environment_photos_enabled"
UPLOADED = "activities.environment_photo.uploaded"
MARKED = "activities.environment_photo.publishable"
RETIRED = "activities.environment_photo.retired"
REAUTHORISED = "activities.environment_photo.web_permission"
# L'autor que es registra quan no se sap: un ajust del 07 (`website/0034`), el crèdit de la web.
UNKNOWN_AUTHOR = "website.unknown_author"
PHOTO_TYPES = frozenset({"image/jpeg", "image/png"})
_STRIP = {"image/jpeg": strip_jpeg, "image/png": strip_png}
_EXTENSION = {"image/jpeg": "jpg", "image/png": "png"}


def enabled(file=None) -> bool:
    """Apagat, cap foto no es puja ni s'obre, tampoc per l'adreça directa (`files.can_access`)."""
    if not business_settings.get(SWITCH):
        return False
    if file is None:
        return True
    return EnvironmentalPhoto.objects.filter(
        file=file, status=EnvironmentalPhoto.Status.ACTIVE
    ).exists()


def photos_for(activity):
    """Les fotos actives de la sortida (cap, si no té resultats)."""
    return EnvironmentalPhoto.objects.filter(
        result__activity=activity, status=EnvironmentalPhoto.Status.ACTIVE
    ).select_related("file")


@transaction.atomic
def upload(
    activity, uploaded, *, by, author, usage_permission, shows_people=False, people_consent=False,
    author_person=None, request=None,
) -> EnvironmentalPhoto:  # fmt: skip
    """`author_person` (P-849): l'autor, si és una persona de la plataforma; sense text d'autor,
    el crèdit és el seu nom d'ara."""
    permissions.require(by, permissions.ENVIRONMENT)
    if not enabled():
        raise ValidationError(_("Ara mateix no es poden pujar fotos de les sortides."))
    result = environment.results_for(activity)
    if result is None:
        raise ValidationError(_("Primer cal registrar els resultats de la sortida."))
    if author_person is not None and people.selectable_person(author_person.pk) is None:
        raise ValidationError(_("L'autor ha de ser una persona activa de la plataforma."))
    author = (author or "").strip() or (str(author_person) if author_person else "")
    author = author or business_settings.get(UNKNOWN_AUTHOR)
    if not author or not usage_permission:
        raise ValidationError(_("Cal l'autor de la foto i el seu permís d'ús."))
    content_type = files.validate_upload(uploaded, allowed=PHOTO_TYPES)
    uploaded.seek(0)
    content = _STRIP[content_type](uploaded.read())
    file = files.store(
        content, owner=by.person, kind=PrivateFile.Kind.ENVIRONMENT_PHOTO,
        content_type=content_type,
        download_name=f"sortida-{activity.pk}-foto.{_EXTENSION[content_type]}",
    )  # fmt: skip
    photo = EnvironmentalPhoto.objects.create(
        result=result, file=file, content_type=content_type, author=author[:120],
        author_person=author_person,
        usage_permission=True, web_permission_at=timezone.now(),
        shows_people=bool(shows_people),
        people_consent=bool(shows_people and people_consent), uploaded_by=by,
    )  # fmt: skip
    audit.record(UPLOADED, actor=by, target=photo, details={"activity": activity.pk},
                 request=request)  # fmt: skip
    return photo


def _locked(photo, by):
    permissions.require(by, permissions.ENVIRONMENT)
    return EnvironmentalPhoto.objects.select_for_update().get(pk=photo.pk)


@transaction.atomic
def mark_publishable(photo, *, by, request=None) -> EnvironmentalPhoto:
    """CA-M02-22: sense autor, sense permís o amb persones sense consentiment, es rebutja."""
    photo = _locked(photo, by)
    if photo.status != EnvironmentalPhoto.Status.ACTIVE:
        raise ValidationError(_("Aquesta foto està retirada."))
    if not (photo.author.strip() and photo.usage_permission):
        raise ValidationError(_("Cal l'autor de la foto i el seu permís d'ús."))
    if photo.shows_people and not photo.people_consent:
        raise ValidationError(_("Hi surten persones i no hi ha el seu consentiment."))
    if not photo.publishable:
        photo.publishable = True
        photo.save(update_fields=["publishable"])
        audit.record(MARKED, actor=by, target=photo, field="publishable", old=False, new=True,
                     request=request)  # fmt: skip
    return photo


@transaction.atomic
def reauthorise(photo, *, by, request=None) -> EnvironmentalPhoto:
    """P-845: l'autor d'una foto pujada amb el text antic ha autoritzat el text nou."""
    photo = _locked(photo, by)
    if photo.status != EnvironmentalPhoto.Status.ACTIVE:
        raise ValidationError(_("Aquesta foto està retirada."))
    if photo.web_permission_at is None:
        photo.web_permission_at = timezone.now()
        photo.save(update_fields=["web_permission_at"])
        audit.record(REAUTHORISED, actor=by, target=photo, field="web_permission_at", old=None,
                     new=photo.web_permission_at, request=request)  # fmt: skip
    return photo


@transaction.atomic
def retire(photo, *, by, reason: str, request=None) -> EnvironmentalPhoto:
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal el motiu de la retirada."))
    photo = _locked(photo, by)
    if photo.status == EnvironmentalPhoto.Status.RETIRED:
        return photo
    photo.status, photo.retired_reason, photo.publishable = (
        EnvironmentalPhoto.Status.RETIRED, reason, False,
    )  # fmt: skip
    photo.save(update_fields=["status", "retired_reason", "publishable"])
    audit.record(RETIRED, actor=by, target=photo, field="status",
                 old=EnvironmentalPhoto.Status.ACTIVE, new=photo.status, reason=reason,
                 request=request)  # fmt: skip
    return photo
