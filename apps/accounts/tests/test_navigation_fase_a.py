"""Fase A del mapa de funcions per perfil (`docs/plans/mapa-funcions-per-perfil.md` §7 i §8.1):
només es mouen, s'agrupen i es reanomenen entrades del menú d'administració; cap permís no canvia.
Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.navigation import ENTRIES, GROUPS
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
        "administration:equipment_inventory",  # ENC-006 (a); l'ordre és el de l'ENC-152
        "administration:equipment_types",
        "administration:equipment_typical",
        "administration:equipment_centres",
        "administration:equipment_reviews",
        "administration:equipment_reports",
        "administration:equipment_assignments",
    )
    assert "administration:equipment_reports" not in group("Activitats")
    assert "administration:equipment_usage_rates" not in group("Configuració")
    labels = group_labels()
    assert labels.index("Material") == labels.index("Activitats") + 1


def test_certification_import_is_with_the_courses_not_the_members():
    """T-DX-323 i ENC-143: «Importació de titulacions» és a «Cursos», no a «Persones»."""
    assert "administration:certification_import" in group("Cursos")
    assert "administration:certification_import" not in group("Persones")


def test_the_secretary_finds_the_import_under_courses(login_as, make_admin):  # noqa: F811
    """T-DX-323: qui hi té permís (la secretaria) la veu al grup «Cursos»."""
    client = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    response = client.get(reverse("administration:home"))
    menu = {g.label: [e.label for e in g.entries] for g in response.context["admin_nav"].groups}
    assert "Importació de titulacions" in menu["Cursos"]
    assert "Importació de titulacions" not in menu["Persones"]


def test_the_equipment_manager_finds_material_in_one_group(login_as, make_admin):  # noqa: F811
    """T-DX-322: el responsable de material veu «Material» al menú, amb els seus dos enllaços."""
    client = login_as(make_admin(Role.Code.EQUIPMENT_MANAGER), AREA_ADMIN)
    response = client.get(reverse("administration:home"))
    menu = {g.label: [e.label for e in g.entries] for g in response.context["admin_nav"].groups}
    assert menu["Material"] == [
        "Inventari",  # ENC-006 (a); l'ordre és el de l'ENC-152
        "Catàleg de material",
        "Llistes de material",
        "Centres de busseig",
        "Revisions",
        "Informes",
        "Material dels participants",
    ]


def test_money_is_in_three_groups_by_job():
    """T-DX-324: «Quotes i tresoreria» i «Pagaments» es parteixen en «Cobraments», «Tresoreria» i
    «Despeses i ajuts»; l'extracte bancari (abans a «Importacions») és a «Tresoreria»."""
    labels = group_labels()
    start = labels.index("Material") + 1
    assert labels[start : start + 3] == ["Cobraments", "Tresoreria", "Despeses i ajuts"]
    assert "Quotes i tresoreria" not in labels and "Pagaments" not in labels
    assert group("Cobraments") == (
        "administration:fees",
        "administration:payments_list",
        "administration:treasury_aging",  # ENC-166
        "administration:guest_links",  # ENC-140
        "administration:payments_refunds",  # ENC-002
        "administration:payments_remittances",  # T-DX-332: «Remeses i retornats»
        "administration:payments_mandates",  # T-DX-332: «Mandats i campanya»
    )
    assert "administration:bank_statement" in group("Tresoreria")
    assert "Importacions" not in labels
    assert group("Despeses i ajuts") == (
        "administration:expenses",  # ENC-009 a2; T-DX-341: tres pestanyes
        "administration:other_income",  # ENC-009 b; T-DX-343: la feina abans dels catàlegs
        "administration:invoice_manual",  # ENC-009 f; DISSENY (#934)
        "administration:volunteer_hours",  # ENC-009 e
        "administration:margin_report",  # ENC-009 d
        "administration:margin_scopes",  # ENC-166
        "administration:expense_catalogues",  # ENC-009 a
        "administration:margin_periods",
        "administration:grants",  # T-DX-329
        "administration:grants_calendar",
    )


def test_no_entry_repeats_its_group_in_the_name(login_as, make_admin):  # noqa: F811
    """T-DX-324: «Remeses», no «Pagaments: remeses» (mapa, §7.1, principi 3)."""
    client = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    response = client.get(reverse("administration:home"))
    labels = [e.label for g in response.context["admin_nav"].groups for e in g.entries]
    # T-DX-332: «Remeses» i «Retornats» són les pestanyes de «Remeses i retornats»
    assert {"Remeses i retornats", "Moviments", "Conciliació", "Extracte bancari"} <= set(labels)
    assert not [label for label in labels if label.startswith(("Tresoreria:", "Pagaments:"))]


