"""Abast «per pàgina» de WP1a i WP1b (T-M07-26b, addenda 106; CA-M07-29): qui el té només edita
i publica les pàgines que té assignades (`PageEditor`); una altra és «no trobat». Crear pàgines i
les destacades demanen «Sí». Només dades inventades."""

import datetime

import pytest
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.core.models import Role, RolePermission, Setting
from apps.core.permission_catalog import CATALOG, SCOPE_OWN_PAGES
from apps.core.permission_matrix import scope_label
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import featured, pages, schedule
from apps.website.models import PageEditor, ScheduledAction

pytestmark = pytest.mark.django_db
R = Role.Code
TEXT = [{"kind": "text", "title": "Benvinguts", "body": "Text inventat."}]


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def scoped(make_admin):  # noqa: F811
    """El Responsable de comunicació amb WP1a i WP1b «per pàgina» (configuració inventada)."""
    RolePermission.objects.filter(
        role__code=R.COMMUNICATIONS_MANAGER,
        permission_code__in=["website.pages", "website.publish"],
    ).update(scope=SCOPE_OWN_PAGES)
    return make_admin(R.COMMUNICATIONS_MANAGER)


@pytest.fixture
def mine(admin, scoped):
    page = pages.save_page(None, actor=admin, slug="la-meva-inventada", title="La meva")[0]
    PageEditor.objects.create(page=page, account=scoped)
    return page


@pytest.fixture
def other(admin):
    return pages.save_page(None, actor=admin, slug="una-altra-inventada", title="Una altra")[0]


def test_the_scope_is_in_the_catalog_and_the_matrix():
    for code in ("website.pages", "website.publish"):
        assert SCOPE_OWN_PAGES in CATALOG[code].allowed_scopes
    assert scope_label(SCOPE_OWN_PAGES) == "Les seves pàgines"


def test_ca_m07_29_edit_and_publish_only_the_assigned_page(scoped, mine, other):
    pages.save_draft(mine, TEXT, scoped)
    assert pages.publish_draft(mine, scoped).number == 1
    with pytest.raises(Http404):
        pages.save_draft(other, TEXT, scoped)
    with pytest.raises(Http404):
        pages.publish_page(other, TEXT, scoped)
    with pytest.raises(Http404):
        pages.save_page(other, actor=scoped, title="Canvi")
    run_at = timezone.now() + datetime.timedelta(days=1)
    with pytest.raises(Http404):
        schedule.schedule(other, ScheduledAction.Action.PUBLISH, run_at, scoped)
    assert schedule.schedule(mine, ScheduledAction.Action.RETIRE, run_at, scoped)


def test_what_is_not_one_page_needs_the_all_scope(scoped, admin):
    with pytest.raises(Http404):
        pages.save_page(None, actor=scoped, slug="nova-inventada", title="Nova")
    with pytest.raises(Http404):
        featured.add(1, actor=scoped)
    assert pages.save_page(None, actor=admin, slug="nova-inventada", title="Nova")[0].pk


def test_ca_m07_29_screens_of_another_page_are_not_found(scoped, mine, other):
    client = admin_client(scoped)
    for name in ("website_page_editor", "website_page_preview", "website_page_versions"):
        assert client.get(reverse(f"administration:{name}", args=[other.pk])).status_code == 404
        assert client.get(reverse(f"administration:{name}", args=[mine.pk])).status_code == 200
    publish = reverse("administration:website_page_publish", args=[other.pk])
    assert client.post(publish, {"revision": "0"}).status_code == 404


def test_the_page_list_shows_only_the_assigned_ones_and_no_new_page(scoped, mine, other):
    client = admin_client(scoped)
    html = client.get(reverse("administration:website_pages")).content.decode()
    assert "La meva" in html and "Una altra" not in html and "Crea l'esborrany" not in html
    response = client.post(reverse("administration:website_pages"), {"title": "X", "slug": "x"})
    assert response.status_code == 404
    assert admin_client(scoped).get(reverse("administration:website_featured")).status_code == 404


def test_the_all_scope_keeps_everything(admin, mine, other):
    assert {mine, other} <= set(pages.editable(admin))
    html = admin_client(admin).get(reverse("administration:website_pages")).content.decode()
    assert "Una altra" in html and "Crea l'esborrany" in html


# --- ENC-029: les pàgines enviades a revisió ------------------------------------------------------


def review_rows(client, query="?estat=per-revisar"):
    rows = client.get(reverse("administration:website_pages") + query).context["rows"]
    return {page.pk: in_review for page, _draft, in_review in rows}


def test_pages_to_review_are_the_rows_of_the_filter(admin, scoped, mine, other):
    for page in (mine, other):
        pages.save_draft(page, TEXT, admin)
        pages.request_review(page, admin)
    client = admin_client(admin)
    # Amb el flux de revisió apagat: ni xifra, ni marca, ni filtre.
    html = client.get(reverse("administration:website_pages")).content.decode()
    assert "Enviada a revisió" not in html and "estat=per-revisar" not in html
    assert pages.to_review_count(admin) == 0

    Setting.objects.filter(key=pages.REVIEW_FLOW).update(initial_value=True)
    html = client.get(reverse("administration:website_pages")).content.decode()
    assert html.count("Enviada a revisió") == 2 and "estat=per-revisar" in html
    assert review_rows(client) == {mine.pk: True, other.pk: True}
    assert pages.to_review_count(admin) == 2
    # «Per pàgina»: només les seves.
    assert review_rows(admin_client(scoped)) == {mine.pk: True}
    assert pages.to_review_count(scoped) == 1
    # Publicada o canviada després d'enviar-la, ja no espera cap revisió.
    pages.publish_draft(mine, scoped)
    pages.save_draft(other, [*TEXT, *TEXT], admin)
    assert pages.to_review_count(admin) == pages.to_review_count(scoped) == 0
    assert review_rows(client) == {}


def test_who_cannot_publish_sees_the_mark_but_has_nothing_to_review(admin, scoped, mine):
    Setting.objects.filter(key=pages.REVIEW_FLOW).update(initial_value=True)
    pages.save_draft(mine, TEXT, admin)
    pages.request_review(mine, admin)
    RolePermission.objects.filter(
        role__code=R.COMMUNICATIONS_MANAGER, permission_code=pages.PUBLISH_PERMISSION
    ).delete()
    assert pages.to_review_count(scoped) == 0
    assert review_rows(admin_client(scoped), "") == {mine.pk: True}


def test_without_wp1a_there_is_nothing_to_review(admin, mine, make_admin):  # noqa: F811
    Setting.objects.filter(key=pages.REVIEW_FLOW).update(initial_value=True)
    pages.save_draft(mine, TEXT, admin)
    pages.request_review(mine, admin)
    assert pages.to_review_count(make_admin(R.TREASURER)) == 0
