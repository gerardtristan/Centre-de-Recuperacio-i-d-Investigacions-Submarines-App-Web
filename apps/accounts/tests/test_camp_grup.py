"""`accounts/_camp.html` amb un grup de caselles o botons: no hi ha cap camp únic on apuntar
l'etiqueta, i el grup porta el nom i l'ajuda."""

import pytest
from django import forms
from django.template.loader import render_to_string


@pytest.mark.parametrize("widget", [forms.CheckboxSelectMultiple, forms.RadioSelect])
def test_a_group_is_named_and_has_no_empty_label(widget):
    class Form(forms.Form):
        rols = forms.ChoiceField(
            label="Rols", help_text="Tria'n un.", choices=[("a", "A")], widget=widget
        )

    html = render_to_string("accounts/_camp.html", {"field": Form()["rols"]})
    assert 'for=""' not in html
    assert 'role="group" aria-labelledby="id_rols_label"' in html
    assert 'aria-describedby="id_rols_helptext"' in html
    assert 'id="id_rols_label">Rols<' in html


def test_a_single_field_keeps_its_label():
    class Form(forms.Form):
        nom = forms.CharField(label="Nom")

    html = render_to_string("accounts/_camp.html", {"field": Form()["nom"]})
    assert '<label for="id_nom">Nom</label>' in html
    assert 'role="group"' not in html
