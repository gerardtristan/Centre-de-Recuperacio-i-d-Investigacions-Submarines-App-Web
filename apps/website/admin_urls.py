"""Rutes d'administració del 07 (M07-8, `/gestio/web/`): s'inclouen a `apps.accounts.admin_urls`,
dins de l'espai de noms `administration`. Totes demanen sessió i permís."""

from django.urls import path

from . import admin_views as views
from . import (
    editor_live,
    editor_views,
    featured_views,
    library_views,
    map_views,
    page_editors_views,
    photo_views,
    versions_views,
)
from . import help_admin_views as help_views
from . import menu_admin_views as menu_views
from . import news_admin_views as news_views
from . import photo_activity_views as activity_photos
from . import photo_library_views as photos_views
from . import photo_move_views as photos_move
from . import photo_placing_views as photos_use
from . import tutorial_admin_views as tutorial_views

urlpatterns = [
    # T-M07-06a (WP1): pàgines i editor de blocs.
    path("web/pagines/", editor_views.pages_view, name="website_pages"),
    path("web/pagines/<int:pk>/", editor_views.editor_view, name="website_page_editor"),
    path(
        "web/pagines/<int:pk>/accio/",
        editor_views.editor_action_view,
        name="website_page_editor_action",
    ),
    # ENC-176 (WP1a): el mapa de la web.
    path("web/mapa/", map_views.map_view, name="website_map"),
    # ENC-176 (b), només POST: al menú (WP9), on porta un botó (WP1a de la pàgina) i les targetes.
    path("web/mapa/menu/", map_views.menu_view, name="website_map_menu"),
    path("web/mapa/targeta/", map_views.place_view, name="website_map_place"),
    path("web/mapa/boto/<int:pk>/", map_views.button_view, name="website_map_button"),
    # T-M07-06b (WP1): vista prèvia, desat automàtic, compartir, publicar i tornar a una versió.
    path("web/pagines/<int:pk>/previa/", editor_live.preview_view, name="website_page_preview"),
    # ENC-177 (WP1): l'exemple d'una plantilla, per triar-la en crear una pàgina.
    path(
        "web/pagines/plantilles/<slug:template>/previa/",
        editor_live.template_preview_view,
        name="website_template_preview",
    ),
    path("web/pagines/<int:pk>/desa/", editor_live.autosave_view, name="website_page_autosave"),
    path("web/pagines/<int:pk>/dades/", editor_live.details_view, name="website_page_details"),
    path("web/pagines/<int:pk>/comparteix/", editor_live.share_view, name="website_page_share"),
    path("web/pagines/<int:pk>/publica/", editor_live.publish_view, name="website_page_publish"),
    path(
        "web/pagines/<int:pk>/revisio/",
        editor_live.request_review_view,
        name="website_page_request_review",
    ),
    # T-M07-20a: patrons (WP10) i blocs compartits (WP9, P-1202) des de l'editor (WP1a).
    path(
        "web/pagines/<int:pk>/biblioteca/", library_views.library_view, name="website_page_library"
    ),
    # T-M07-22 (WP1): versions, comparar, programar, retirar i recuperar.
    path(
        "web/pagines/<int:pk>/versions/", versions_views.versions_view, name="website_page_versions"
    ),
    path(
        "web/pagines/<int:pk>/programa/", versions_views.schedule_view, name="website_page_schedule"
    ),
    path(
        "web/pagines/<int:pk>/programa/<int:item>/anulla/",
        versions_views.cancel_view,
        name="website_page_schedule_cancel",
    ),
    path("web/pagines/<int:pk>/retira/", versions_views.retire_view, name="website_page_retire"),
    path(
        "web/pagines/<int:pk>/recupera/", versions_views.recover_view, name="website_page_restore"
    ),
    path(
        "web/pagines/<int:pk>/versions/<int:number>/",
        editor_live.revert_view,
        name="website_page_revert",
    ),
    # T-M07-26b-2 (només l'administrador): qui té assignada la pàgina amb l'abast «per pàgina».
    path(
        "web/pagines/<int:pk>/editors/",
        page_editors_views.page_editors_view,
        name="website_page_editors",
    ),
    # ENC-161 (WP1a sobre la pàgina): puja una foto des de l'editor.
    path(
        "web/pagines/<int:pk>/fotos/",
        photo_views.page_photo_add_view,
        name="website_page_photo_add",
    ),
    # T-M07-30 (WP1a o WP3): les fotos del selector i de la vista prèvia, amb sessió.
    path("web/fotos/<str:ref>/", photo_views.photo_view, name="website_photo"),
    # ENC-178: la biblioteca de fotos (WP3; triar-ne, també qui edita).
    path("web/biblioteca/", photos_views.library_view, name="website_library"),
    path("web/biblioteca/nova/", photos_views.add_view, name="website_library_add"),
    path(
        "web/biblioteca/fes-la-servir/<str:ref>/", photos_use.use_view, name="website_library_use"
    ),
    path("web/biblioteca/mou/", photos_move.move_view, name="website_library_move"),
    path("web/biblioteca/desfes/", photos_move.undo_view, name="website_library_undo"),
    path("web/biblioteca/<uuid:key>/", photos_views.photo_view, name="website_library_photo"),
    path(
        "web/biblioteca/<uuid:key>/retira/", photos_views.retire_view, name="website_library_retire"
    ),
    path(
        "web/biblioteca/carpetes/nova/", photos_views.folder_view, name="website_library_folder_add"
    ),
    path(
        "web/biblioteca/carpetes/<int:pk>/",
        photos_views.folder_view,
        name="website_library_folder",
    ),
    path(
        "web/biblioteca/activitats/",
        activity_photos.activities_view,
        name="website_library_activities",
    ),
    path(
        "web/biblioteca/activitats/<int:pk>/",
        activity_photos.activity_view,
        name="website_library_activity",
    ),
    # T-M07-29 (WP1): activitats destacades.
    path("web/destacades/", featured_views.featured_view, name="website_featured"),
    path("web/destacades/afegeix/", featured_views.featured_add_view, name="website_featured_add"),
    path(
        "web/destacades/<int:pk>/",
        featured_views.featured_change_view,
        name="website_featured_change",
    ),
    path("web/contacte/", views.inbox_view, name="website_contact"),
    path("web/contacte/<int:pk>/", views.message_view, name="website_contact_message"),
    path("web/contacte/<int:pk>/respon/", views.reply_view, name="website_contact_reply"),
    path("web/contacte/<int:pk>/tanca/", views.close_view, name="website_contact_close"),
    path("web/contacte/bloquejats/", views.blocked_list_view, name="website_contact_blocked"),
    path(
        "web/contacte/bloquejats/<int:pk>/",
        views.blocked_detail_view,
        name="website_contact_blocked_detail",
    ),
    path("web/contacte/motius/", views.reasons_view, name="website_contact_reasons"),
    path("web/contacte/motius/nou/", views.reason_edit_view, name="website_contact_reason_add"),
    path(
        "web/contacte/motius/<int:pk>/",
        views.reason_edit_view,
        name="website_contact_reason_edit",
    ),
    path("web/butlleti/", views.newsletters_view, name="website_newsletters"),
    path("web/butlleti/subscriptors/", views.subscribers_view, name="website_subscribers"),
    path("web/butlleti/nou/", views.newsletter_edit_view, name="website_newsletter_add"),
    path("web/butlleti/<int:pk>/", views.newsletter_edit_view, name="website_newsletter_edit"),
    path(
        "web/butlleti/<int:pk>/envia/", views.newsletter_send_view, name="website_newsletter_send"
    ),
    # T-M07-08 (WP2): notícies.
    path("web/noticies/", news_views.admin_list_view, name="website_news"),
    path("web/noticies/nova/", news_views.admin_edit_view, name="website_news_add"),
    path("web/noticies/<int:pk>/", news_views.admin_edit_view, name="website_news_edit"),
    path(
        "web/noticies/<int:pk>/publica/", news_views.admin_publish_view, name="website_news_publish"
    ),
    path("web/noticies/<int:pk>/retira/", news_views.admin_retire_view, name="website_news_retire"),
    # T-M07-09b (WP4): preguntes freqüents.
    path("web/ajuda/", help_views.admin_list_view, name="website_help"),
    path("web/ajuda/temes/nou/", help_views.admin_topic_add_view, name="website_help_topic_add"),
    path("web/ajuda/nova/", help_views.admin_edit_view, name="website_help_add"),
    path("web/ajuda/<int:pk>/", help_views.admin_edit_view, name="website_help_edit"),
    path("web/ajuda/<int:pk>/publica/", help_views.admin_publish_view, name="website_help_publish"),
    # T-M07-10b (WP4): tutorials.
    path("web/tutorials/", tutorial_views.admin_list_view, name="website_tutorials"),
    path("web/tutorials/nou/", tutorial_views.admin_edit_view, name="website_tutorial_add"),
    path("web/tutorials/<int:pk>/", tutorial_views.admin_edit_view, name="website_tutorial_edit"),
    path(
        "web/tutorials/<int:pk>/publica/",
        tutorial_views.admin_publish_view,
        name="website_tutorial_publish",
    ),
    # T-M07-21 (WP9): menú, capçalera i peu.
    path("web/menu/", menu_views.admin_menu_view, name="website_menu"),
    path("web/menu/nou/", menu_views.admin_item_view, name="website_menu_item_add"),
    path("web/menu/<int:pk>/", menu_views.admin_item_view, name="website_menu_item_edit"),
    path(
        "web/menu/<int:pk>/treu/",
        menu_views.admin_item_remove_view,
        name="website_menu_item_remove",
    ),
]
