"""Avís legal i política de galetes del C.R.I.S. (T-DX-226; auditoria de disseny P1-11, RGPD).

Substitueixen el text de la web anterior, que descrivia un altre lloc (WordPress, Elementor,
reCAPTCHA, www.cris.barcelona). Són contingut de les pàgines inicials: es carreguen en esborrany i
no es publiquen fins que el propietari en validi el text. Les dades del club que no són a
`docs/context-projecte.md` porten «[A validar]».
"""

import json

import pytest
from django.conf import settings

from apps.accounts.sessions import SESSION_HINT_COOKIE
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import blocks, initial_pages
from apps.website.models import Page, PageVersion

SLUGS = ("avis-legal", "politica-de-galetes")


def page_text(slug):
    data = json.loads(initial_pages.DATA.read_text(encoding="utf-8"))
    page = next(p for p in data["pages"] if p["slug"] == slug)
    return page, json.dumps(page["blocks"], ensure_ascii=False)


@pytest.mark.parametrize("slug", SLUGS)
def test_no_trace_of_the_old_site_or_of_internal_codes(slug):
    _page, text = page_text(slug)
    for old in ("WordPress", "Elementor", "reCAPTCHA", "cris.barcelona", "Nominalia", "P-730",
                "cris@cris.es", "Functional", "gestoria"):  # fmt: skip
        assert old not in text, old


@pytest.mark.parametrize("slug", SLUGS)
def test_the_blocks_are_valid_for_publishing(slug):
    page, _text = page_text(slug)
    blocks.validate(page["blocks"], publishing=True)


def test_the_legal_notice_names_the_club_and_marks_what_is_not_known():
    _page, text = page_text("avis-legal")
    assert "Centre de Recuperació i d'Investigacions Submarines" in text
    assert "cris1954.cat" in text and "cris@cris1954.cat" in text
    assert "Moll de la Vela, 1, Sant Adrià de Besòs" in text  # docs/context-projecte.md
    assert "**NIF:** [A validar]" in text and "**Representant:** [A validar]" in text
    assert "Unió Europea" in text and "/politica-de-galetes/" in text


def test_the_cookie_policy_lists_the_cookies_the_platform_really_sets():
    _page, text = page_text("politica-de-galetes")
    for cookie in (settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME, SESSION_HINT_COOKIE):
        assert f"**{cookie}**" in text, cookie
    assert "No fem servir cap galeta d'analítica" in text
    assert "cris-tema" in text and "youtube-nocookie.com" in text


@pytest.mark.django_db
def test_both_pages_are_loaded_as_drafts_and_never_published(make_admin):  # noqa: F811
    initial_pages.load(make_admin(Role.Code.ADMINISTRATOR))
    for slug in SLUGS:
        page = Page.objects.get(slug=slug)
        assert page.status == Page.Status.DRAFT
        assert not PageVersion.objects.filter(page=page).exists()
