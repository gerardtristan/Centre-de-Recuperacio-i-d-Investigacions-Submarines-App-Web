"""Textos sobre un fons de color de la web (MAN-93, ENC-185): a cada fons, a cada accent de la
pàgina i als dos temes, tot el text d'aquests blocs té un contrast de 4,5:1 o més (WCAG AA). Hi ha
el dia del full de calendari de «Sortida destacada», «Places exhaurides», «Obre el mapa» i la ✓
d'una llista de comprovació. Només dades inventades."""

import datetime
import re

import pytest
from django.utils import timezone

from apps.activities.models import Activity
from apps.activities.tests.helpers import an_open_outing
from apps.website import pages
from apps.website.blocks import BACKGROUND
from apps.website.models import Page

from .conftest import make_admin, settle
from .test_web_blocs_carrusel_mapa_r18_13 import MAP_URL, _keys

pytestmark = pytest.mark.e2e

# [fons, text, contrast] de cada element amb text propi i de cada ✓. El canvas passa qualsevol color
# CSS (oklch, color-mix…) a sRGB; el fons és el primer opac, amb les capes transparents a sobre.
CONTRAST_JS = """() => {
  const ctx = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgba = c => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = c; ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (top, under) => under.map((v, i) => top[i] * top[3] + v * (1 - top[3]));
  const lum = c => { const [r, g, b] = c.map(v => { v /= 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const background = el => el ? over(rgba(getComputedStyle(el).backgroundColor),
    background(el.parentElement)) : [255, 255, 255];
  const ratio = (el, pseudo) => { const bg = background(el);
    const [a, b] = [lum(over(rgba(getComputedStyle(el, pseudo).color), bg)), lum(bg)]
      .sort((x, y) => y - x);
    return Math.round((a + 0.05) / (b + 0.05) * 100) / 100; };
  const found = [];
  for (const block of document.querySelectorAll('[class*="bloc-fons-"]')) {
    const fons = block.className.match(/bloc-fons-([a-z]+)/)[1];
    for (const el of block.querySelectorAll('*')) {
      const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
      if (own && !el.closest('.visualment-amagat'))
        found.push([fons, (el.closest('.bloc-llista-activitats') ? 'llista ' : '')
          + (el.className || el.textContent.trim()), ratio(el)]);
      if (el.matches('.es-comprovacio > li')) found.push([fons, '✓', ratio(el, '::marker')]);
    }
  }
  return found;
}"""


@pytest.mark.parametrize("accent", Page.Accent.values)
def test_el_text_es_llegeix_a_cada_fons_i_als_dos_temes(
    page, live_server, transactional_db, review, accent
):
    today = timezone.localdate()
    outing = an_open_outing(make_admin("cursos.prova", "courses_manager"))
    Activity.objects.filter(pk=outing.pk).update(
        max_places=0,  # «Places exhaurides»
        starts_on=today + datetime.timedelta(days=30),
        ends_on=today + datetime.timedelta(days=30),
        registration_closes_at=timezone.now() + datetime.timedelta(days=20),
    )
    editor = make_admin("editor.prova", "administrator")
    photo = _keys(editor)[3]
    upcoming = {"kind": "upcoming_activities", "title": "Properes activitats", "count": 1}
    blocks = []
    for background in BACKGROUND:
        columns = [
            [
                {"kind": "list", "title": "Per portar", "items": ["Banyador"], "style": "checks"},
                {"kind": "map", "media": photo, "url": MAP_URL, "caption": "El local del club"},
            ],
            [{**upcoming, "layout": "list"}],
        ]
        cards = [[{**upcoming, "layout": "cards"}]]  # fons propi: el seu color
        blocks += [
            {"kind": "section", "columns": columns, "background": background},
            {"kind": "section", "columns": cards, "background": background},
            {"kind": "featured_trip", "activity": outing.pk, "background": background},
        ]
    web = pages.save_page(None, actor=editor, slug="fons", title="Fons de color")[0]
    pages.publish_page(web, blocks, editor, look={"accent": accent})
    page.goto(f"{live_server.url}/fons/")
    review(f"fons-{accent}")

    unreadable = []
    for theme in ("light", "dark"):
        page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
        settle(page)
        found = page.evaluate(CONTRAST_JS)
        for background in BACKGROUND:
            seen = [what for fons, what, _ratio in found if fons == background]
            for name in ("convite-dia", "llista .*estat-avis", "bloc-mapa-text", "✓"):
                assert any(re.match(name, what) for what in seen), (theme, background, name)
        unreadable += [(theme, *row) for row in found if row[2] < 4.5]
    assert not unreadable, "\n".join(map(str, unreadable))
