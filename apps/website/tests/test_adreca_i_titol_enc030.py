"""ENC-030 (b): canviar el títol i l'adreça d'una pàgina ja creada des de l'editor (RN-M07-14 i
18; CA-M07-19, 27 i 29). Només dades inventades."""

import pytest
from django.http import Http404
from django.urls import reverse

from apps.core.models import AuditEntry, Role, RolePermission
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import initial_pages, pages, review
from apps.website.models import Page, Redirect

pytestmark = pytest.mark.django_db
R = Role.Code
TEXT = [{"kind": "text", "title": "Benvinguts", "body": "Text inventat."}]


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def editor_only(make_admin):  # noqa: F811
    """Un President que edita (WP1a) però no publica (la matriu és editable, 059)."""
    RolePermission.objects.filter(
        role__code=R.PRESIDENT, permission_code=pages.PUBLISH_PERMISSION
    ).delete()
    return make_admin(R.PRESIDENT)


@pytest.fixture
def draft(admin):
    return pages.save_page(None, actor=admin, slug="sortides-inventades", title="Sortides")[0]


@pytest.fixture
def live(admin, draft):
    pages.publish_page(draft, TEXT, admin)
    draft.refresh_from_db()
    return draft


def send(client, page, **data):
    fields = {"pagina-title": page.title, "pagina-slug": page.slug} | {
        f"pagina-{key}": value for key, value in data.items()
    }
    return client.post(reverse("administration:website_page_details", args=[page.pk]), fields)


def editor_url(page):
    return reverse("administration:website_page_editor", args=[page.pk])


def logged():
    return list(AuditEntry.objects.filter(action="website.page_details_changed")
                .order_by("field").values_list("field", "old_value", "new_value"))  # fmt: skip


def test_the_old_address_takes_you_to_the_new_one(client, admin, live):
    staff = admin_client(admin)
    response = send(staff, live, title="Sortides de mar", slug="sortides-noves")
    assert response.status_code == 302 and response["Location"] == editor_url(live)
    live.refresh_from_db()
    assert (live.title, live.slug) == ("Sortides de mar", "sortides-noves")
    old = client.get("/sortides-inventades/")
    assert old.status_code == 301 and old["Location"] == "/sortides-noves/"
    assert "Sortides de mar" in client.get("/sortides-noves/").content.decode()
    assert logged() == [("slug", "sortides-inventades", "sortides-noves"),
                        ("title", "Sortides", "Sortides de mar")]  # fmt: skip


def test_saving_without_changes_leaves_no_trace(admin, live):
    assert send(admin_client(admin), live).status_code == 302
    assert not logged() and not Redirect.objects.exists()


@pytest.mark.parametrize("slug", ["una-altra-inventada", "gestio", "amb espais", ""])
def test_a_repeated_or_reserved_address_is_refused(admin, live, slug):
    pages.save_page(None, actor=admin, slug="una-altra-inventada", title="Una altra")
    response = send(admin_client(admin), live, title="Un altre títol", slug=slug)
    assert response.status_code == 400
    html = response.content.decode()
    assert "Editor: Sortides" in html and 'aria-invalid="true"' in html
    live.refresh_from_db()
    assert (live.title, live.slug) == ("Sortides", "sortides-inventades")
    assert not logged()


def test_a_draft_that_takes_an_old_address_does_not_break_it_until_it_is_published(
    client, admin, live
):
    pages.save_page(live, actor=admin, slug="sortides-noves")
    other = pages.save_page(None, actor=admin, slug="sortides-inventades", title="Nova")[0]
    assert client.get("/sortides-inventades/")["Location"] == "/sortides-noves/"
    pages.publish_page(other, TEXT, admin)
    assert client.get("/sortides-inventades/").status_code == 200
    # Si la nova també canvia d'adreça, l'antiga és seva.
    other.refresh_from_db()
    pages.save_page(other, actor=admin, slug="una-altra-inventada")
    assert client.get("/sortides-inventades/")["Location"] == "/una-altra-inventada/"


def test_a_page_moved_while_retired_keeps_its_old_address(client, admin, live):
    pages.retire_page(live, admin)
    live.refresh_from_db()
    send(admin_client(admin), live, slug="sortides-noves")
    assert client.get("/sortides-inventades/").status_code == 404
    live.refresh_from_db()
    pages.publish_page(live, TEXT, admin)
    assert client.get("/sortides-inventades/")["Location"] == "/sortides-noves/"


def test_a_published_page_is_changed_only_by_who_can_publish(admin, editor_only, live):
    staff = admin_client(editor_only)
    html = staff.get(editor_url(live)).content.decode()
    assert "pagina-slug" not in html and "només els canvia qui la pot publicar" in html
    assert send(staff, live, slug="sortides-noves").status_code == 404
    assert send(staff, live, slug="").status_code == 404
    with pytest.raises(Http404):
        pages.save_page(live, actor=editor_only, title="Un altre títol")
    live.refresh_from_db()
    assert (live.title, live.slug) == ("Sortides", "sortides-inventades")
    # Les dades per compartir continuen sent de qui edita.
    pages.save_page(live, actor=editor_only, share_title="Sortides inventades")


def test_a_draft_is_changed_by_who_edits_it(editor_only, draft):
    staff = admin_client(editor_only)
    assert "pagina-slug" in staff.get(editor_url(draft)).content.decode()
    assert send(staff, draft, slug="esborrany-nou").status_code == 302
    assert Page.objects.get(pk=draft.pk).slug == "esborrany-nou"
    assert not Redirect.objects.exists()


def test_another_page_is_not_found_with_the_per_page_scope(make_admin, draft):  # noqa: F811
    RolePermission.objects.filter(
        role__code=R.COMMUNICATIONS_MANAGER,
        permission_code__in=[pages.PERMISSION, pages.PUBLISH_PERMISSION],
    ).update(scope=SCOPE_OWN_PAGES)
    staff = admin_client(make_admin(R.COMMUNICATIONS_MANAGER))
    assert send(staff, draft, slug="sortides-noves").status_code == 404


def test_a_page_retired_meanwhile_is_not_published_again(admin, live):
    stale = Page.objects.get(pk=live.pk)
    pages.retire_page(live, admin)
    pages.save_page(stale, actor=admin, title="Un altre títol")
    assert Page.objects.get(pk=live.pk).status == Page.Status.RETIRED


def test_the_reviewer_accepts_a_link_to_the_old_address(admin, live):
    link = [{"kind": "text", "title": "T", "body": "Mira [això](/sortides-inventades/)."}]
    pages.save_page(live, actor=admin, slug="sortides-noves")
    assert not [w for w in review.review(live, link) if "no porta a cap" in w]


def test_loading_the_initial_pages_again_does_not_repeat_a_moved_one(admin):
    initial_pages.load(admin)
    page = Page.objects.exclude(template=Page.Template.HOME).first()
    old = page.slug
    pages.publish_page(page, TEXT, admin)
    page.refresh_from_db()
    pages.save_page(page, actor=admin, slug="adreca-nova-inventada")
    initial_pages.load(admin)
    assert not Page.objects.filter(slug=old).exists()
