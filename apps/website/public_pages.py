"""Les pàgines publicades a la web pública i la portada `/` (T-M07-05; RN-M07-01, 02 i 04,
CA-M07-01, 04 i 27). Públiques declarades.

- `/<slug>/`: l'última versió d'una pàgina publicada, amb el renderitzador únic. L'adreça anterior
  d'una publicada fa una 301 cap a l'actual; un esborrany, una retirada o una que no existeix
  donen el mateix «no trobat».
- `/`: és l'inici de l'àrea del soci (`core:home`, amb sessió). Per a qui no en té, la pàgina
  publicada amb la plantilla «Portada», només amb `website.public_home_enabled` encès (D2,
  apagat d'inici, P-772); si no, com abans, l'entrada (el decideix el middleware de la sessió).
"""

from django.contrib.auth.decorators import login_not_required
from django.http import Http404, HttpResponsePermanentRedirect
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.core import business_settings

from . import csp, pages
from . import render as renderer
from .models import Page, Redirect

HOME_ENABLED = "website.public_home_enabled"


def _published():
    return Page.objects.filter(status=Page.Status.PUBLISHED)


def _show(request, page: Page):
    version = pages.current_version(page)
    content = renderer.render_blocks(version.blocks if version else [], page)
    return render(request, "website/page.html", {"page": page, "content": content})


@login_not_required
@require_GET
def page_view(request, slug):
    page = _published().filter(slug=slug).first()
    if page is not None:
        return _show(request, page)
    redirect = (
        Redirect.objects.filter(from_path=f"/{slug}/", page__status=Page.Status.PUBLISHED)
        .select_related("page")
        .first()
    )
    if redirect is None:
        raise Http404
    return HttpResponsePermanentRedirect(f"/{redirect.page.slug}/")


def home_page() -> Page | None:
    """La portada publicada: la primera amb la plantilla «Portada» per ordre del menú."""
    if not business_settings.get(HOME_ENABLED):
        return None
    return _published().filter(template=Page.Template.HOME).order_by("menu_order", "pk").first()


def public_home(request):
    """La portada per a qui no té sessió, o `None` (llavors, l'entrada com sempre). Mai per a una
    petició d'HTMX ni per a res que no sigui GET o HEAD."""
    if request.method not in ("GET", "HEAD") or request.headers.get("HX-Request"):
        return None
    page = home_page()
    return csp.public(_show)(request, page) if page else None
