"""«Fes-la servir a…» (ENC-178; RN-M07-29): posa una foto de la biblioteca en una pàgina, una
notícia o una activitat, sense tornar-la a pujar. Cada una, amb el seu permís i el seu servei.
Que la foto es pugui publicar es comprova aquí i cada vegada que després es publica o se serveix."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _

from apps.activities import photo_folders
from apps.core import audit
from apps.core.permissions import has_perm

from . import blocks as catalog
from . import editor, media, news, pages
from .models import ActivityPhoto, MediaAsset, NewsItem


def pages_for(account):
    return pages.editable(account)


def news_for(account):
    if not has_perm(account, news.PERMISSION, write=True):
        return NewsItem.objects.none()
    return NewsItem.objects.exclude(status=NewsItem.Status.RETIRED).order_by("-date", "-pk")


def check(ref: str) -> None:
    """RN-M07-05: ser a la biblioteca no vol dir que es pugui publicar."""
    if not media.usable(ref):
        raise ValidationError(media.NOT_PUBLISHABLE)


def _asset(ref: str) -> MediaAsset:
    check(ref)
    if catalog.activity_photo(ref):
        raise ValidationError(_("La foto d'una activitat només es pot posar en una pàgina."))
    return MediaAsset.objects.get(key=ref)


def in_page(request, ref: str, pk) -> tuple:
    """Un bloc d'imatge al final de l'esborrany, que es pot desfer a l'editor. Torna la pàgina i el
    número del bloc. No publica res."""
    page = get_object_or_404(pages_for(request.user), pk=pk)
    check(ref)
    draft, _before = editor.change(
        request, page, revision=None,
        compute=lambda blocks: editor.apply(
            blocks, "add", (len(blocks) - 1,), kind="image", photo={"ref": ref}
        ),
    )  # fmt: skip
    return page, len(draft.blocks) - 1


def in_news(actor, ref: str, pk) -> NewsItem:
    item = get_object_or_404(news_for(actor), pk=pk)
    return news.save_news(item, actor=actor, image=_asset(ref))


@transaction.atomic
def in_activity(actor, ref: str, pk):
    """AC7. El 07 només en desa la referència; la foto surt mentre l'activitat és a la web."""
    activity = get_object_or_404(photo_folders.targets(actor), pk=pk)
    asset = _asset(ref)
    ActivityPhoto.objects.update_or_create(activity_ref=activity.pk, defaults={"photo": asset})
    audit.record(media.ACTION_CHANGED, actor=actor, target=asset, field="activity", new=activity.pk)
    return activity


@transaction.atomic
def out_of_activity(actor, ref: str, pk):
    activity = get_object_or_404(photo_folders.manageable(actor), pk=pk)
    row = get_object_or_404(ActivityPhoto, activity_ref=activity.pk, photo__key=ref)
    audit.record(
        media.ACTION_CHANGED, actor=actor, target=row.photo, field="activity", old=activity.pk
    )
    row.delete()
    return activity
