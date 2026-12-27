"""ENC-078 (decisió 131): els adjunts d'una sortida de medi ambient es pugen també abans de fer-la i
es poden retirar amb motiu, sense esborrar el fitxer (P-1133 C; RN-M02-68; AC14), i el servei de
mapes d'«Obre al mapa» és un ajust (P-1119 B; RN-M02-63; VC-76; AJ02-30). Dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.http import Http404
from django.urls import reverse

from apps.activities import catalogue, research_documents
from apps.activities.models import Activity, ResearchDocument
from apps.core import business_settings, files
from apps.core.models import AuditEntry, Role
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import a_place, an_outing
from .test_environment import env_outing, manager  # noqa: F401 (fixtures)
from .test_medi_ambient_blocs_adjunts_p1111 import attach, results_url, text

pytestmark = pytest.mark.django_db
S, R = Activity.Status, Role.Code
REASON = "S'ha pujat el document equivocat (inventat)."


def withdraw_url(document):
    return reverse(
        "administration:activity_environment_attachment_withdraw",
        args=[document.activity_id, document.pk],
    )


def attached(client, activity):
    assert attach(client, activity).status_code == 303
    return ResearchDocument.objects.get(activity=activity, withdrawn_at__isnull=True)


# --- Adjunts (P-1133 C) -------------------------------------------------------------------------


@pytest.mark.parametrize("status", [S.DRAFT, S.OPEN, S.IN_PROGRESS, S.DONE, S.CLOSED])
def test_an_attachment_can_be_uploaded_before_and_after_the_outing(manager, status):  # noqa: F811
    outing = env_outing(manager, status=status)
    client = admin_client(manager)
    assert "Desa l'adjunt" in text(client.get(results_url(outing)))
    assert "Permís inventat" in text(attach(client, outing, follow=True))


def test_withdrawing_needs_a_reason_and_keeps_the_file_that_nobody_can_open(
    manager,  # noqa: F811
    make_admin,  # noqa: F811
):
    outing = env_outing(manager, status=S.OPEN)
    client = admin_client(manager)
    document = attached(client, outing)
    file_url = reverse("administration:private_file", args=[document.file_id])
    assert client.get(file_url).status_code == 200
    for wrong in ("", "   ", "x" * 301):
        page = text(client.post(withdraw_url(document), {"reason": wrong}, follow=True))
        assert "Cal el motiu de la retirada" in page and "Permís inventat" in page

    page = text(client.post(withdraw_url(document), {"reason": REASON}, follow=True))

    assert "Adjunt retirat." in page and "Permís inventat" not in page
    document.refresh_from_db()
    assert document.withdrawn_at and document.file.deleted_at is None
    assert storages["private"].exists(document.file.storage_key)  # no s'esborra res
    files.purge_expired()
    files.purge_orphan_files()
    assert storages["private"].exists(document.file.storage_key)
    for account in (manager, make_admin(R.BOARD), make_admin(R.ADMINISTRATOR)):
        assert admin_client(account).get(file_url).status_code == 404
    entry = AuditEntry.objects.get(action=research_documents.WITHDRAWN)
    assert (entry.actor_account_id, entry.reason, entry.target_id) == (
        manager.pk,
        REASON,
        str(document.pk),
    )
    with pytest.raises(ValidationError, match="ja s'ha retirat"):
        research_documents.withdraw(document, by=manager, reason=REASON)
    assert AuditEntry.objects.filter(action=research_documents.WITHDRAWN).count() == 1
    attached(client, outing)  # se'n pot pujar un altre


def test_only_ac14_with_edit_withdraws_and_only_from_its_outing(manager, make_admin):  # noqa: F811
    outing, other = env_outing(manager), env_outing(manager, title="Una altra neteja")
    document = attached(admin_client(manager), outing)
    data = {"reason": REASON}
    for role in (R.BOARD, R.TREASURER, R.INSTRUCTOR):  # la junta hi té «Cons.»
        account = make_admin(role)
        assert admin_client(account).post(withdraw_url(document), data).status_code == 404
        with pytest.raises(Http404):
            research_documents.withdraw(document, by=account, reason=REASON)
    board = text(admin_client(make_admin(R.BOARD)).get(results_url(outing)))
    assert "Permís inventat" in board and "Retira el document" not in board
    crossed = reverse(
        "administration:activity_environment_attachment_withdraw", args=[other.pk, document.pk]
    )
    assert admin_client(manager).post(crossed, data).status_code == 404
    assert admin_client(manager).get(withdraw_url(document)).status_code == 405
    document.refresh_from_db()
    assert document.withdrawn_at is None


# --- El servei de mapes (P-1119 B; VC-76) -------------------------------------------------------


def test_vc_76_the_administrator_edits_the_map_service_and_the_link_follows(manager, make_admin):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)
    perm = CATALOG[business_settings.permission_code(catalogue.MAP_SERVICE_KEY)]
    assert perm.ref == "AJ02-30" and perm.initial == {R.ADMINISTRATOR: "all"}
    place = a_place(manager)
    place.latitude, place.longitude = "41.385064", "-2.173404"
    place.save()
    place.refresh_from_db()
    osm = "https://www.openstreetmap.org/?mlat=41.385064&mlon=-2.173404#map=14/41.385064/-2.173404"
    assert place.map_url == osm
    new = "https://mapes.example.org/@{latitud},{longitud},15z"
    with pytest.raises(Http404):  # el responsable de cursos hi té «Cons.» a l'apartat
        business_settings.change(catalogue.MAP_SERVICE_KEY, new, manager, "Prova inventada.")
    business_settings.change(catalogue.MAP_SERVICE_KEY, new, admin, "Prova inventada.")
    assert place.map_url == "https://mapes.example.org/@41.385064,-2.173404,15z"
    page = text(admin_client(admin).get(reverse("administration:place_detail", args=[place.pk])))
    assert f'href="{place.map_url}"' in page and "openstreetmap" not in page
    place.latitude = place.longitude = None
    assert place.map_url == ""


@pytest.mark.parametrize(
    "wrong",
    [
        "http://mapes.example.org/{latitud}/{longitud}",
        "javascript:alert('{latitud}{longitud}')",
        "https://mapes.example.org/",
        "https://mapes.example.org/{latitud}",
        "https://mapes.example.org/{lat}/{lon}",
        "https://mapes.example.org/{latitud}/{longitud}/{zoom}",
        "https://{latitud}.example.org/{longitud}",
        "https://mapes.example.org/{latitud} {longitud}",
    ],
)
def test_vc_76_only_https_with_the_two_markers(make_admin, wrong):  # noqa: F811
    before = business_settings.get(catalogue.MAP_SERVICE_KEY)
    with pytest.raises(ValidationError):
        business_settings.change(
            catalogue.MAP_SERVICE_KEY, wrong, make_admin(R.ADMINISTRATOR), "Prova inventada."
        )
    assert business_settings.get(catalogue.MAP_SERVICE_KEY) == before


def test_the_public_page_of_an_outing_has_no_map_link(manager, client):  # noqa: F811
    from .test_public import publish

    place = a_place(manager)
    place.latitude, place.longitude = "41.385064", "2.173404"
    place.save()
    outing = publish(an_outing(manager, place=place))
    body = text(client.get(reverse("activities:public_detail", args=[outing.pk])))
    assert "Obre al mapa" not in body and "41.385064" not in body
