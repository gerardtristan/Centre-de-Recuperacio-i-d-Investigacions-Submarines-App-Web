"""Pàgines públiques i portada (T-M07-05; RN-M07-01, 02 i 04; CA-M07-01, 04, 13 i 14; P-772).
Només dades inventades."""

import pytest
from django.conf import settings
from django.urls import reverse

from apps.accounts.sessions import SESSION_HINT_COOKIE
from apps.activities.models import Activity
from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import pages
from apps.website.models import Page
from apps.website.public_pages import HOME_ENABLED
from apps.website.tests.test_featured_29 import NAME, an_activity

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("january_2027")]
TEXT = [{"kind": "text", "title": "Benvinguts", "body": "Text <script>alert(1)</script> inventat."}]
LOGIN = "accounts:login"
UPCOMING = {"kind": "upcoming_activities", "title": "Properes activitats", "count": 3}


@pytest.fixture
def editor(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def a_page(editor, slug="sortides-inventades", blocks=TEXT, publish=True, **fields):
    page = pages.save_page(None, actor=editor, slug=slug, title="Pàgina inventada", **fields)[0]
    if publish:
        pages.publish_page(page, blocks, editor, "Primera")
    page.refresh_from_db()
    return page


def home_on():
    Setting.objects.filter(key=HOME_ENABLED).update(initial_value=True)


def test_ca_m07_01_draft_and_retired_are_not_found_and_the_published_one_is_seen(client, editor):
    draft = a_page(editor, slug="esborrany-inventat", publish=False)
    assert client.get(f"/{draft.slug}/").status_code == 404
    page = a_page(editor)
    response = client.get(f"/{page.slug}/")
    html = response.content.decode()
    assert response.status_code == 200 and "Benvinguts" in html and "Pàgina inventada" in html
    # CA-M07-13: el text surt escapat; CA-M07-14: la CSP del mateix origen.
    assert "<script>alert" not in html
    assert response["Content-Security-Policy"].startswith("default-src 'self'")
    pages.retire_page(page, editor)
    assert client.get(f"/{page.slug}/").status_code == 404


def test_the_public_sees_the_last_version_not_the_draft(client, editor):
    page = a_page(editor)
    pages.save_draft(page, [{**TEXT[0], "title": "Canvi sense publicar"}], editor)
    assert "Canvi sense publicar" not in client.get(f"/{page.slug}/").content.decode()
    pages.publish_draft(page, editor)
    assert "Canvi sense publicar" in client.get(f"/{page.slug}/").content.decode()


def test_p772_the_home_is_the_member_area_entry_while_the_switch_is_off(client, editor):
    a_page(editor, slug="inici", template=Page.Template.HOME)
    response = client.get("/")
    assert response.status_code == 302 and response["Location"].startswith(reverse(LOGIN))


def test_p772_switched_on_without_a_published_home_still_goes_to_the_entry(client, editor):
    home_on()
    a_page(editor, slug="inici", template=Page.Template.HOME, publish=False)
    a_page(editor, slug="una-altra")  # publicada, però no és la portada
    assert client.get("/").status_code == 302


def test_ca_m07_04_the_home_shows_published_activities_without_names(client, editor, make_admin):  # noqa: F811
    home_on()
    manager = make_admin(Role.Code.COURSES_MANAGER)
    for title in ("Sortida u", "Sortida dos", "Sortida tres"):
        an_activity(manager, title)
    an_activity(manager, "Sortida en esborrany", status=Activity.Status.DRAFT)
    a_page(editor, slug="inici", blocks=[UPCOMING], template=Page.Template.HOME)
    response = client.get("/")
    html = response.content.decode()
    assert response.status_code == 200 and response["Content-Security-Policy"]
    assert all(t in html for t in ("Sortida u", "Sortida dos", "Sortida tres"))
    assert "Sortida en esborrany" not in html and NAME not in html


def test_the_home_is_the_first_published_home_by_menu_order(client, editor):
    home_on()
    a_page(editor, slug="inici", blocks=TEXT, template=Page.Template.HOME, menu_order=2)
    other = [{**TEXT[0], "title": "Portada primera"}]
    a_page(editor, slug="portada-2", blocks=other, template=Page.Template.HOME, menu_order=1)
    assert "Portada primera" in client.get("/").content.decode()


def test_a_member_with_a_session_keeps_the_member_area(login_as, personal_account, editor):
    home_on()
    a_page(editor, slug="inici", template=Page.Template.HOME)
    html = login_as(personal_account, "personal").get("/").content.decode()
    assert "Benvinguts" not in html


def test_who_had_a_session_htmx_and_post_go_to_the_entry_as_always(client, editor):
    home_on()
    a_page(editor, slug="inici", template=Page.Template.HOME)
    assert client.get("/", headers={"HX-Request": "true"}).status_code == 401
    assert client.post("/").status_code == 302
    client.cookies[SESSION_HINT_COOKIE] = "1"  # «La sessió ha caducat», com sempre
    assert client.get("/").status_code == 401


def test_ca_m07_15_no_cookie_beyond_session_and_csrf(client, editor):
    home_on()
    a_page(editor, slug="inici", template=Page.Template.HOME)
    page = a_page(editor)
    allowed = {settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME}
    for url in ("/", f"/{page.slug}/"):
        assert set(client.get(url).cookies) <= allowed
