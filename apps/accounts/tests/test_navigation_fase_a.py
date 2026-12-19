"""Fase A del mapa de funcions per perfil (`docs/plans/mapa-funcions-per-perfil.md` §7 i §8.1):
només es mouen, s'agrupen i es reanomenen entrades del menú d'administració; cap permís no canvia.
Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.navigation import GROUPS
from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


def group(label):
    """Les rutes del grup `label` al menú, en ordre; buit si el grup no existeix."""
    return next((names for name, _icon, names in GROUPS if str(name) == label), ())


def group_labels():
    return [str(label) for label, _icon, _names in GROUPS]


def test_material_is_its_own_group_between_activities_and_money():
    """T-DX-322: «Informes» i «Cost d'ús» són a «Material», no a «Activitats» ni «Configuració»."""
    assert group("Material") == (
        "administration:equipment_reports",
        "administration:equipment_usage_rates",
    )
    assert "administration:equipment_reports" not in group("Activitats")
    assert "administration:equipment_usage_rates" not in group("Configuració")
    labels = group_labels()
    assert labels.index("Material") == labels.index("Activitats") + 1


def test_certification_import_is_with_the_activities_not_the_members():
    """T-DX-323: «Importació de titulacions» (de Cluber) és a «Activitats», no a «Socis»."""
    assert "administration:certification_import" in group("Activitats")
    assert "administration:certification_import" not in group("Socis")


def test_the_secretary_finds_the_import_under_activities(login_as, make_admin):  # noqa: F811
    """T-DX-323: qui hi té permís (la secretaria) la veu al grup «Activitats»."""
    client = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    response = client.get(reverse("administration:home"))
    menu = {g.label: [e.label for e in g.entries] for g in response.context["admin_nav"].groups}
    assert "Importació de titulacions" in menu["Activitats"]
    assert "Importació de titulacions" not in menu["Socis"]


def test_the_equipment_manager_finds_material_in_one_group(login_as, make_admin):  # noqa: F811
    """T-DX-322: el responsable de material veu «Material» al menú, amb els seus dos enllaços."""
    client = login_as(make_admin(Role.Code.EQUIPMENT_MANAGER), AREA_ADMIN)
    response = client.get(reverse("administration:home"))
    menu = {g.label: [e.label for e in g.entries] for g in response.context["admin_nav"].groups}
    assert menu["Material"] == ["Informes", "Cost d'ús"]
