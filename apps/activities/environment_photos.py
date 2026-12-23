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
- **Menors d'edat** (P-1050 B, decisió 128; ENC-024): si hi surten, la casella del consentiment no
  compta. Només es pot publicar si diu quines persones hi surten i totes tenen el consentiment
  d'imatges registrat (`core.consents`); es comprova en marcar-la i cada vegada que el 07 la
  demana. Si una d'elles el retira, la foto es retira sola. Canviar les persones la desmarca. Una
  foto amb persones pujada abans de demanar-ho (`shows_minors` buit) no es publica.
- **Retirar** amb motiu: la fila i el fitxer es queden (traça), però no surt ni s'obre.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, business_settings, consents, files
from apps.core.models import Consent, PrivateFile
from apps.members import services as people

from . import environment, permissions
from .card_photos import strip_jpeg, strip_png
from .models import EnvironmentalPhoto

SWITCH = "activities.environment_photos_enabled"
UPLOADED = "activities.environment_photo.uploaded"
MARKED = "activities.environment_photo.publishable"
RETIRED = "activities.environment_photo.retired"
REAUTHORISED = "activities.environment_photo.web_permission"
PEOPLE_CHANGED = "activities.environment_photo.people"
IMAGES = "images"  # el tipus del consentiment d'imatges (`consents.KINDS`)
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
    shows_minors=False, author_person=None, request=None,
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
        shows_people=bool(shows_people or shows_minors), shows_minors=bool(shows_minors),
        people_consent=bool(shows_people and people_consent and not shows_minors), uploaded_by=by,
    )  # fmt: skip
    audit.record(UPLOADED, actor=by, target=photo, details={"activity": activity.pk},
                 request=request)  # fmt: skip
    return photo


def _locked(photo, by):
    permissions.require(by, permissions.ENVIRONMENT)
    return EnvironmentalPhoto.objects.select_for_update().get(pk=photo.pk)


def named_people(photo) -> list:
    """Les persones que diu la foto, cadascuna amb si té el consentiment d'imatges registrat."""
    return [
        (person, consents.has_consent(person, IMAGES))
        for person in photo.people.order_by("last_name", "first_name", "pk")
    ]


def people_ok(photo) -> bool:
    """RN-M02-23: el consentiment de qui hi surt. Amb menors, el registrat de totes les persones
    que diu la foto (P-1050 B); si no en diu cap, no."""
    if photo.shows_minors:
        named = named_people(photo)
        return bool(named) and all(consent for _person, consent in named)
    return not photo.shows_people or (photo.people_consent and photo.shows_minors is False)


@transaction.atomic
def mark_publishable(photo, *, by, request=None) -> EnvironmentalPhoto:
    """CA-M02-22: sense autor, sense permís o amb persones sense consentiment, es rebutja."""
    photo = _locked(photo, by)
    if photo.status != EnvironmentalPhoto.Status.ACTIVE:
        raise ValidationError(_("Aquesta foto està retirada."))
    if not (photo.author.strip() and photo.usage_permission):
        raise ValidationError(_("Cal l'autor de la foto i el seu permís d'ús."))
    if not people_ok(photo):
        raise ValidationError(
            _("Hi surten menors d'edat: cal dir quines persones hi surten i que totes tinguin el "
              "consentiment d'imatges registrat.")
            if photo.shows_minors
            else _("Hi surten persones i no hi ha el seu consentiment, o la foto no diu si hi "
                   "surten menors d'edat.")
        )  # fmt: skip
    if not photo.publishable:
        photo.publishable = True
        photo.save(update_fields=["publishable"])
        audit.record(MARKED, actor=by, target=photo, field="publishable", old=False, new=True,
                     request=request)  # fmt: skip
    return photo


@transaction.atomic
def change_person(photo, person_pk, *, add: bool, by, request=None) -> EnvironmentalPhoto:
    """P-1050 B: hi afegeix o en treu una persona que hi surt. Al registre, pel seu identificador.
    Una foto ja marcada es desmarca: qui la publica ha de tornar a mirar qui hi surt."""
    photo = _locked(photo, by)
    if photo.status != EnvironmentalPhoto.Status.ACTIVE:
        raise ValidationError(_("Aquesta foto està retirada."))
    if not photo.shows_minors:
        raise ValidationError(_("Aquesta foto no diu que hi surtin menors d'edat."))
    person = people.selectable_person(person_pk)
    if person is None:
        raise ValidationError(_("Tria una persona activa de la plataforma."))
    if photo.people.filter(pk=person.pk).exists() == add:
        return photo
    if add:
        photo.people.add(person)
    else:
        photo.people.remove(person)
    audit.record(PEOPLE_CHANGED, actor=by, target=photo, field="people",
                 old=None if add else person.pk, new=person.pk if add else None,
                 request=request)  # fmt: skip
    if photo.publishable:
        photo.publishable = False
        photo.save(update_fields=["publishable"])
        audit.record(MARKED, actor=by, target=photo, field="publishable", old=True, new=False,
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
    return _retire(_locked(photo, by), by=by, reason=reason, request=request)


def _retire(photo, *, by, reason, request=None) -> EnvironmentalPhoto:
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


@transaction.atomic
def retire_with_person(person, *, by, reason: str, request=None) -> None:
    """P-1050 B: retira les fotos actives que diuen que hi surt la persona. Sense AC14: ho crida
    qui ja ha fet l'acció (retirar el consentiment o aprovar l'esborrat)."""
    photos = EnvironmentalPhoto.objects.select_for_update(of=("self",)).filter(
        people=person, status=EnvironmentalPhoto.Status.ACTIVE
    )
    for photo in photos:
        _retire(photo, by=by, reason=reason, request=request)


def on_consent_saved(sender, instance, created, **kwargs):
    """«Si se'n retira un, la foto es retira» (P-1050 B), a la mateixa transacció."""
    if (
        created
        and instance.action == Consent.Action.WITHDRAWN
        and instance.legal_text.kind in consents.IMAGE_KINDS  # ENC-043: també el de Cluber
    ):
        retire_with_person(
            instance.person,
            by=audit.system("consents"),
            reason=_("S'ha retirat el consentiment d'imatges d'una persona que hi surt."),
        )
