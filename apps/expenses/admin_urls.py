"""Rutes del 09 (despeses) a l'àrea d'administració (M09-8): s'inclouen a
`apps.accounts.admin_urls`, dins de l'espai de noms `administration`. Cap ruta
pública."""

from django.urls import path

from . import allocation_views, income_views, views, volunteering_views

urlpatterns = [
    path("despeses/", views.list_view, name="expenses"),
    path("despeses/nova/", views.new_view, name="expense_new"),
    path("despeses/sense-factura/", views.without_invoice_view, name="expenses_without_invoice"),
    path("despeses/proveidors-i-categories/", views.catalogues_view, name="expense_catalogues"),
    path("despeses/ingressos/", income_views.other_income_view, name="other_income"),  # ENC-009 b
    path(
        "despeses/voluntariat/",
        volunteering_views.volunteer_hours_view,
        name="volunteer_hours",
    ),  # ENC-009 e
    path("despeses/<int:pk>/", views.detail_view, name="expense"),
    path("despeses/<int:pk>/corregeix/", views.edit_view, name="expense_edit"),
    path("despeses/<int:pk>/reparteix/", allocation_views.allocate_view, name="expense_allocate"),
    path("despeses/<int:pk>/documents/", views.documents_view, name="expense_documents"),
]
