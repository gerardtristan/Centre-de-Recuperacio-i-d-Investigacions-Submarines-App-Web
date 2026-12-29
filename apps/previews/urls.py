from django.urls import path

from . import views
from .screens import discover

app_name = "previews"

urlpatterns = [
    path("", views.index, name="index"),
    # ENC-165: ja funcionen; la seva adreça porta al calendari, des d'on s'obren
    path("calendari-administracio/", views.calendar_moved, name="calendari_administracio"),
    path("reassignar/", views.calendar_moved, name="reassignar"),
] + [
    path(f"{name.replace('_', '-')}/", views.screen_view(name, module), name=name)
    for name, module in discover()
]
