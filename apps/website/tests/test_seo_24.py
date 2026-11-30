"""SEO de la web pública (T-M07-24; RN-M07-18, CA-M07-27): mapa del lloc, robots, adreça
canònica i redireccions. Només dades inventades."""

import pytest
from django.test import override_settings

from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import news, pages
from apps.website.models import Redirect, _valid_menu_url

pytestmark = pytest.mark.django_db
TEXT = [{"kind": "text", "title": "Benvinguts", "body": "Text inventat."}]
SITE = "https://web.example"


@pytest.fixture
def editor(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def _published(editor, slug="sortides-inventades"):
    page = pages.save_page(None, actor=editor, slug=slug, title="Sortides")[0]
    pages.publish_page(page, TEXT, editor, "Primera")
    page.refresh_from_db()
    return page


def test_ca_m07_27_old_address_of_a_published_page_is_a_301_to_the_new_one(client, editor):
    page = _published(editor)
    pages.save_page(page, actor=editor, slug="sortides-noves")
    response = client.get("/sortides-inventades/")
    assert response.status_code == 301
    assert response["Location"] == "/sortides-noves/"
    # Un segon canvi: les dues adreces anteriors porten a l'actual, sense cadena.
    pages.save_page(page, actor=editor, slug="sortides-2027")
    for old in ("/sortides-inventades/", "/sortides-noves/"):
        assert client.get(old)["Location"] == "/sortides-2027/"


def test_no_redirect_for_a_draft_a_retired_page_or_an_unknown_address(client, editor):
    draft = pages.save_page(None, actor=editor, slug="esborrany-inventat", title="E")[0]
    pages.save_page(draft, actor=editor, slug="esborrany-nou")
    assert not Redirect.objects.exists()
    page = _published(editor)
    pages.save_page(page, actor=editor, slug="sortides-noves")
    pages.retire_page(page, editor)
    assert client.get("/sortides-inventades/").status_code == 404
    assert client.get("/no-existeix/").status_code == 404


def test_returning_to_an_old_address_drops_its_redirect(client, editor):
    page = _published(editor)
    pages.save_page(page, actor=editor, slug="sortides-noves")
    pages.save_page(page, actor=editor, slug="sortides-inventades")
    assert list(Redirect.objects.values_list("from_path", flat=True)) == ["/sortides-noves/"]
    # Una pàgina nova pren l'adreça d'una redirecció: és seva.
    other = _published(editor, "altra-inventada")
    pages.save_page(other, actor=editor, slug="altra-nova")
    pages.save_page(None, actor=editor, slug="altra-inventada", title="Nova")
    assert not Redirect.objects.filter(from_path="/altra-inventada/").exists()


@override_settings(PUBLIC_SITE_URL=SITE)
def test_sitemap_lists_only_what_is_published(client, editor):
    _published(editor)
    pages.save_page(None, actor=editor, slug="esborrany-inventat", title="E")
    shown = news.publish(
        news.save_news(None, actor=editor, slug="nova-publicada", title="N", body="T.",
                       date="2026-11-01"), actor=editor,
    )  # fmt: skip
    news.save_news(None, actor=editor, slug="nova-esborrany", title="N", body="T.",
                   date="2026-11-01")  # fmt: skip
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/xml"
    body = response.content.decode()
    for path in ("/sortides-inventades/", f"/noticies/{shown.slug}/", "/noticies/", "/ajuda/"):
        assert f"<loc>{SITE}{path}</loc>" in body
    assert "esborrany" not in body


@override_settings(PUBLIC_SITE_URL=SITE, ADMIN_URL_PATH="entrada-inventada")
def test_robots_points_to_the_sitemap_and_does_not_name_the_admin_entry(client):
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    body = response.content.decode()
    assert f"Sitemap: {SITE}/sitemap.xml" in body
    assert "entrada-inventada" not in body and "gestio" not in body


@override_settings(PUBLIC_SITE_URL=SITE)
def test_public_screens_carry_the_canonical_address_without_the_query(client):
    response = client.get("/ajuda/?q=boia")
    assert f'<link rel="canonical" href="{SITE}/ajuda/">' in response.content.decode()
    response = client.get("/noticies/")
    assert f'<link rel="canonical" href="{SITE}/noticies/">' in response.content.decode()


def test_menu_rejects_an_address_that_only_the_page_route_resolves():
    """`/<slug>/` sempre resol: el menú no l'accepta com a adreça (una pàgina, amb `page`)."""
    assert not _valid_menu_url("/no-existeix/")
    assert _valid_menu_url("/noticies/")
