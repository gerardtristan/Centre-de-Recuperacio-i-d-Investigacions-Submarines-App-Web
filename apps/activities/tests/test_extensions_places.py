"""Punts d'extensió del lloc i del cost de material previst (part de la T-M02-40; RN-M03-23 i
RN-M09-06). Sense base de dades."""

import pytest
from django.core.exceptions import ImproperlyConfigured

from apps.activities import extensions


@pytest.fixture(autouse=True)
def clean_registries(monkeypatch):
    monkeypatch.setattr(extensions, "_place_sections", {})
    monkeypatch.setattr(extensions, "_material_forecast", [])


def section(key="material.usual_centre", **extra):
    fields = {
        "key": key,
        "label": "Centre habitual",
        "fields": lambda place, viewer: {},
        "save": lambda place, data, by: None,
    }
    return extensions.PlaceSection(**{**fields, **extra})


def test_les_seccions_del_lloc_es_registren_en_ordre_i_amb_clau_unica():
    first, second = section(), section(key="altre.bloc")
    extensions.register_place_section(first)
    extensions.register_place_section(second)
    assert extensions.place_sections() == [first, second]
    with pytest.raises(ImproperlyConfigured):
        extensions.register_place_section(section())


@pytest.mark.parametrize(
    "bad",
    [
        object(),
        section(fields=None),
        section(save="no"),
        section(key=""),
        section(label=""),
    ],
)
def test_una_seccio_del_lloc_mal_feta_es_un_error_de_programacio(bad):
    with pytest.raises(ImproperlyConfigured):
        extensions.register_place_section(bad)


def test_sense_calculador_no_hi_ha_cost_previst():
    assert extensions.material_forecast(object()) is None


def test_un_sol_calculador_del_cost_de_material():
    def calculator(activity):
        return 2500

    extensions.register_material_forecast(calculator)
    extensions.register_material_forecast(calculator)  # el mateix, dues vegades: res
    assert extensions.material_forecast(object()) == 2500
    with pytest.raises(ImproperlyConfigured):
        extensions.register_material_forecast(lambda activity: 0)
    with pytest.raises(ImproperlyConfigured):
        extensions.register_material_forecast("no")
