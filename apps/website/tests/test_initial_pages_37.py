"""Pàgines inicials de l'editor amb el contingut de cris1954.cat i el mateix menú (T-M07-37,
decisió 106). Es creen en esborrany, amb el registre, una sola vegada; res no es publica."""

import json
import re
from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.http import Http404

from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import initial_pages, pages
from apps.website.models import Menu, MenuItem, Page, PageDraft, PageVersion, SiteChrome

pytestmark = pytest.mark.django_db
SLUGS = {"inici", "formacio", "galeria-d-activitats", "galeria", "avis-legal",
         "politica-de-galetes"}  # fmt: skip


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def labels(code):
    return list(MenuItem.objects.filter(menu__code=code).values_list("label", flat=True))


def test_the_pages_are_drafts_with_the_same_menu(admin):
    made = initial_pages.load(admin)
    assert made["pages"] == 6
    # «formacio» i «galeria» són de la llista inicial (`0002`) i s'omplen; les altres, noves.
    assert set(PageDraft.objects.values_list("page__slug", flat=True)) == SLUGS
    assert Page.objects.get(slug="formacio").title == "Formació i cursos"
    assert set(Page.objects.values_list("status", flat=True)) == {Page.Status.DRAFT}
    assert not PageVersion.objects.exists()  # res no es publica
    assert PageDraft.objects.count() == 6
    assert labels("principal") == [
        "Inici", "Qui som", "Serveis", "On som", "Informació cursos", "Breu història CRIS",
        "Coneix la teva Federativa!", "Fes-te soci", "Activitats", "Galeria de fotos",
        "Botiga per als socis", "Botiga per a tothom", "Compra de llibres", "Notícies", "Ajuda",
        "Galeria d'activitats",
    ]  # fmt: skip
    assert labels("peu") == ["Avís legal", "Política de galetes"]
    cursos = MenuItem.objects.get(label="Informació cursos")
    assert cursos.page.slug == "formacio"
    assert SiteChrome.objects.count() == 1
    assert AuditEntry.objects.filter(action="website.menu_item_saved").exists()


def test_loading_again_changes_nothing_that_exists(admin):
    initial_pages.load(admin)
    page = Page.objects.get(slug="inici")
    pages.save_draft(page, [{"kind": "heading", "text": "Canviada", "level": 2}], admin)
    assert initial_pages.load(admin) == {"pages": 0, "links": 0}
    assert PageDraft.objects.get(page=page).blocks[0]["text"] == "Canviada"
    assert MenuItem.objects.filter(menu__code="principal").count() == 16
    assert SiteChrome.objects.count() == 1


def test_the_photos_are_put_in_when_they_are_in_the_library(admin):
    key = "00000000-0000-4000-8000-000000000001"
    initial_pages.load(admin, {"qui-som-tres-bussejadors-historics.jpg": key})
    first = PageDraft.objects.get(page__slug="inici").blocks[0]
    assert first["kind"] == "image_text" and first["media"] == key
    images = [b for b in PageDraft.objects.get(page__slug="galeria-d-activitats").blocks
              if b["kind"] == "image"]  # fmt: skip
    assert images and all("media" not in b for b in images)  # sense la foto, el camp buit


@pytest.mark.parametrize("role", [Role.Code.SECRETARY, Role.Code.TREASURER])
def test_without_wp1_and_wp9_nothing_is_created(make_admin, role):  # noqa: F811
    with pytest.raises(Http404):
        initial_pages.load(make_admin(role))
    assert not PageDraft.objects.exists() and not Menu.objects.filter(code="peu").exists()
    assert not Page.objects.filter(slug="inici").exists()


def test_the_content_has_no_personal_data():
    text = initial_pages.DATA.read_text(encoding="utf-8")
    assert "[persona" not in text and "gmail" not in text.lower()
    data = json.loads(text)
    photos = {b["media"] for p in data["pages"] for b in p["blocks"] if "media" in b}
    for photo in photos:  # només fotos de la 107 que són al repositori
        assert (initial_pages.DATA.parents[2] / "static/img/web/cris1954" / photo[1:]).exists()


def test_the_content_has_no_internal_codes():
    """P-1131 C (decisió 130): cap referència nostra enmig d'un text que llegeix un visitant."""
    data = json.loads(initial_pages.DATA.read_text(encoding="utf-8"))
    code = re.compile(r"\b(?:(?:P|Q|ENC|RN|CA|T)-[\dM]\w*|(?:mòdul|decisió) \d+)", re.IGNORECASE)
    assert code.findall("Tel. (P-728), ENC-057, T-M07-37 i mòdul 07") and not code.findall("P. 12")
    for page in data["pages"]:
        text = re.sub(r"https?://[^\s)\"]+", "", json.dumps(page, ensure_ascii=False))
        assert code.findall(text) == [], page["slug"]
        assert "[A v" not in text, page["slug"]


def test_the_magazine_is_recommended_with_text_and_a_link_without_its_cover():
    """P-727 B (decisió 131): la coberta és d'un tercer."""
    data = json.loads(initial_pages.DATA.read_text(encoding="utf-8"))
    home = next(p for p in data["pages"] if p["slug"] == "inici")["blocks"]
    magazine = [b for b in home if "acusub" in json.dumps(b).lower()]
    assert [b["kind"] for b in magazine] == ["text"]
    assert "https://acusub.com/" in magazine[0]["body"]


def test_the_command_needs_an_account_with_the_permissions(admin, make_admin):  # noqa: F811
    with pytest.raises(CommandError):
        call_command("carrega_pagines_inicials", "--compte", "no-hi-es")
    with pytest.raises(CommandError):
        call_command("carrega_pagines_inicials", "--compte", make_admin(Role.Code.SECRETARY).login)
    out = StringIO()
    call_command("carrega_pagines_inicials", "--compte", admin.login, stdout=out)
    assert "Pàgines noves: 6." in out.getvalue()
