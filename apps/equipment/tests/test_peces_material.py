"""Les peces del material (ENC-148, 150 i 151; design-system §6.48 a §6.50): el que diuen amb les
dades que reben. No toquen la base de dades."""

from django.template.loader import render_to_string

from apps.previews.screens import material_graella


def _render(template, **context):
    return render_to_string(f"equipment/{template}.html", context)


def test_every_cell_says_its_state_in_words():
    html = _render("_graella_material", **material_graella.CONTEXT)
    for text in ("Propi", "Club", "Centre", "Per assignar", "Sense resposta", "No el demana"):
        assert text in html


def test_a_cell_without_an_address_is_not_a_link():
    cell = {"tipus": "Jaquet", "estat": "centre", "detall": "talla M"}
    graella = {"tipus": [{"nom": "Jaquet"}], "files": [{"nom": "Persona", "celles": [cell]}]}
    html = _render("_graella_material", graella=graella)
    assert "<a " not in html and "data-dialeg" not in html


def test_the_empty_grid_says_why():
    no_types = _render("_graella_material", graella={"tipus": [], "files": []})
    assert "Aquesta activitat no demana cap material." in no_types
    nobody = _render("_graella_material", graella={"tipus": [{"nom": "Jaquet"}], "files": []})
    assert "encara no té cap participant confirmat" in nobody and 'colspan="2"' in nobody