def test_payments_without_an_account_are_charges_and_the_security_group_is_access():
    """ENC-140: «Pagaments de persones sense compte» (abans «Enllaços de convidat») és a
    «Cobraments». T-DX-325: «Seguretat i RGPD» es diu «Accés i RGPD», que és el que conté."""
    assert "administration:guest_links" in group("Cobraments")
    assert "administration:guest_links" not in group("Persones")
    assert "administration:guest_links" not in group("Accés i RGPD")
    assert "Seguretat i RGPD" not in group_labels()
    assert "administration:permission_matrix" in group("Accés i RGPD")


def test_the_types_and_the_cluber_proof_are_configuration():
    """T-DX-326: els tipus de soci, els tipus i preus de llicència i la prova d'importació de
    Cluber són a «Configuració»; el grup d'una sola entrada «Importacions» ja no hi és."""
    configuration = group("Configuració")
    for name in (
        "administration:membership_types",
        "administration:licences_prices",
        "administration:cluber_preview",
    ):
        assert name in configuration, name
        assert name not in group("Persones"), name
    assert "Importacions" not in group_labels()


def test_the_settings_index_lists_the_types_with_the_other_configuration(
    login_as,
    make_admin,  # noqa: F811
):
    """T-DX-326: l'índex d'ajustos i el menú tenen la mateixa llista (`settings_extras`)."""
    client = login_as(make_admin(Role.Code.ADMINISTRATOR), AREA_ADMIN)
    page = client.get(reverse("administration:settings")).content.decode()
    main = page[page.index("<main") : page.index("</main>")]
    for name in ("membership_types", "licences_prices", "cluber_preview"):
        assert f'href="{reverse(f"administration:{name}")}"' in main, name


def test_three_names_that_were_mistaken_for_others(login_as, make_admin):  # noqa: F811
    """T-DX-327: «Elements sense responsable», «Sol·licituds de canvi i baixa» (les altes són a
    «Altes pendents») i «Llicències per confirmar (fitxa)» (no és «Llicències per confirmar»
    del 06): el menú i la pantalla de destí diuen el mateix. Des de la T-DX-331, els dos últims
    són pestanyes («Canvis i baixes», «Registres de la fitxa») i el títol de la pantalla continua
    sent el nom llarg. ENC-028: amb LC5, la de la fitxa porta a «Llicències per confirmar»."""
    client = login_as(make_admin(Role.Code.ADMINISTRATOR), AREA_ADMIN)
    response = client.get(reverse("administration:home"))
    labels = [e.label for g in response.context["admin_nav"].groups for e in g.entries]
    assert "Elements sense responsable" in labels
    for old in (
        "Sense responsable",
        "Sol·licituds de socis",
        "Llicències de la fitxa per confirmar",
    ):
        assert old not in labels
    for name, title in (
        ("orphans", "Elements sense responsable"),
        ("member_requests", "Sol·licituds de canvi i baixa"),
        ("licence_bulk_confirm", "Llicències per confirmar"),
    ):
        page = client.get(reverse(f"administration:{name}"), follow=True).content.decode()
        assert f"<title>{title} · C.R.I.S.</title>" in page, name


def test_the_menu_has_ten_groups_for_the_work_not_for_the_modules():
    """T-DX-328: el menú d'administració, en l'ordre i amb els noms de la proposta (mapa, §7.2)."""
    assert group_labels() == [
        "Persones",
        "Cursos",
        "Activitats",
        "Material",
        "Cobraments",
        "Tresoreria",
        "Despeses i ajuts",
        "Web pública",
        "Accés i RGPD",
        "Configuració",
    ]
    assert all(len(names) >= 2 for _label, _icon, names in GROUPS)


def test_the_grant_calls_have_their_own_entry_next_to_the_calendar(login_as, make_admin):  # noqa: F811
    """T-DX-329: «Convocatòries d'ajut» és una entrada de «Despeses i ajuts» amb el permís del
    calendari (AJ3: tresorer, junta, administració); el servidor continua comprovant-lo."""
    entries = {str(e[1]): e for e in ENTRIES}
    calls, calendar = entries["Convocatòries d'ajut"], entries["Calendari d'ajuts"]
    assert calls[0] == "administration:grants"
    assert "administration:grants" not in calendar[2]
    assert "administration:grant_call" in calls[2]
    assert set(calendar[2]) == {
        "administration:grant_justification",
        "administration:grant_responsible",
    }
    for role, sees in (
        (Role.Code.TREASURER, True),
        (Role.Code.BOARD, True),
        (Role.Code.SECRETARY, False),
    ):
        client = login_as(make_admin(role), AREA_ADMIN)
        html = client.get(reverse("administration:home")).content.decode()
        assert (f'href="{reverse("administration:grants")}"' in html) is sees, role
        assert client.get(reverse("administration:grants")).status_code == (200 if sees else 404)
