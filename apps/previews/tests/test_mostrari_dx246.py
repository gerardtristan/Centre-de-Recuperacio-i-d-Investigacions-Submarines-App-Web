"""T-DX-246 (auditoria T-DX-220, P2 «Relleu i previsualitzacions»): els blocs de la web, el
selector de persones i les peces del llistat (ENC-119) són mostraris d'un component, no
pantalles. L'índex els posa a part, sota
«Mostrari del sistema de disseny», i la seva etiqueta diu «Mostrari»."""

import pytest
from django.test import override_settings
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.previews.screens import discover

pytestmark = pytest.mark.django_db
SHOWCASES = {"blocs_web", "cerca_global", "inici_admin", "peces_llistat", "selector_persones"}


def test_the_showcases_are_declared():
    assert {name for name, module in discover() if getattr(module, "MOSTRARI", False)} == SHOWCASES


@override_settings(SHOW_UNDER_CONSTRUCTION=True)
def test_the_index_lists_the_showcases_apart(login_as, personal_account):
    html = login_as(personal_account, AREA_PERSONAL).get(reverse("previews:index")).content
    screens, showcases = html.decode().split("Mostrari del sistema de disseny")
    for name, _ in discover():
        assert reverse(f"previews:{name}") in (showcases if name in SHOWCASES else screens)


@override_settings(SHOW_UNDER_CONSTRUCTION=True)
@pytest.mark.parametrize("name", [*sorted(SHOWCASES), "calendari"])
def test_the_label_says_showcase_only_on_a_showcase(name, login_as, personal_account):
    html = login_as(personal_account, AREA_PERSONAL).get(reverse(f"previews:{name}")).content
    label = html.decode().split('class="en-construccio"', 1)[1].split("</span>", 1)[0]
    assert ("Mostrari" in label) == (name in SHOWCASES)
    assert ("En construcció" in label) == (name not in SHOWCASES)


def test_the_people_selector_counts_from_one():
    module = dict(discover())["selector_persones"]
    names = [p["nom"] for _, _, p in module.CONTEXT["estats"] for p in p.get("resultats", [])]
    assert "Persona inventada 0" not in names and "Persona inventada 10" in names
