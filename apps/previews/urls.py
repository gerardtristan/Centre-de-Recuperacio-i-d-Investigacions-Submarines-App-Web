from django.urls import path

from . import views
from .screens import discover

app_name = "previews"

urlpatterns = [
    path("", views.index, name="index"),
    # ENC-165: ja funcionen; la seva adreça porta al calendari, des d'on s'obren
    path("calendari-administracio/", views.calendar_moved, name="calendari_administracio"),
    path("reassignar/", views.calendar_moved, name="reassignar"),
    path("calendari-mes/", views.calendar_moved, name="calendari_mes"),
    path("moure-activitat/", views.calendar_moved, name="moure_activitat"),
    path("finances-ambit/", views.moved("administration:margin_scopes"), name="finances_ambit"),
    path(
        "pendents-antiguitat/",
        views.moved("administration:treasury_aging"),
        name="pendents_antiguitat",
    ),
] + [
    path(f"{name.replace('_', '-')}/", views.screen_view(name, module), name=name)
    for name, module in discover()
]
