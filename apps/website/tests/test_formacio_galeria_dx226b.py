"""Formació i galeria de les pàgines inicials (T-DX-226b; auditoria de disseny P1-11, apartat 5.3).

La formació tenia cada curs dues vegades (text i cartell), l'índex del PDF i títols seguits. La
galeria feia servir el text alternatiu de les imatges d'Instagram com a títol (desbordava a 1280
i a 390 px), tenia un text «no copiat» i crides a inscriure's a activitats passades.
"""

import json
import re

import pytest
from django.utils import timezone

from apps.activities.models import Activity
from apps.activities.tests.helpers import a_course, an_entry, an_outing
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import initial_pages, pages
from apps.website.models import Page

pytestmark = pytest.mark.usefixtures("january_2027")


def blocks(slug):
    data = json.loads(initial_pages.DATA.read_text(encoding="utf-8"))
    return next(p for p in data["pages"] if p["slug"] == slug)["blocks"]


def text_of(block):
    return " ".join(str(block.get(k, "")) for k in ("title", "body", "text", "label"))


def test_the_gallery_has_no_alt_text_as_a_title_nor_leftovers_of_the_import():
    for block in blocks("galeria-d-activitats"):
        text = text_of(block)
        assert "la imatge anterior enllaça" not in text, block
        assert "no copiat" not in text, block
        assert "http" not in block.get("title", ""), block


def test_the_gallery_has_no_calls_to_sign_up_for_past_activities():
    """Totes les publicacions són d'activitats passades: cap formulari extern ni «places»."""
    stale = ("forms.gle", "playoffinformatica", "Places limitades", "Inscripcions obertes",
             "T’hi apuntes?", "Confirmeu assistència")  # fmt: skip
    for block in blocks("galeria-d-activitats"):
        text = text_of(block)
        assert not [s for s in stale if s in text], block
        assert not re.search(r"\[#\w+\]\(https://www\.instagram\.com/explore/tags/", text), block


def test_each_course_appears_once_without_the_pdf_index_nor_its_poster():
    page = blocks("formacio")
    assert not [b for b in page if b["kind"] in ("image", "image_text")]
    titles = [b.get("title") or b.get("text") for b in page]
    assert "Portada" not in titles and "Informació dels cursos" not in titles
    assert not [t for t in titles if t and "continuació" in t]
    assert titles.count("Batejos") == 1


def test_the_courses_text_is_in_catalan_and_does_not_repeat_the_title():
    for block in blocks("formacio"):
        body = block.get("body", "")
        assert not re.search(r"\by\b", body), block["title"]
        assert "ESTRELLAS" not in body
        first = body.split("\n", 1)[0]
        assert not (first.isupper() and first.rstrip(":").strip()), (block["title"], first)


def test_the_training_page_links_to_the_open_activities():
    targets = [b["target"] for b in blocks("formacio") if b["kind"] == "button"]
    assert "/activitats/" in targets and "/contacte/" in targets


def test_the_courses_text_has_requirements_and_no_price_written_by_hand():
    """P-726 B (decisió 131): un preu escrit dues vegades acaba desquadrat."""
    text = json.dumps(blocks("formacio"), ensure_ascii=False)
    assert "Requisits:" in text and not re.search(r"€|\beuros?\b|\bpreus?\b", text, re.IGNORECASE)


@pytest.mark.django_db
def test_the_training_page_shows_the_next_courses_with_the_price_of_the_activity(
    make_admin,  # noqa: F811
    client,
):
    manager = make_admin(Role.Code.COURSES_MANAGER)
    entry = an_entry(manager, name="Curs inventat B1", price_member_cents=43210)
    a_course(manager, entry, title="Curs inventat B1")
    an_outing(manager, title="Sortida inventada")
    Activity.objects.update(status=Activity.Status.OPEN, published_at=timezone.now())
    editor = make_admin(Role.Code.ADMINISTRATOR)
    initial_pages.load(editor)
    pages.publish_draft(Page.objects.get(slug="formacio"), editor)
    html = client.get("/formacio/").content.decode()
    assert "Curs inventat B1" in html and "432,10" in html
    assert "Sortida inventada" not in html  # només cursos
    assert "<em>" not in html  # els asteriscos de «1* - 2* - 3*» són estrelles, no cursiva
