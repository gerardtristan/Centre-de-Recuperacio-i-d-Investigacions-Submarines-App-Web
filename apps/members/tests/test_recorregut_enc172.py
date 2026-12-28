"""ENC-172 (design-system §6.42): la peça «Com va». El servidor decideix els estats; la peça els
pinta i els diu al lector de pantalla."""

from datetime import date

from django.template.loader import render_to_string
from django.utils.html import strip_tags

STAGES = [
    {"titol": "Inscripció", "estat": "feta", "data": date(2027, 2, 12), "detall": "Hi tens plaça"},
    {"titol": "Classes", "estat": "ara", "detall": "3 de 6 fetes"},
    {"titol": "Avaluació", "estat": "pendent", "detall": "Després de l'última classe"},
]


def render(**recorregut):
    return render_to_string("members/_recorregut.html", {"recorregut": recorregut})


def text(html):
    return " ".join(strip_tags(html).split())


def test_each_stage_says_its_number_and_state():
    html = render(etapes=STAGES)
    assert "Etapa 1 de 3, feta:" in text(html)
    assert "Etapa 2 de 3, ara:" in text(html)
    assert "Etapa 3 de 3, pendent:" in text(html)
    assert html.count('aria-current="step"') == 1
    assert "12/02/2027" in html


def test_a_rejected_stage_is_said_in_words():
    html = render(etapes=[{"titol": "Revisada", "estat": "rebutjada", "detall": "Falta el DNI"}])
    assert "Etapa 1 de 1, rebutjada:" in text(html)
    assert "Rebutjada</span>" in html
    assert "Falta el DNI" in html


def test_the_action_card_only_with_an_action():
    assert "Esperem una cosa teva" not in render(etapes=STAGES)
    html = render(etapes=STAGES, accio_text="Digues la talla", accio_url="/talla/")
    assert "Esperem una cosa teva" in html
    assert 'href="/talla/"' in html


def test_without_stages_or_action_nothing_is_shown():
    assert render(etapes=[]).strip() == ""


def test_two_journeys_on_a_page_do_not_share_ids():
    html = render_to_string(
        "members/_recorregut.html", {"recorregut": {"etapes": STAGES}, "id": "alta"}
    )
    assert 'id="alta-titol"' in html
    assert 'aria-labelledby="alta-titol"' in html
