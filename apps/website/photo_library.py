"""Biblioteca de fotos del club (ENC-178, decisions 134 i 141; RN-M07-29). Qui hi puja, ordena i
retira fotos té WP3; qui edita una pàgina, una notícia o una activitat només hi pot triar les que ja
es poden publicar.

**Ser aquí no vol dir que es pugui publicar.** Aquest mòdul no decideix mai si una foto surt a la
web: ho fan, cada cop, `MediaAsset.publishable` i les funcions de `media`."""

from django.contrib.postgres.aggregates import StringAgg
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.activities.permissions import MANAGE
from apps.core import audit
from apps.core.listing import matches
from apps.core.permissions import has_perm

from . import media, news, pages
from .models import MediaAsset, MediaFolder, MediaTag
from .photo_uses import uses

PICKERS = (pages.PERMISSION, news.PERMISSION, MANAGE)  # WP1a, WP2 i AC7: trien, res més
IN_USE = gettext_lazy(
    "Aquesta foto es fa servir. Mira on i marca la casella per confirmar que la vols retirar."
)


def can_manage(account) -> bool:
    return has_perm(account, media.PERMISSION, write=True)


def can_pick(account) -> bool:
    return any(has_perm(account, code, write=True) for code in PICKERS)


def require_open(account) -> None:
    """Qui puja fotos (WP3) i qui en pot triar; la resta, «no trobat»."""
    if not (can_manage(account) or can_pick(account)):
        raise Http404


def can_correct(account, asset: MediaAsset) -> bool:
    """RN-M07-28 (P-1378 B): la va pujar aquest compte, que encara pot editar alguna pàgina. Qui té
    WP3 ja ho canvia tot, amb `save`."""
    return asset.uploaded_by_id == account.pk and pages.editable(account).exists()


def visible(account):
    """Les fotos actives que el compte veu: amb WP3, totes; qui només en pot triar, les que ara es
    poden publicar."""
    require_open(account)
    photos = MediaAsset.objects.filter(
        status=MediaAsset.Status.ACTIVE, content_type__startswith="image/"
    )
    if can_manage(account):
        return photos
    return photos.filter(pk__in=[a.pk for a in photos if a.publishable])


def search(photos, text):
    """Les que porten cada paraula al text alternatiu, l'autor, la carpeta o una etiqueta."""
    found = MediaAsset.objects.annotate(tag_names=StringAgg("tags__name", " ")).filter(
        matches(text, "alt_text", "author", "folder__name", "tag_names")
    )
    return photos.filter(pk__in=found.values("pk"))


def people_text(photo) -> str:
    """Si s'hi veuen persones, si hi ha menors i si hi ha el consentiment. També val per a una
    foto d'una activitat."""
    if not (photo.shows_people or photo.shows_minors):
        return _("No s'hi veuen persones")
    if photo.shows_minors:
        yes, no = _("Hi surten menors, amb consentiment"), _("Hi surten menors, sense consentiment")
    elif photo.shows_minors is None:
        yes = _("Persones, amb consentiment; no diu si hi ha menors")
        no = _("Persones, sense consentiment; no diu si hi ha menors")
    else:
        yes, no = _("Persones, amb consentiment"), _("Persones, sense consentiment")
    return yes if photo.people_consent else no


@transaction.atomic
def add(uploaded, *, actor, tags=(), **details) -> MediaAsset:
    media.require(actor)
    asset = media.store(uploaded, actor=actor, allowed=media.WEB_IMAGE_TYPES, **details)
    _set_tags(asset, tags)
    return asset


@transaction.atomic
def save(asset: MediaAsset, *, actor, tags=(), **details) -> MediaAsset:
    """Canvia les dades. Un altre autor deixa de ser la persona de la plataforma d'abans (P-849)."""
    asset = media.update_details(asset, actor=actor, **_with_author_person(asset, details))
    _set_tags(asset, tags)
    return asset


def correct(asset: MediaAsset, *, actor, alt_text, author, licence_note) -> MediaAsset:
    """El que pot corregir qui la va pujar: res de persones, menors, consentiment ni carpeta."""
    if not can_correct(actor, asset):
        raise Http404
    details = {"alt_text": alt_text, "author": author, "licence_note": licence_note}
    return media.change_details(asset, actor=actor, **_with_author_person(asset, details))


def _with_author_person(asset, details) -> dict:
    changed = details.get("author", asset.author) != asset.author
    return {**details, "author_person": None} if changed else details


def _set_tags(asset, names) -> None:
    asset.tags.set(
        MediaTag.objects.get_or_create(name__iexact=name, defaults={"name": name})[0]
        for name in names
    )


def retire(asset: MediaAsset, *, actor, reason: str, confirmed: bool) -> MediaAsset:
    """Una foto que es fa servir no es retira sense confirmar-ho (`in_use`)."""
    media.require(actor)
    if not confirmed and uses([str(asset.key)], actor)[str(asset.key)]:
        raise ValidationError(IN_USE, code="in_use")
    return media.retire(asset, actor=actor, reason=reason)


def save_folder(folder: MediaFolder | None, name: str, *, actor) -> MediaFolder:
    media.require(actor)
    folder = folder or MediaFolder()
    folder.name = " ".join(name.split())
    folder.full_clean()
    folder.save()
    return folder


@transaction.atomic
def delete_folder(folder: MediaFolder, *, actor) -> None:
    """Les fotos es queden a la biblioteca, sense carpeta, i a les pàgines on surten."""
    media.require(actor)
    audit.record(media.ACTION_CHANGED, actor=actor, target=folder, field="name", old=folder.name,
                 details={"photos": folder.photos.count()})  # fmt: skip
    folder.delete()


@transaction.atomic
def move(photos, folder: MediaFolder | None, *, actor) -> dict[str, int | None]:
    """Mou les fotos a la carpeta (`None`: fora de totes) en una sola acció. Torna la carpeta
    d'abans de cada una que ha canviat, per desfer-ho amb `undo_move`."""
    media.require(actor)
    found = _lock(photos).exclude(folder=folder)
    before = {str(photo.key): photo.folder_id for photo in found}
    _put(before, folder and folder.pk, actor)
    return before


@transaction.atomic
def undo_move(before: dict[str, int | None], folder: int | None, *, actor) -> int:
    """Torna cada foto a la carpeta d'on venia. La que ja no és on la vam deixar no es toca: l'ha
    moguda algú altre. Si la carpeta ja no hi és, es queda sense."""
    media.require(actor)
    alive = set(MediaFolder.objects.values_list("pk", flat=True))
    still = [str(p.key) for p in _lock(MediaAsset.objects.filter(key__in=before, folder=folder))]
    origins = {}
    for key in still:
        origins.setdefault(before[key] if before[key] in alive else None, []).append(key)
    for origin, keys in origins.items():
        _put(dict.fromkeys(keys, folder), origin, actor)
    return len(still)


def _lock(photos):
    active = photos.filter(status=MediaAsset.Status.ACTIVE)
    return active.select_for_update(of=("self",)).order_by("pk")


def _put(before: dict, folder: int | None, actor) -> None:
    """Una sola consulta i una sola entrada al registre, siguin quantes siguin."""
    if before:
        MediaAsset.objects.filter(key__in=before).update(folder=folder)
        audit.record(media.ACTION_CHANGED, actor=actor, field="folder", old=before, new=folder)
