"""WP1 partit en WP1a, WP1b i WP10, i el flux de revisió apagat d'inici (T-M07-26; addenda de la
106, RN-M07-24). L'abast per pàgina (CA-M07-29) és la T-M07-26b. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.core.models import AuditEntry, Role, RolePermission, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import library, pages, schedule
from apps.website.models import Page
from apps.website.tests.test_blocks_106 import block

pytestmark = pytest.mark.django_db
R = Role.Code
H1, H2 = block("heading", text="Un"), block("heading", text="Dos")


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def editor_only(make_admin):  # noqa: F811
    """Un President amb WP1a i sense WP1b ni WP10 (la matriu és editable, 059)."""
    RolePermission.objects.filter(
        role__code=R.PRESIDENT, permission_code__in=[pages.PUBLISH_PERMISSION, "website.patterns"]
    ).delete()
    return make_admin(R.PRESIDENT)


@pytest.fixture
def page(admin):
    page = pages.save_page(None, actor=admin, slug="revisio-inventada", title="Revisió")[0]
    pages.save_draft(page, [H1], admin)
    return page


def flow_on():
    Setting.objects.filter(key=pages.REVIEW_FLOW).update(initial_value=True)


def test_without_wp1b_editing_works_but_publishing_retiring_and_scheduling_do_not(
    page, admin, editor_only
):
    pages.save_draft(page, [H1, H2], editor_only)  # WP1a
    soon = timezone.now() + datetime.timedelta(hours=1)
    for action in (
        lambda: pages.publish_draft(page, editor_only),
        lambda: pages.publish_page(page, [H1], editor_only),
        lambda: schedule.schedule(page, "publish", soon, editor_only),
    ):
        with pytest.raises(Http404):
            action()
    pages.publish_draft(page, admin)
    with pytest.raises(Http404):
        pages.retire_page(Page.objects.get(pk=page.pk), editor_only)
    assert page.versions.count() == 1


def test_without_wp1b_the_editor_has_no_publish_form_and_the_post_is_not_found(page, editor_only):
    client = admin_client(editor_only)
    html = client.get(reverse("administration:website_page_editor", args=[page.pk])).content
    assert b"Publica l&#x27;esborrany" not in html and b"Publica l'esborrany" not in html
    publish = reverse("administration:website_page_publish", args=[page.pk])
    assert client.post(publish).status_code == 404
    assert not page.versions.exists()


def test_without_wp10_patterns_are_not_saved(editor_only):
    with pytest.raises(Http404):
        library.save_pattern("Patró inventat", [H1], editor_only)


def test_switched_off_wp1b_publishes_directly(page, admin):
    assert pages.review_flow() is False
    assert pages.publish_draft(page, admin).number == 1


def test_switched_on_only_a_draft_sent_to_review_and_unchanged_is_published(
    page, admin, editor_only
):
    flow_on()
    with pytest.raises(ValidationError):
        pages.publish_draft(page, admin)
    pages.request_review(page, editor_only)  # WP1a l'envia
    assert pages.in_review(page)
    assert AuditEntry.objects.filter(action=pages.ACTION_REVIEW_REQUESTED).count() == 1
    pages.save_draft(page, [H1, H2], editor_only)  # un canvi després: cal tornar-la a enviar
    assert not pages.in_review(page)
    with pytest.raises(ValidationError):
        pages.publish_draft(page, admin)
    pages.request_review(page, editor_only)
    with pytest.raises(Http404):
        pages.publish_draft(page, editor_only)  # només WP1b publica
    assert pages.publish_draft(page, admin).blocks == [H1, H2]


def test_switched_on_the_editor_sends_to_review_from_the_screen(page, editor_only):
    flow_on()
    client = admin_client(editor_only)
    editor = reverse("administration:website_page_editor", args=[page.pk])
    assert "Envia a revisió" in client.get(editor).content.decode()
    url = reverse("administration:website_page_request_review", args=[page.pk])
    assert client.post(url, {"revision": "99"}).status_code == 409  # una revisió antiga: res
    assert not pages.in_review(page)
    client.post(url, {"revision": str(page.draft.revision)})
    assert pages.in_review(page)
    assert "Esborrany enviat a revisió" in client.get(editor).content.decode()


def _primary_publish_buttons(client, page):
    """Els botons principals de «Revisar i publicar» (design-system §15, regla D: un sol)."""
    import re

    html = client.get(reverse("administration:website_page_editor", args=[page.pk])).content
    section = html.decode().split('id="titol-publicar"', 1)[1].split("</section>", 1)[0]
    return re.findall(r'<button class="[^"]*boto-principal[^"]*"[^>]*>([^<]+)<', section)


def test_only_the_action_that_can_be_done_is_the_primary_button(page, admin):
    client = admin_client(admin)  # amb WP1b
    assert _primary_publish_buttons(client, page) == ["Publica l'esborrany"]
    flow_on()
    assert _primary_publish_buttons(client, page) == ["Envia a revisió"]  # publicar, desactivat
    pages.request_review(page, admin)
    assert _primary_publish_buttons(client, page) == ["Publica l'esborrany"]
