"""Les peces del material (ENC-148, 150 i 151; design-system §6.48 a §6.50): el que diuen amb les
dades que reben. No toquen la base de dades."""

from django.template.loader import render_to_string

from apps.previews.screens import material_graella, material_llista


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


def test_an_inherited_line_cannot_be_removed_and_leads_to_its_list():
    html = _render("_llista_material", **material_llista.CONTEXT)
    assert html.count('name="treu"') == 1  # només la línia pròpia (decisió 138)
    assert html.count('<a href="#">Busseig</a>') == 7  # les sis heretades i la llista del costat
    assert "Pròpia de MINKA" in html and 'name="obligatori_1"' not in html


def test_a_list_without_permission_is_only_read():
    llista = material_llista.CONTEXT["llista"] | {"pot_editar": False}
    html = _render("_llista_material", llista=llista)
    assert 'name="treu"' not in html and "afegeix_fila" not in html and "Desa la llista" not in html


def test_the_new_row_only_shows_when_asked_for():
    assert "nou_tipus" not in _render("_llista_material", **material_llista.CONTEXT)
    row = {"fila_nova": {"tipus": [{"valor": 9, "nom": "Guants"}]}}
    html = _render("_llista_material", llista=material_llista.CONTEXT["llista"] | row)
    assert 'name="nou_tipus"' in html and "afegeix_fila" not in html


def test_an_optional_piece_with_a_size_asks_for_it_and_no_price_is_shown_when_off():
    material = {
        "sense_preu": True,
        "obligatori": [],
        "opcional": [{"id": 7, "nom": "Guants", "preu_centims": 200, "mida_tipus": "size"}],
    }
    html = render_to_string("core/inscripcio/_material_tria.html", {"material": material})
    assert 'name="size_7"' in html and "el vull" in html
    assert "€" not in html and "Preu" not in html
