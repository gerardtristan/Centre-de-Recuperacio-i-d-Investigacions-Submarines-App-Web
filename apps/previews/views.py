"""Vistes de les pantalles «En construcció»: només GET, sense cap model, i només si es poden veure
(decorador `under_construction`: SHOW_UNDER_CONSTRUCTION o el permís P-90; si no, 404)."""

from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from apps.core.under_construction import under_construction

from .screens import discover


def screen_view(name, module):
    @under_construction
    def view(request):
        context = {"screen_title": module.TITLE, **getattr(module, "CONTEXT", {})}
        return render(request, f"previews/{name}.html", context)

    return view


@under_construction
def index(request):
    # Mateix espai de noms que l'índex: «previews» o «administration:previews».
    namespace = request.resolver_match.namespace
    screens, showcases = [], []
    for name, module in discover():
        target = showcases if getattr(module, "MOSTRARI", False) else screens
        target.append((reverse(f"{namespace}:{name}"), module.TITLE))
    # T-DX-303: des de l'administració, amb la capçalera «Administració» i el seu menú
    base = "base_admin.html" if namespace.startswith("administration") else "base.html"
    context = {"screens": screens, "showcases": showcases, "base_template": base}
    return render(request, "previews/index.html", context)


def moved(route):
    """La mostra que ja funciona porta a la pantalla de debò (ENC-165, ENC-166). A la zona de
    socis, «no trobat»: redirigir-hi diria on és l'administració."""

    @require_GET
    def view(request):
        if not request.resolver_match.namespace.startswith("administration"):
            raise Http404
        return redirect(route)

    return view


calendar_moved = moved("administration:activity_calendar")
