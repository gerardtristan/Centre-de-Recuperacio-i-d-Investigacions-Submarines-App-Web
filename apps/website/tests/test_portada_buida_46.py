"""Portada sense activitats (T-M07-46; CA-M07-04): «Ara no hi ha cap activitat oberta» i l'enllaç
al butlletí, només amb `website.newsletter_enabled` encès. Només dades inventades."""

import pytest
from django.template.loader import render_to_string
from django.urls import reverse

from apps.core.models import Setting
from apps.website import newsletter

pytestmark = pytest.mark.django_db
LINK = "Subscriu-te al butlletí"


def _render(kind):
    block = {"kind": kind, "title": "Properes", "items": [], "layout": "cards"}
    return render_to_string(f"website/blocs/{kind}.html", {"block": block, "page": None})


def test_ca_m07_04_no_activities_says_so_without_the_newsletter_link_while_it_is_off():
    html = _render("upcoming_activities")
    assert "Ara no hi ha cap activitat oberta." in html
    assert LINK not in html and reverse("website:newsletter") not in html


def test_ca_m07_04_with_the_newsletter_on_the_empty_state_links_to_it_only_in_upcoming():
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    html = _render("upcoming_activities")
    assert f'href="{reverse("website:newsletter")}"' in html and LINK in html
    # Les destacades i les fetes fan servir el mateix fragment, sense l'enllaç.
    assert LINK not in _render("featured_activities") and LINK not in _render("past_activities")
