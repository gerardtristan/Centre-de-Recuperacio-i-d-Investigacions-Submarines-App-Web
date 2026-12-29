from django.conf import settings
from django.urls import include, path

urlpatterns = [
    path(f"{settings.ADMIN_URL_PATH}/", include("apps.accounts.admin_urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.members.urls")),
    path("", include("apps.payments.urls")),
    path("", include("apps.invoicing.urls")),  # 09: «Les meves factures» (T-M09-21)
    path("", include("apps.licences.urls")),
    path("", include("apps.activities.urls")),  # 02: inscripció de convidat (T-M02-14)
    path("", include("apps.equipment.urls")),  # 03: material demanat i preu que puja (ENC-150, 151)
    path("en-construccio/", include("apps.previews.urls")),
    # 07: la web pública, l'última: hi ha la ruta d'una pàgina, `/<slug>/` (T-M07-24).
    path("", include("apps.website.urls")),
]
