"""Rutes del 03 a l'àrea personal (sessió obligatòria). Les d'administració són a
`admin_urls.py`."""

from django.urls import path

from . import views_needs

app_name = "equipment"

urlpatterns = [
    # ENC-150 (criteri 3): el participant canvia el material que va demanar.
    path(
        "socis/activitats/inscripcions/<int:pk>/material/",
        views_needs.change_needs_view,
        name="needs_change",
    ),
]
