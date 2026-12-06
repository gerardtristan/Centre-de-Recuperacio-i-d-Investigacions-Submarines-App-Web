"""Rutes públiques del 07 (M07-8; RN-M07-01): declarades una a una a `core/tests/test_access.py`.
Les d'administració (`/gestio/web/`) s'inclouran a `accounts/admin_urls.py` (torn del nucli)."""

from django.urls import path

from . import csp, help_views, news_views, public_pages, seo_views, views

app_name = "website"

urlpatterns = [
    # T-M07-11: «no trobat» mentre `website.contact_enabled` és apagat (P-486).
    path("contacte/", views.contact_view, name="contact"),
    # T-M07-13: «no trobat» mentre `website.newsletter_enabled` és apagat (P-42); l'enllaç del
    # correu és la credencial de confirmar i de donar-se de baixa.
    path("butlleti/", views.newsletter_view, name="newsletter"),
    path(
        "butlleti/confirmar/<str:token>/",
        views.newsletter_confirm_view,
        name="newsletter_confirm",
    ),
    path(
        "butlleti/baixa/<str:token>/",
        views.newsletter_unsubscribe_view,
        name="newsletter_unsubscribe",
    ),
    # T-M07-08 (RN-M07-01 i 02): les notícies publicades, i les fotos de les pàgines i de les
    # notícies publicades (P-489), comprovades a cada petició.
    path("noticies/", news_views.public_list_view, name="news_list"),
    path("noticies/<slug:slug>/", news_views.public_detail_view, name="news_detail"),
    path("web/fotos/<uuid:key>/", news_views.media_view, name="media"),
    # T-M07-30: una foto d'activitat publicable del 02, comprovada a cada petició.
    path("web/fotos/activitat/<int:pk>/", news_views.activity_photo_view, name="activity_photo"),
    # T-M07-09 (RN-M07-12): les preguntes freqüents publicades i el cercador.
    path("ajuda/", help_views.help_view, name="help"),
    # T-M07-10 (RN-M07-11): un tutorial publicat.
    path("ajuda/tutorials/<slug:slug>/", help_views.tutorial_view, name="tutorial"),
    # T-M07-13 (P-492): el butlletí des de l'àrea del soci (sessió obligatòria; no és pública).
    path("socis/butlleti/", views.my_newsletter_view, name="my_newsletter"),
    # T-M07-34: tancar l'avís del butlletí de l'inici (es recorda per compte).
    path(
        "socis/butlleti/avis/tanca/",
        views.newsletter_notice_dismiss_view,
        name="newsletter_notice_dismiss",
    ),
    # T-M07-24 (RN-M07-18): SEO. La ruta d'una pàgina (`/<slug>/`) va l'última de la plataforma
    # (`config/urls.py`): qualsevol altra ruta d'un tram la passa al davant.
    path("sitemap.xml", seo_views.sitemap_view, name="sitemap"),
    path("robots.txt", seo_views.robots_view, name="robots"),
    # T-M07-05 (RN-M07-01 i 02): la pàgina publicada, o la 301 des de l'adreça anterior.
    path("<slug:slug>/", public_pages.page_view, name="page"),
]

# T-M07-27 (RN-M07-20): la CSP de la web pública a totes les rutes d'aquest fitxer, també les noves.
for entry in urlpatterns:
    entry.callback = csp.public(entry.callback)
