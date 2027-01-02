"""T-DX-172, revisió del lot 2: un sol botó principal per pantalla (design-system §15.3, taula D) a
l'inici del soci amb l'avís del butlletí (T-M07-34) i a l'editor amb un bloc triat (T-M07-06a), i
la cel·la d'accions de les destacades (§T-DX-88, T-M07-29). Només dades inventades."""

import re

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.core.models import LegalText, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import featured, newsletter, pages
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_featured_29 import an_activity

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("january_2027")]
NOTICE = re.compile(r'<aside class="avis" aria-labelledby="avis-butlleti-titol">.*?</aside>', re.S)
DIALOG = re.compile(r"<dialog\b.*?</dialog>", re.S)


def test_the_newsletter_notice_does_not_add_a_second_primary_button(
    login_as, personal_account, client
):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")
    login_as(personal_account, AREA_PERSONAL)
    html = client.get(reverse("core:home")).content.decode()
    notice = NOTICE.search(html)
    assert notice and "boto-principal" not in notice.group(0)
    assert html.count("boto-principal") <= 1


def test_the_editor_with_a_block_chosen_has_one_primary_button(make_admin):  # noqa: F811
    president = make_admin(Role.Code.PRESIDENT)
    page = pages.save_page(None, actor=president, slug="un-principal", title="Un principal")[0]
    pages.save_draft(page, [block("heading", text="Inventat")], president)
    url = reverse("administration:website_page_editor", args=[page.pk]) + "?bloc=0"
    html = admin_client(president).get(url).content.decode()
    screen = DIALOG.sub("", html)  # un diàleg obert és una altra vista, amb el seu botó
    assert "Desa el bloc" in screen and screen.count("boto-principal") == 1


def test_the_featured_action_cell_has_no_label_on_mobile(login_as, make_admin):  # noqa: F811
    activity = an_activity(make_admin(Role.Code.COURSES_MANAGER), "Sortida inventada")
    editor = make_admin(Role.Code.ADMINISTRATOR)
    featured.add(activity.pk, actor=editor)
    client = login_as(editor, AREA_ADMIN)
    html = client.get(reverse("administration:website_featured")).content.decode()
    assert '<td class="cel-accions">' in html and 'data-etiqueta="Acció"' not in html
    assert '<span class="visualment-amagat">Accions</span>' in html
