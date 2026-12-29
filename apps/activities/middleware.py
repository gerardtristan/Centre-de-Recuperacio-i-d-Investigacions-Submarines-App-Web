"""Quina entrada del menú marca la pantalla d'una activitat (ENC-143): `request.nav_kind` en diu la
classe, «course» o «activity», i `accounts.navigation` la llegeix. Es fa aquí perquè cap vista,
d'aquest mòdul o d'un altre (material, marge), no se n'hagi de recordar."""

from django.utils.functional import SimpleLazyObject

from .models import Activity

# El nom del paràmetre de l'adreça que és una activitat. `pk` ho és en totes les rutes
# `activitats/<int:pk>/…` i en la del material típic d'una activitat.
ROUTES = ("activitats/<int:pk>/", "material/material-tipic-activitat/<int:pk>/")


def _activity_pk(match):
    if "activity_id" in match.kwargs:
        return match.kwargs["activity_id"]
    return match.kwargs.get("pk") if any(route in match.route for route in ROUTES) else None


class ActivityKindMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if "administration" in match.namespaces and (pk := _activity_pk(match)):
            # Només es consulta si el menú ho pregunta. No diu res de si l'activitat es pot veure.
            request.nav_kind = SimpleLazyObject(
                lambda: Activity.objects.filter(pk=pk).values_list("kind", flat=True).first()
            )
