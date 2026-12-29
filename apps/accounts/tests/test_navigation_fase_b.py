"""Fase B del mapa de funcions per perfil (`docs/plans/mapa-funcions-per-perfil.md` §7.2 i §8):
entrades germanes que passen a ser pestanyes d'una sola entrada del menú d'administració
(P-1120 A, 19/12/2026), un grup cada vegada. Cap permís no canvia. Només dades inventades."""

import re
from html import unescape

import pytest
from django.template.loader import get_template
from django.urls import reverse

from apps.accounts.navigation import GROUPS, TAB_SETS
from apps.accounts.security import AREA_ADMIN
from apps.core import consents
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db

ROLES = [code for code in Role.Code.values if code not in ("member", "visitor", "guest")]

STRIP = re.compile(r'<nav class="pestanyes" aria-label="[^"]*">(.*?)</nav>', re.S)
TAB = re.compile(r'<a class="pestanya" href="([^"]+)"( aria-current="page")?>([^<]+)</a>')


# ENC-028: amb LC5, la llista única del 06 porta també els registres de la fitxa; aquesta pestanya
# només és per a qui no la té, i la seva adreça hi porta.
ONLY_WITHOUT_LC5 = "administration:licence_bulk_confirm"


def tab_sets_with_lc5():
    return [
        (label, [(route, text) for route, text in tabs if route != ONLY_WITHOUT_LC5])
        for label, tabs in TAB_SETS.values()
    ]


def ALL_TABS(make_admin):  # noqa: N802, F811
    """Un compte amb tots els permisos de les pestanyes: administrador i tresorer (B3, B4)."""
    return make_admin(Role.Code.ADMINISTRATOR, Role.Code.TREASURER)


@pytest.fixture(autouse=True)
def texts(make_admin):  # noqa: F811
    """Textos legals vigents: sense, «Alta presencial» respon 503 en lloc del formulari."""
    publisher = make_admin("administrator", username="publica.textos")
    for kind in ("privacy", "membership_terms", "guardian_authorization"):
        consents.publish_text(kind, f"Text de prova: {kind}.", by=publisher)


def strip_of(client, name):
    """Les pestanyes `(url, és l'actual, text)` de la pantalla `name`; buit si no en porta."""
    page = client.get(reverse(name))
    assert page.status_code == 200, name
    match = STRIP.search(page.content.decode())
    found = TAB.findall(match.group(1)) if match else []
    return [(u, bool(c), unescape(t)) for u, c, t in found]


def menu(response):
    return {g.label: [e.label for e in g.entries] for g in response.context["admin_nav"].groups}


def test_the_people_group_has_one_entry_per_job_not_one_per_screen(login_as, make_admin):  # noqa: F811
    """T-DX-331: «Altes i sol·licituds» i «Llicències» són una entrada cada una; les pantalles que
    hi ha dins ja no són entrades del menú."""
    client = login_as(ALL_TABS(make_admin), AREA_ADMIN)
    response = client.get(reverse("administration:home"))
    entries = menu(response)["Persones"]
    assert "Altes i sol·licituds" in entries and "Llicències" in entries
    for gone in (
        "Altes pendents",
        "Alta presencial",
        "Sol·licituds de canvi i baixa",
        "Llicències per confirmar (fitxa)",
        "Llicències per confirmar",
    ):
        assert gone not in entries, gone
    by_label = {e.label: e for g in response.context["admin_nav"].groups for e in g.entries}
    assert by_label["Altes i sol·licituds"].url == reverse("administration:join_requests")
    assert by_label["Llicències"].url == reverse("administration:licences")


def test_each_tab_is_a_whole_page_with_the_strip_and_itself_marked(login_as, make_admin):  # noqa: F811
    """T-DX-331: cada pestanya és una pantalla; totes porten la mateixa tira, en el mateix ordre,
    i només la de la pantalla porta `aria-current="page"` (no només el color)."""
    client = login_as(ALL_TABS(make_admin), AREA_ADMIN)
    for _label, tabs in tab_sets_with_lc5():
        expected = [(reverse(route), str(text)) for route, text in tabs]
        for route, _text in tabs:
            strip = strip_of(client, route)
            assert [(u, t) for u, _c, t in strip] == expected, route
            assert [u for u, current, _t in strip if current] == [reverse(route)], route


def test_the_strip_is_only_on_the_tab_pages_not_on_their_sub_pages(login_as, make_admin):  # noqa: F811
    """T-DX-331: la fitxa d'una alta (una subpàgina) no repeteix la tira; el menú continua
    marcant l'entrada d'on s'obre."""
    client = login_as(ALL_TABS(make_admin), AREA_ADMIN)
    assert strip_of(client, "administration:members_list") == []
    assert strip_of(client, "administration:home") == []


