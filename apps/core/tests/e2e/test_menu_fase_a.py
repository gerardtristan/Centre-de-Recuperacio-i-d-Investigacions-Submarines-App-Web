"""El menú d'administració després de la fase A del mapa de funcions per perfil
(`docs/plans/mapa-funcions-per-perfil.md` §7.2 i §8.1): els grups i els noms de les entrades, amb
tots els grups oberts, a 1280 i 390 px. Només dades inventades."""

import pytest
from django.conf import settings
from playwright.sync_api import expect

from .conftest import CAPTURES, login_admin, make_admin

pytestmark = pytest.mark.e2e

ADMIN = settings.ADMIN_URL_PATH
OPEN_ALL = "document.querySelectorAll('#barra-lateral details').forEach((d) => { d.open = true; })"


def groups_and_entries(sidebar):
    """{nom del grup: [noms de les entrades]} tal com es veu al menú."""
    return sidebar.evaluate(
        """(nav) => Object.fromEntries(
            [...nav.querySelectorAll('details:not(.lateral-aparenca)')].map((d) => [
                d.querySelector('summary').textContent.trim(),
                [...d.querySelectorAll('a')].map((a) => a.textContent.trim()),
            ]))"""
    )


def shoot_menu(page, live_server, request, name):
    """El menú sencer (tots els grups oberts) a 1280 i a 390 px, per a la revisió."""
    sidebar = page.locator("#barra-lateral")
    folder = CAPTURES / request.node.name
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 1900})
        page.goto(f"{live_server.url}/{ADMIN}/")
        if width < 600:
            page.get_by_role("button", name="Menú").click()
        page.evaluate(OPEN_ALL)
        sidebar.screenshot(path=folder / f"{name}-{width}.png")
    page.set_viewport_size({"width": 1280, "height": 900})
    return sidebar


def test_the_material_group_has_its_entries(page, live_server, transactional_db, request):
    """T-DX-322: «Material» (Informes i Cost d'ús) és un grup, entre «Activitats» i els diners."""
    admin = make_admin("admin.fasea", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    sidebar = shoot_menu(page, live_server, request, "menu-material")
    menu = groups_and_entries(sidebar)
    assert menu["Material"] == [
        "Inventari",  # ENC-006 (a); l'ordre és el de l'ENC-152
        "Catàleg de material",
        "Llistes de material",
        "Centres de busseig",
        "Revisions",
        "Informes",
        "Material dels participants",
    ]
    expect(sidebar.locator("details summary").nth(3)).to_have_text("Material")


def test_the_certification_import_is_a_courses_entry(page, live_server, transactional_db, request):
    """T-DX-323 i ENC-143: «Importació de titulacions» és a «Cursos», no a «Persones»."""
    admin = make_admin("admin.fasea", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    sidebar = shoot_menu(page, live_server, request, "menu-titulacions")
    menu = groups_and_entries(sidebar)
    assert "Importació de titulacions" in menu["Cursos"]
    assert "Importació de titulacions" not in menu["Persones"]


def test_money_is_in_three_groups_without_prefixes(page, live_server, transactional_db, request):
    """T-DX-324: «Cobraments», «Tresoreria» i «Despeses i ajuts», amb els noms sense prefix."""
    from apps.core.models import Setting
    from apps.invoicing.services import ENABLED_KINDS

    # ENC-009 f: «Factura manual» només surt amb la facturació encesa (SWITCHES)
    Setting.objects.filter(key=ENABLED_KINDS).update(initial_value="ENROLMENT")
    admin = make_admin("admin.fasea", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    sidebar = shoot_menu(page, live_server, request, "menu-diners")
    menu = groups_and_entries(sidebar)
    assert menu["Cobraments"] == [
        "Quotes i impagats",
        "Pagaments",
        "Pendents per antiguitat",  # ENC-166
        "Pagaments de persones sense compte",  # ENC-140
        "Devolucions",  # ENC-002
        "Remeses i retornats",  # T-DX-332: dues pestanyes
        "Mandats i campanya",  # T-DX-332: dues pestanyes
    ]
    assert menu["Tresoreria"] == [
        "Comptes i saldos",
        "Moviments",
        "Conciliació",
        "Extracte bancari",
        "Departaments, centres de cost i comptes",
    ]
    assert menu["Despeses i ajuts"] == [
        "Despeses",  # ENC-009 a2; T-DX-341: tres pestanyes
        "Altres ingressos",  # ENC-009 b; T-DX-343: la feina abans dels catàlegs
        "Factura manual",  # ENC-009 f; DISSENY (#934): amb la facturació encesa
        "Hores de voluntariat",  # ENC-009 e
        "Informe per departament",  # ENC-009 d
        "Finances per àmbit",  # ENC-166
        "Proveïdors i categories",  # ENC-009 a
        "Tancament de períodes",
        "Convocatòries d'ajut",  # T-DX-329
        "Calendari d'ajuts",
    ]
    assert "Quotes i tresoreria" not in menu


def test_access_and_rgpd_and_guest_links(page, live_server, transactional_db, request):
    """T-DX-325: «Accés i RGPD». ENC-140: els pagaments de qui no té compte, a «Cobraments»."""
    admin = make_admin("admin.fasea", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    sidebar = shoot_menu(page, live_server, request, "menu-acces")
    menu = groups_and_entries(sidebar)
    assert "Seguretat i RGPD" not in menu
    assert "Pagaments de persones sense compte" in menu["Cobraments"]
    assert menu["Accés i RGPD"][0] == "Sol·licituds RGPD"


def test_the_types_are_configuration(page, live_server, transactional_db, request):
    """T-DX-326: «Tipus de soci», «Tipus i preus de llicència» i «Importació de Cluber (prova)»
    són a «Configuració»; ja no hi ha el grup «Importacions»."""
    admin = make_admin("admin.fasea", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    sidebar = shoot_menu(page, live_server, request, "menu-configuracio")
    menu = groups_and_entries(sidebar)
    assert "Importacions" not in menu
    assert menu["Configuració"][:2] == ["Ajustos", "Textos legals"]
    assert {"Tipus de soci", "Tipus i preus de llicència", "Importació de Cluber (prova)"} <= set(
        menu["Configuració"]
    )
    assert "Tipus de soci" not in menu["Persones"]


def test_three_clearer_names(page, live_server, transactional_db, request):
    """T-DX-327: els tres noms que es confonien, al menú."""
    admin = make_admin("admin.fasea", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    sidebar = shoot_menu(page, live_server, request, "menu-noms")
    menu = groups_and_entries(sidebar)
    # T-DX-331: les dues pantalles són pestanyes d'«Altes i sol·licituds» i de «Llicències»
    assert {"Altes i sol·licituds", "Llicències"} <= set(menu["Persones"])
    assert "Llicències per confirmar (fitxa)" not in menu["Persones"]
    assert "Elements sense responsable" in menu["Accés i RGPD"]
    sidebar.get_by_role("link", name="Elements sense responsable").click()
    expect(page).to_have_title("Elements sense responsable · C.R.I.S.")


def test_the_final_menu_of_phase_a(page, live_server, transactional_db, request):
    """T-DX-328: els deu grups, en l'ordre de la proposta, amb tots els grups oberts."""
    admin = make_admin("admin.fasea", "administrator", "treasurer")
    login_admin(page, live_server.url, admin.login)
    sidebar = shoot_menu(page, live_server, request, "menu-final")
    assert list(groups_and_entries(sidebar)) == [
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
