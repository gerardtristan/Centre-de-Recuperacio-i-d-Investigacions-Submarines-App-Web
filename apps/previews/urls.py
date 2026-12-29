from django.urls import path

from . import views
from .screens import discover

app_name = "previews"

urlpatterns = [
    path("", views.index, name="index"),
    # ENC-165: el calendari de l'administració ja funciona; la seva adreça hi porta
    path("calendari-administracio/", views.calendar_moved, name="calendari_administracio"),
] + [
    path(f"{name.replace('_', '-')}/", views.screen_view(name, module), name=name)
    for name, module in discover()
]
