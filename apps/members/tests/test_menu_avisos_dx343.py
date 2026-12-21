"""T-DX-343 (ENC-004; design-system §6.36): el menú del soci porta el punt on el contenidor és
tancat (el «+» de la barra, el grup «El meu compte», «Més» a l'escriptori) i el número a
«Avisos». Sense avisos sense llegir, res de tot això (ni text amagat). Només dades inventades."""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.core import notices
from apps.core.models import Notice
from apps.members.tests.test_cards import account_for, make_member

pytestmark = pytest.mark.django_db

PILL = re.compile(
    r'<span class="baliza-pindola safata-comptador">(\d+)'
    r'<span class="visualment-amagat"> avisos sense llegir</span></span>'
)
HIDDEN = "hi ha avisos sense llegir"


def menu(login_as, unread=0, read=0):
    account = account_for(make_member())
    for n in range(unread + read):
        notice = notices.create(account, f"Avís inventat {n}")
        if n >= unread:
            notices.mark_read(account, notice.pk)
    html = login_as(account, AREA_PERSONAL).get(reverse("core:home")).content.decode()
    return html[html.index('<nav class="ramillete"') :].split("</nav>")[0]


def test_unread_notices_put_the_dot_on_every_closed_container_of_the_path(login_as):
    nav = menu(login_as, unread=2, read=1)  # el llegit no compta
    button = re.search(r'<button class="ramillete-boto[^>]*>.*?</button>', nav, re.S).group(0)
    assert "safata-punt-amfitrio" in button and '<span class="safata-punt"' in button
    assert f"Més opcions · {HIDDEN}" in button
    summaries = re.findall(r"<summary class=\"ramillete-item\">(.*?)</summary>", nav, re.S)
    with_dot = [s for s in summaries if "baliza-punt" in s]
    assert len(summaries) == 5 and len(with_dot) == 1 and "El meu compte" in with_dot[0]
    more = re.search(r'<button class="ramillete-lateral-mes".*?</button>', nav, re.S).group(0)
    assert "baliza-punt" in more and HIDDEN in more


def test_the_number_is_on_the_avisos_entry_only(login_as):
    nav = menu(login_as, unread=2)
    assert set(PILL.findall(nav)) == {"2"}
    bar = nav[nav.index('class="ramillete-barra"') : nav.index('class="ramillete-menu"')]
    assert "safata-comptador" not in bar  # l'entrada és dins de «El meu compte», no a la barra
    anchors = re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', nav, re.S)
    assert {href for href, inner in anchors if "safata-comptador" in inner} == {
        reverse("core:notices")
    }


@pytest.mark.parametrize("unread, read", [(0, 0), (0, 2)])
def test_without_unread_notices_nothing_shows_not_even_hidden_text(login_as, unread, read):
    nav = menu(login_as, unread, read)
    assert "baliza-" not in nav and "safata-" not in nav and "sense llegir" not in nav
    assert 'aria-label="Més opcions"' in nav


def test_the_count_is_one_query_for_all_the_member_menus(login_as):
    """El menú es construeix a `_ramillete.html` i a `_personal_nav.html` de la mateixa pàgina
    (l'Inici té, a més, la seva targeta, que compta per la seva banda)."""
    account = account_for(make_member())
    notices.create(account, "Avís inventat")
    client = login_as(account, AREA_PERSONAL)
    with CaptureQueriesContext(connection) as queries:
        response = client.get(reverse("members:fees"))
    assert response.status_code == 200 and PILL.search(response.content.decode())
    assert len([q for q in queries if "core_notice" in q["sql"] and "COUNT" in q["sql"]]) == 1


def test_a_hundred_or_more_shows_99_plus_in_every_member_menu(login_as):
    account = account_for(make_member())
    Notice.objects.bulk_create([Notice(account=account, title=f"Avís {n}") for n in range(100)])
    html = login_as(account, AREA_PERSONAL).get(reverse("core:home")).content.decode()
    nav = html[html.index('<nav class="ramillete"') :].split("</nav>")[0]
    assert nav.count('safata-comptador">99+<') == 2 and ">100<" not in nav  # el ventall i el panell
