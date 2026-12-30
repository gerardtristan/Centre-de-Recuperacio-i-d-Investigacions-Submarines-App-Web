"""Les peces del material (ENC-148, 150 i 151; design-system §6.48 a §6.50): el que diuen amb les
dades que reben. No toquen la base de dades."""

import pytest
from django.template.loader import render_to_string

from apps.previews.screens import material_costos, material_graella, material_llista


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
    assert "<form" not in html and "participant-" not in html and "cella-alerta" not in html


def test_the_optional_row_and_cell_keys():
    action = {"text": "Lliura", "url": "/lliura/", "camps": {"peca": 7}}
    cell = {"tipus": "Jaquet", "estat": "club", "alerta": True, "accio": action}
    row = {"id": 12, "nom": "Persona", "celles": [cell]}
    html = _render("_graella_material", graella={"tipus": [{"nom": "Jaquet"}], "files": [row]})
    assert 'id="participant-12"' in html and "No es pot lliurar" in html
    assert 'action="/lliura/"' in html and 'name="peca" value="7"' in html
    assert ": Jaquet, Persona</span></button>" in html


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
    assert 'name="size_7"' in html and "en vull" in html
    assert "€" not in html and "Preu" not in html


@pytest.mark.parametrize(("required", "shown"), [(0, False), (1, False), (2, True)])
def test_all_mine_only_with_two_required_or_more_and_hidden_without_javascript(required, shown):
    """ENC-180 (e): amb un de sol no estalvia res; el botó no envia el formulari."""
    rows = [{"id": n, "nom": f"Peça {n}"} for n in range(required)]
    material = {"obligatori": rows, "opcional": [{"id": 9, "nom": "Guants"}], "sense_preu": True}
    html = render_to_string("core/inscripcio/_material_tria.html", {"material": material})
    assert ('<button type="button" class="boto">Ho porto tot</button>' in html) is shown
    assert html.count("js/porto-tot.js") == int(shown)
    if shown:
        assert "S'han marcat 2 materials" in html
        assert 'Canvia els que no portis." hidden>' in html


def test_a_price_below_the_cost_is_said_before_saving():
    html = _render("_costos_material", costos=material_costos.CONTEXT["costos"])
    assert "El club hi perd 2,00" in html and "El club hi guanya 5,00" in html
    assert (
        "Desa igualment" in html and "no es cobren ni surten a cap pantalla del participant" in html
    )


def test_a_locked_line_cannot_be_typed_in():
    line = {"id": 1, "material": "Jaquet", "origen": "Club", "bloqueig": "Càrrec pagat"}
    html = _render("_costos_material", costos={"linies": [line]})
    assert html.count(" disabled>") == 3  # el cost, el preu i «Desa» sense adreça


def test_without_material_there_is_no_form():
    html = _render("_costos_material", costos={"linies": []})
    assert "Encara no hi ha material llogat" in html and "<form" not in html


def test_the_new_price_says_both_amounts_and_both_answers():
    html = _render("_canvi_preu", **{"canvi": material_costos.CONTEXT["canvi"]})
    for text in ("15,00", "18,00", "Accepto pagar", "No el vull llogar", "val el preu d"):
        assert text in html
