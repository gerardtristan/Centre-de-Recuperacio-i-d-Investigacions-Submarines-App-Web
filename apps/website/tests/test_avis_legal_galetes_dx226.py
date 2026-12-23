"""Avís legal i política de galetes del C.R.I.S. (T-DX-226; auditoria de disseny P1-11, RGPD).

Substitueixen el text de la web anterior, que descrivia un altre lloc (WordPress, Elementor,
reCAPTCHA, www.cris.barcelona). Són contingut de les pàgines inicials: es carreguen en esborrany,
amb l'avís «Text provisional» a dalt fins que la junta els aprovi (ENC-067; P-1132 C i P-730 B,
decisió 131). Les dades del club són les dels textos legals de la 00; les que no se saben ho diuen.
"""

import json
import re

import pytest
from django.conf import settings
from django.urls import reverse

from apps.accounts.sessions import (
    ADMIN_IDLE_SECONDS,
    PERSONAL_IDLE_SECONDS,
    SESSION_HINT_COOKIE,
)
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


@pytest.mark.parametrize("slug", SLUGS)
def test_the_provisional_notice_is_the_first_thing_on_the_page(slug):
    page, text = page_text(slug)
    first = page["blocks"][0]
    assert (first["kind"], first["tone"]) == ("callout", "warning")
    assert first["title"] == "Text provisional" and "junta" in first["body"]
    assert "[A v" not in text  # cap marca nostra al text que llegeix un visitant


def test_the_legal_notice_names_the_club_and_marks_what_is_not_known():
    _page, text = page_text("avis-legal")
    assert "Centre de Recuperació i d'Investigacions Submarines" in text
    assert "cris1954.cat" in text and "cris@cris1954.cat" in text
    # Les mateixes dades que la política de privacitat de la 00, i un enllaç per llegir-la.
    privacy = (settings.BASE_DIR / "apps/core/legal_texts/privacy.txt").read_text(encoding="utf-8")
    for known in ("G61454070", "Moll de la Vela, 1, 08930 Sant Adrià de Besòs (Barcelona)"):
        assert known in text and known in privacy
    assert f"({reverse('core:privacy')})" in text
    assert text.count("pendent de completar") == 2  # la inscripció registral i el representant
    assert "Unió Europea" in text and "/politica-de-galetes/" in text


def test_the_cookie_policy_lists_the_cookies_the_platform_really_sets():
    _page, text = page_text("politica-de-galetes")
    for cookie in (settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME, SESSION_HINT_COOKIE):
        assert f"**{cookie}**" in text, cookie
    assert "No fem servir cap galeta d'analítica" in text
    assert "youtube-nocookie.com" in text


def test_the_cookie_policy_lists_what_the_scripts_really_keep_in_the_browser():
    """Les claus de `localStorage` i `sessionStorage` del nostre JavaScript, ni una més ni una
    menys: «cris-pista-carnet» hi sortia i ja no es desa enlloc."""
    scripts = [
        p.read_text(encoding="utf-8") for p in (settings.BASE_DIR / "static/js").glob("*.js")
    ]
    kept = {key for s in scripts if "Storage.setItem(CLAU" in s
            for key in re.findall(r"var CLAU = '([^']+)'", s)}  # fmt: skip
    assert sum(s.count("Storage.setItem(") for s in scripts) == len(kept) == 2
    _page, text = page_text("politica-de-galetes")
    assert set(re.findall(r"\*\*(cris-[a-z-]+)\*\*", text)) == kept
    assert f"Dura {PERSONAL_IDLE_SECONDS // 86400} dies sense activitat" in text
    assert f"{ADMIN_IDLE_SECONDS // 60} minuts a l'administració" in text


@pytest.mark.django_db
def test_both_pages_are_loaded_as_drafts_and_never_published(make_admin):  # noqa: F811
    initial_pages.load(make_admin(Role.Code.ADMINISTRATOR))
    for slug in SLUGS:
        page = Page.objects.get(slug=slug)
        assert page.status == Page.Status.DRAFT
        assert not PageVersion.objects.filter(page=page).exists()
