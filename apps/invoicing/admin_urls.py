"""Rutes de la facturació a l'àrea d'administració (ENC-009 f, ENC-051; MG9): s'inclouen a
`apps.accounts.admin_urls`, dins de l'espai de noms `administration`. Cap ruta pública."""

from django.urls import path

from . import admin_views

urlpatterns = [
    path("factures/manual/", admin_views.manual_view, name="invoice_manual"),
    path(
        "factures/rectificatives/",
        admin_views.rectifications_view,
        name="invoice_rectifications",
    ),
    path("factures/fallides/", admin_views.failed_view, name="invoice_failed"),
]
