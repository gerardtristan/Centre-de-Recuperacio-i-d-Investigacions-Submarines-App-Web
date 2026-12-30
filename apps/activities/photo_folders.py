"""Les fotos d'una activitat a la biblioteca del 07, com una carpeta de només lectura (ENC-178,
decisió 134; RN-M07-29). El 02 en continua sent l'amo: aquí no es puja, es canvia ni es mou res.

- **Publicables** (`public.publishable_photos`, que ho torna a comprovar tot): les veu qui entra a
  la biblioteca.
- **Internes:** les altres fotos dels resultats, amb AC14, i les imatges dels comentaris, amb el
  permís del fil (`comments.can_see`). S'obren amb la vista de fitxers, que en deixa registre."""

import uuid
from dataclasses import dataclass

from django.db.models import Q
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

from . import comments, environment_photos, public, traits
from .models import Activity, ActivityCommentFile, EnvironmentalPhoto
from .permissions import ENVIRONMENT, MANAGE, can


@dataclass(frozen=True)
class FolderPhoto:
    name: str
    ref: str = ""  # `activitat-<n>`, si ara es pot publicar
    file: uuid.UUID | None = None  # el fitxer privat, si és interna
    comment: bool = False  # d'un comentari: no diu qui hi surt i no es publica mai
    shows_people: bool = False
    people_consent: bool = False
    shows_minors: bool | None = False

    @property
    def publishable(self) -> bool:
        return bool(self.ref)


def _sees_results(account) -> bool:
    return can(account, ENVIRONMENT, write=False)


def folders(account):
    """Les activitats amb alguna foto que el compte pot veure, de la més recent a la més antiga."""
    found = Q(pk__in=[])
    if environment_photos.enabled():
        photos = EnvironmentalPhoto.objects.filter(status=EnvironmentalPhoto.Status.ACTIVE)
        if _sees_results(account):
            found |= Q(pk__in=photos.values("result__activity"))
        else:
            marked = photos.filter(publishable=True).values("result__activity")
            found |= Q(pk__in=public._past(timezone.localdate()).filter(pk__in=marked).values("pk"))
    if _sees_results(account) or can(account, MANAGE):
        images = ActivityCommentFile.objects.filter(
            file__content_type__startswith="image/", comment__withdrawn_at=None
        )
        found |= traits.having("is_environmental") & Q(pk__in=images.values("comment__activity"))
    return Activity.objects.filter(found).order_by("-starts_on", "-pk")


def photos(account, activity) -> list[FolderPhoto]:
    """Les que el compte pot veure. shortcut: amb menors, el consentiment de cada persona es mira
    foto per foto, com a la web; una activitat en té poques."""
    shown = {photo.pk: photo.alt_text for photo in public.publishable_photos(activity)}
    results = _sees_results(account)
    rows = []
    for photo in environment_photos.photos_for(activity) if environment_photos.enabled() else ():
        ok = photo.pk in shown
        if ok or results:
            rows.append(FolderPhoto(
                name=shown.get(photo.pk) or _("Foto del %(day)s")
                % {"day": date_format(timezone.localtime(photo.uploaded_at), "d/m/Y")},
                ref=f"activitat-{photo.pk}" if ok else "",
                file=photo.file_id if results else None,
                shows_people=photo.shows_people, shows_minors=photo.shows_minors,
                people_consent=ok or (environment_photos.people_ok(photo)
                                      if photo.shows_minors else photo.people_consent),
            ))  # fmt: skip
    if comments.can_see(account, activity):
        files = ActivityCommentFile.objects.filter(
            comment__activity=activity, comment__withdrawn_at=None,
            file__content_type__startswith="image/",
        )  # fmt: skip
        rows += [FolderPhoto(name=file.name, file=file.file_id, comment=True) for file in files]
    return rows


def manageable(account):
    """Les activitats que el compte pot canviar (AC7)."""
    return Activity.objects.all() if can(account, MANAGE) else Activity.objects.none()


def targets(account):
    """On el compte pot posar una foto de la biblioteca: les activitats que surten a la web o que
    hi poden sortir, també en esborrany, de la més recent a la més antiga."""
    found = manageable(account).filter(traits.having("on_web"))
    return found.exclude(status=Activity.Status.CANCELLED).order_by("-starts_on", "-pk")


def titles(pks) -> dict[int, str]:
    return dict(Activity.objects.filter(pk__in=pks).values_list("pk", "title"))
