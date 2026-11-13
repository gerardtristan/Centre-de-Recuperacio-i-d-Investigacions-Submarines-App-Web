"""Rutes públiques i de l'àrea personal del 02 (T-M02-08, T-M02-11 i T-M02-22). Les
d'administració són a `admin_urls.py`."""

from django.urls import path

from .views import personal, public

app_name = "activities"

urlpatterns = [
    path("activitats/", public.activities_view, name="list"),
    path("activitats/<int:pk>/", public.activity_view, name="detail"),
    # Compte personal (AC2 i AC3): només el propi.
    path("activitats/<int:pk>/inscripcio/", personal.enrol_view, name="enrol"),
    path("socis/activitats/", personal.my_activities_view, name="my_list"),
    path("socis/activitats/<int:pk>/", personal.my_activity_view, name="my_detail"),
    path("socis/activitats/<int:pk>/oferta/", personal.my_offer_view, name="my_offer"),
    path("socis/activitats/<int:pk>/cancella/", personal.my_cancel_view, name="my_cancel"),
    path(
        "socis/activitats/<int:pk>/certificat/",
        personal.my_certificate_view,
        name="my_certificate",
    ),
    path(
        "socis/activitats/<int:pk>/calendari.ics",
        personal.my_calendar_view,
        name="my_calendar",
    ),
]
