"""SEO de la web pública (T-M07-24; addenda 106, RN-M07-18, CA-M07-27). Públiques declarades.

- `sitemap.xml`: només el que es publica (pàgines, notícies i tutorials) i les llistes públiques.
- `robots.txt`: tot es pot indexar fora del que no és contingut; l'entrada de l'administració no
  s'hi anomena (no se'n revela l'adreça).
- `/<slug>/`: l'adreça anterior d'una pàgina publicada respon amb una 301 cap a l'actual. La
  pàgina mateixa la servirà aquí la T-M07-05.
"""

from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.http import Http404, HttpResponse, HttpResponsePermanentRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from . import help, news
from .models import Page, Redirect


@login_not_required
@require_GET
def sitemap_view(request):
    paths = [reverse("website:news_list"), reverse("website:help")]
    published = Page.objects.filter(status=Page.Status.PUBLISHED)
    paths += [f"/{slug}/" for slug in published.values_list("slug", flat=True)]
    paths += [reverse("website:news_detail", args=[i.slug]) for i in news.published()]
    paths += [reverse("website:tutorial", args=[t.slug]) for t in help.published_tutorials()]
    urls = [settings.PUBLIC_SITE_URL + path for path in paths]
    return render(request, "website/sitemap.xml", {"urls": urls}, content_type="application/xml")


@login_not_required
@require_GET
def robots_view(request):
    lines = [
        "User-agent: *",
        "Disallow: /convidat/",
        "Disallow: /en-construccio/",
        f"Sitemap: {settings.PUBLIC_SITE_URL}{reverse('website:sitemap')}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


@login_not_required
@require_GET
def page_view(request, slug):
    """CA-M07-27: l'adreça anterior d'una pàgina publicada, 301 cap a la nova. Res més: «no
    trobat» (una retirada o un esborrany no revelen cap adreça)."""
    redirect = (
        Redirect.objects.filter(from_path=f"/{slug}/", page__status=Page.Status.PUBLISHED)
        .select_related("page")
        .first()
    )
    if redirect is None:
        raise Http404
    return HttpResponsePermanentRedirect(f"/{redirect.page.slug}/")
