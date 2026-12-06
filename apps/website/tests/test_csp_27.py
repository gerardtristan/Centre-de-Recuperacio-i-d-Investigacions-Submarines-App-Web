"""CSP de la web pública (T-M07-27; RN-M07-20, CA-M07-14). Les proves de l'XSS (CA-M07-24), de
les pujades (CA-M07-28) i del vídeo (CA-M07-25) són a `test_render_106`, `test_uploads_106` i
`test_video_23`; la consola sense errors de CSP, a l'e2e `test_web_publica_csp`. Només dades
inventades."""

import re

import pytest
from django.urls import get_resolver

from apps.core.models import Setting

pytestmark = pytest.mark.django_db
PUBLIC = ["/noticies/", "/ajuda/", "/ajuda/?q=boia", "/robots.txt", "/sitemap.xml"]


def _youtube(on: bool):
    Setting.objects.filter(key="website.youtube_enabled").update(initial_value=on)


@pytest.mark.parametrize("path", PUBLIC)
def test_rn_m07_20_public_screens_are_same_origin_only(client, path):
    _youtube(False)
    policy = client.get(path)["Content-Security-Policy"]
    assert "default-src 'self'" in policy
    assert "youtube" not in policy and "unsafe" not in policy
    assert "sha256-" not in policy  # T-DX-185: cap estil en línia admès


def test_the_base_turns_off_the_inline_style_of_htmx(client):
    """T-DX-185: l'HTMX llegeix la configuració abans de carregar-se i no posa cap `<style>`."""
    html = client.get("/noticies/").content.decode()
    meta = html.index('<meta name="htmx-config" content=\'{"includeIndicatorStyles":false}\'>')
    assert meta < html.index("vendor/htmx/htmx.min.js")


def test_rn_m07_20_youtube_frames_only_with_the_switch_on(client):
    _youtube(True)
    policy = client.get("/noticies/")["Content-Security-Policy"]
    assert "frame-src https://www.youtube-nocookie.com" in policy
    assert policy.count("https:") == 1


def test_every_route_of_the_public_web_carries_the_policy():
    """També la de les pàgines (`/<slug>/`) i les que vinguin: la posa `urls.py`."""
    from apps.website import urls

    assert all(getattr(entry.callback, "csp", False) for entry in urls.urlpatterns)


def test_the_policy_keeps_the_login_declaration_of_each_view():
    public = {p.name for p in get_resolver().url_patterns[-1].url_patterns
              if not getattr(p.callback, "login_required", True)}  # fmt: skip
    assert {"news_list", "help", "sitemap", "robots", "page"} <= public
    assert "my_newsletter" not in public


@pytest.mark.parametrize("path", ["/noticies/", "/ajuda/"])
def test_ca_m07_14_every_resource_of_a_public_screen_is_same_origin(client, path):
    html = client.get(path).content.decode()
    tags = re.findall(r"<(?:script|link|img|video|iframe|source)\b[^>]*>", html)
    assert tags
    for tag in tags:
        for url in re.findall(r'\b(?:src|href)="([^"]*)"', tag):
            if 'rel="canonical"' in tag:
                continue  # l'adreça de la pàgina, no un recurs
            assert url.startswith("/") and not url.startswith("//"), tag
