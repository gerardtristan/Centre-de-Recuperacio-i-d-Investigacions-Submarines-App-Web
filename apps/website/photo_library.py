"""Biblioteca de fotos del club (ENC-178, decisions 134 i 141; RN-M07-29). Qui hi puja, ordena i
retira fotos té WP3; qui edita una pàgina, una notícia o una activitat només hi pot triar les que ja
es poden publicar.

**Ser aquí no vol dir que es pugui publicar.** Aquest mòdul no decideix mai si una foto surt a la
web: ho fan, cada cop, `MediaAsset.publishable` i les funcions de `media`."""

from django.contrib.postgres.aggregates import StringAgg
from django.http import Http404
from django.utils.translation import gettext as _

from apps.activities.permissions import MANAGE
from apps.core.listing import matches
from apps.core.permissions import has_perm

from . import media, news, pages
from .models import MediaAsset

PICKERS = (pages.PERMISSION, news.PERMISSION, MANAGE)  # WP1a, WP2 i AC7: trien, res més


def can_manage(account) -> bool:
    return has_perm(account, media.PERMISSION, write=True)


def can_pick(account) -> bool:
    return any(has_perm(account, code, write=True) for code in PICKERS)


def require_open(account) -> None:
    """Qui puja fotos (WP3) i qui en pot triar; la resta, «no trobat»."""
    if not (can_manage(account) or can_pick(account)):
        raise Http404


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