def test_the_menu_marks_the_entry_on_every_one_of_its_tabs(login_as, make_admin):  # noqa: F811
    client = login_as(ALL_TABS(make_admin), AREA_ADMIN)
    for label, tabs in tab_sets_with_lc5():
        for route, _text in tabs:
            response = client.get(reverse(route))
            current = [
                e.label
                for g in response.context["admin_nav"].groups
                for e in g.entries
                if e.current
            ]
            assert current == [str(label)], route
            # L'avantítol de la pàgina és el nom de l'entrada, com al menú
            assert f'<p class="etiqueta-seccio">{label}</p>' in response.content.decode(), route


@pytest.mark.parametrize("who", ROLES)
def test_the_strip_has_exactly_the_tabs_the_account_can_open(login_as, make_admin, who):  # noqa: F811
    """La tira no dona cap permís: per a cada rol, surten les pestanyes que la pantalla obre (200) i
    cap altra (les altres responen «no trobat»); amb menys de dues no es dibuixa res."""
    client = login_as(make_admin(who), AREA_ADMIN)
    for _label, tabs in TAB_SETS.values():
        status = {route: client.get(reverse(route)).status_code for route, _text in tabs}
        moved = {route for route, code in status.items() if code == 302}
        assert moved <= {ONLY_WITHOUT_LC5}, status
        assert set(status.values()) <= {200, 302, 404}, status
        openable = [reverse(route) for route, _text in tabs if status[route] == 200]
        for route, _text in tabs:
            if status[route] == 200:
                drawn = [url for url, _current, _text in strip_of(client, route)]
                assert drawn == (openable if len(openable) > 1 else []), (who, route)


def test_every_tab_route_is_in_the_menu_list_of_its_group():
    """Una clau de `TAB_SETS` és una ruta de la llista d'un grup, i la seva primera pestanya."""
    names = {name for _label, _icon, names in GROUPS for name in names}
    for key, (_label, tabs) in TAB_SETS.items():
        assert key in names
        assert tabs[0][0] == key
        assert len({route for route, _text in tabs}) == len(tabs)
        assert not ({route for route, _text in tabs[1:]} & names)


def test_the_in_person_page_does_not_send_to_an_entry_that_no_longer_exists(login_as, make_admin):  # noqa: F811
    """T-DX-331 (revisió de la #878): els missatges de l'alta presencial deien «revisar a
    Sol·licituds», una entrada que ja no existeix; ara diuen on és de veritat."""
    client = login_as(make_admin(Role.Code.ADMINISTRATOR), AREA_ADMIN)
    page = client.get(reverse("administration:join_in_person")).content.decode()
    assert "Altes i sol·licituds, pestanya Altes" in page
    # També els missatges de després de desar, que només surten amb una alta feta
    source = get_template("members/join_in_person.html").template.source
    assert "a Sol·licituds" not in source
    assert source.count("Altes i sol·licituds, pestanya Altes") == 3


def entries_of(client, group):
    return menu(client.get(reverse("administration:home"))).get(group, [])


def test_expenses_are_one_entry_and_material_has_one_per_screen(login_as, make_admin):  # noqa: F811
    """T-DX-341 (P-1126 A): «Despeses» és una entrada amb pestanyes. ENC-152 (decisió 134):
    «Tarifes i plantilles» desapareix; cada pantalla del material és una entrada."""
    treasurer = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    expenses = entries_of(treasurer, "Despeses i ajuts")
    assert "Despeses" in expenses
    assert not {"Despesa nova", "Despeses sense factura"} & set(expenses)

    keeper = login_as(make_admin(Role.Code.EQUIPMENT_MANAGER), AREA_ADMIN)
    material = entries_of(keeper, "Material")
    assert not {"Tarifes i plantilles", "Centres i tarifes", "Material típic"} & set(material)
    for kept in ("Llistes de material", "Centres de busseig", "Material dels participants"):
        assert kept in material, kept

    instructor = login_as(make_admin(Role.Code.INSTRUCTOR), AREA_ADMIN)
    kept = ["Informes", "Material dels participants"]  # P-1380
    assert entries_of(instructor, "Material") == kept
    assert "Despeses" not in entries_of(instructor, "Despeses i ajuts")


def test_the_new_expense_button_is_only_for_who_can_record(login_as, make_admin):  # noqa: F811
    """P-1126 A: «Despesa nova» al llistat només amb el permís de crear-ne; qui només paga o
    consulta veu el llistat sense el botó."""
    button = f'<a class="boto boto-principal" href="{reverse("administration:expense_new")}">'
    for role in Role.Code.values:
        if role in ("member", "visitor", "guest"):
            continue
        client = login_as(make_admin(role), AREA_ADMIN)
        page = client.get(reverse("administration:expenses"))
        if page.status_code != 200:
            continue
        can_record = client.get(reverse("administration:expense_new")).status_code == 200
        assert (button + "Despesa nova</a>" in page.content.decode()) is can_record, role
