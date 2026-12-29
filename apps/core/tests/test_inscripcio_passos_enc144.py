"""ENC-144 (§6.47): els passos i el pas del material. La peça envia els mateixos noms que el bloc de
material de la inscripció i no calcula cap import."""

from django.template.loader import render_to_string

STEPS = [{"titol": "Persona", "estat": "fet"}, {"titol": "Material", "estat": "ara"}]


def material(**extra):
    data = {"obligatori": [], "resum": {"linies": [], "total_centims": 0}} | extra
    return render_to_string("core/inscripcio/_material.html", {"material": data})


def test_the_current_step_is_the_only_one_marked():
    out = render_to_string("core/_passos.html", {"passos": STEPS})
    assert out.count('aria-current="step"') == 1 and "es-fet" in out


def test_each_item_sends_the_names_of_the_enrolment_block():
    row = {"id": 7, "nom": "Neoprè", "tria": "need", "mida_tipus": "size", "mida": "M"}
    out = material(obligatori=[row | {"preu_centims": 1200}], accio_url="/x/")
    assert 'name="need_7" value="need" checked' in out
    assert 'name="size_7" value="M"' in out
    assert "12,00" in out and "disabled" not in out


def test_an_item_without_price_shows_a_dash_and_free_is_zero():
    row = {"id": 8, "nom": "Aletes", "tria": "own", "mida_tipus": ""}
    assert "0,00" not in material(obligatori=[row | {"preu_centims": None}]).split("<dl>")[0]
    assert "0,00" in material(obligatori=[row | {"preu_centims": 0}]).split("<dl>")[0]


def test_without_material_it_says_so_and_cannot_continue_without_an_address():
    out = material()
    assert "Aquesta activitat no demana cap material." in out
    assert "disabled" in out
