"""Rutes del 06 a l'àrea d'administració (M06-8): s'inclouen a `apps.accounts.admin_urls`, dins
de l'espai de noms `administration` (sessió d'administració i TOTP). Cap ruta pública."""

from django.urls import path

from . import confirm_views, declare_views, document_views, views

urlpatterns = [
    # T-M06-24: pendents de confirmar (LC5).
    path(
        "llicencies/per-confirmar/", confirm_views.unconfirmed_view, name="licences_unconfirmed"
    ),  # fmt: skip
    path(
        "llicencies/<int:licence_id>/confirma/", confirm_views.confirm_view, name="licences_confirm"
    ),  # fmt: skip
    path("llicencies/", views.list_view, name="licences"),
    # ENC-012 (T-M06-14; LC11): el pas únic dels registres de la fitxa del 01.
    path("llicencies/pas-de-la-fitxa/", confirm_views.import_m01_view, name="licences_import_m01"),
    # ENC-045 (T-M06-08; LC3): «Ja en tinc una» en nom d'una altra persona.
    path("llicencies/ja-en-te/", declare_views.declare_view, name="licences_declare"),
    path(
        "llicencies/ja-en-te/persona/",
        declare_views.person_search_view,
        name="licences_declare_person_search",
    ),
    path(  # ENC-134 (LC12)
        "llicencies/<int:licence_id>/documents/",
        document_views.documents_view,
        name="licence_documents",
    ),
    path(  # ENC-134 (LC12 i C2)
        "llicencies/homologacions/<int:filing_id>/dni/",
        document_views.documents_view,
        name="filing_identity",
    ),
    path(  # ENC-134 (LC12 i, el d'identitat, també C2)
        "llicencies/documents/<int:attachment_id>/",
        document_views.document_view,
        name="licence_document",
    ),
    path("llicencies/exporta/", views.export_view, name="licences_export"),
    path("llicencies/preus/", views.prices_view, name="licences_prices"),
    path("llicencies/tipus/afegeix/", views.TYPE.view, name="licence_type_quick_add"),  # ENC-126
    path("llicencies/<int:licence_id>/tramita/", views.file_view, name="licences_file"),
    path("llicencies/<int:licence_id>/vigent/", views.activate_view, name="licences_activate"),
    path("llicencies/<int:licence_id>/cancella/", views.cancel_view, name="licences_cancel"),
]
