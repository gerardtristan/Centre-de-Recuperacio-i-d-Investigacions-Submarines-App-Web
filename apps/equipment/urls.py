"""Rutes del 03 a l'àrea personal (sessió obligatòria) i la de l'enllaç de convidat, pública i
declarada a la vista. Les d'administració són a `admin_urls.py`."""

from django.urls import path

from . import views_needs, views_price_rises

app_name = "equipment"

urlpatterns = [
    # ENC-150 (criteri 3): el participant canvia el material que va demanar.
    path(
        "socis/activitats/inscripcions/<int:pk>/material/",
        views_needs.change_needs_view,
        name="needs_change",
    ),
    # ENC-151 (b): el participant respon un preu que puja, des del seu compte o amb l'enllaç de
    # convidat (la credencial és l'enllaç de la sessió).
    path("socis/material/<int:pk>/preu/", views_price_rises.price_answer_view, name="price_answer"),
    path(
        "material/convidat/preu/",
        views_price_rises.guest_price_answer_view,
        name="guest_price_answer",
    ),
]
