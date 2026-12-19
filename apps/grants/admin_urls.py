"""Rutes dels ajuts a l'àrea d'administració: s'inclouen a `apps.accounts.admin_urls`, dins de
l'espai de noms `administration`."""

from django.urls import path

from . import views

urlpatterns = [
    path("ajuts/", views.grants_view, name="grants"),
    path("ajuts/convocatories/nova/", views.call_form_view, name="grant_call_new"),
    path("ajuts/convocatories/<int:pk>/", views.call_view, name="grant_call"),
    path("ajuts/convocatories/<int:pk>/edita/", views.call_form_view, name="grant_call_edit"),
    path("ajuts/convocatories/<int:pk>/copia/", views.call_copy_view, name="grant_call_copy"),
    path(
        "ajuts/convocatories/<int:pk>/elegibilitat/",
        views.call_eligibility_view,
        name="grant_call_eligibility",
    ),
    path(
        "ajuts/convocatories/<int:pk>/sollicitud-nova/",
        views.application_new_view,
        name="grant_application_new",
    ),
    path("ajuts/sollicituds/<int:pk>/", views.application_view, name="grant_application"),
    path("ajuts/calendari/", views.calendar_view, name="grants_calendar"),
    path("ajuts/<int:pk>/justificacio/", views.justification_view, name="grant_justification"),
    path("ajuts/<int:pk>/responsable/", views.responsible_view, name="grant_responsible"),
]
