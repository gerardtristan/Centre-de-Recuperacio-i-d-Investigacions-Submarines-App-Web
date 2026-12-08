"""T-DX-205 Selector de persones amb cerca (P-880 = B, decisió 112) al navegador, a la vista prèvia
(design-system §6.32). La cerca del servidor la fan la T-M02-61 i la T-M07-47; aquí la ruta
s'intercepta i respon amb el fragment de veritat (o amb 401, 403 i 500). Persones inventades."""

from urllib.parse import parse_qs

import pytest
from django.template.loader import render_to_string
from playwright.sync_api import expect

from conftest import PASSWORD

from .conftest import CAPTURES, WIDTHS

pytestmark = pytest.mark.e2e

PERSONES = [
    {"id": 101, "nom": "Marta Puig Inventada", "numero": "0412"},
    {"id": 102, "nom": "Martí Serra Inventat", "numero": "0388"},
    {"id": 103, "nom": "Martina Roca Inventada", "numero": ""},
]
# Sense sessió, el projecte redirigeix a l'entrada (302); el JS tracta igual un 401
STATUS = {"sessio": 302, "sessio401": 401, "denegat": 403, "error": 500}


def _fake_search(asked):
    def handle(route):
        assert route.request.method == "POST" and "?" not in route.request.url  # P-895
        assert route.request.headers.get("x-csrftoken")
        q = parse_qs(route.request.post_data)["q"][0]
        asked.append(q)
        if q in STATUS:
            headers = {"Location": "/entrar/"} if STATUS[q] == 302 else {}
            return route.fulfill(status=STATUS[q], headers=headers, body="")
        found = [p for p in PERSONES if q.lower() in p["nom"].lower() or q == p["numero"]]
        context = {"q": q, "resultats": found, "estat": "ok" if found else "buit"}
        html = render_to_string("_selector_persones_resultats.html", context)
        route.fulfill(status=200, content_type="text/html", body=html)

    return handle


@pytest.fixture
def selector(page, live_server, builder, member, settings):
    settings.SHOW_UNDER_CONSTRUCTION = True
    account = builder.personal(member.person)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    asked = []
    page.route("**/en-construccio/selector-persones/cerca/**", _fake_search(asked))
    page.goto(f"{live_server.url}/en-construccio/selector-persones/")
    return page.locator("#sp-prova"), asked


def test_nothing_is_listed_before_three_letters_and_a_person_is_chosen(page, selector):
    sp, asked = selector
    query = sp.get_by_label("Nom o número de soci")
    expect(sp.locator(".selector-persones-opcio")).to_have_count(0)  # cap llista abans d'escriure
    query.fill("ma")
    page.wait_for_timeout(600)
    assert asked == []  # amb 2 lletres no es busca res
    query.fill("mar")
    expect(sp.get_by_text("3 coincidències")).to_be_visible()
    expect(sp.locator(".selector-persones-opcio")).to_have_count(3)
    option = sp.get_by_role("button", name="Martí Serra Inventat")
    expect(option).to_have_text("Martí Serra Inventat núm. 0388")  # només nom i número
    option.click()
    assert sp.locator("[data-sp-valor]").input_value() == "102"
    expect(sp.locator(".selector-persones-xip")).to_have_text("Martí Serra Inventat núm. 0388")
    expect(query).to_be_hidden()
    treu = sp.get_by_role("button", name="Treu Martí Serra Inventat")
    expect(treu).to_be_focused()
    treu.click()
    assert sp.locator("[data-sp-valor]").input_value() == ""
    expect(query).to_be_focused()
    expect(sp.locator(".selector-persones-opcio")).to_have_count(0)


def test_a_member_number_searches_and_the_shortcut_chooses_me(page, selector):
    sp, asked = selector
    query = sp.get_by_label("Nom o número de soci")
    query.fill("0412")
    expect(sp.get_by_role("button", name="Marta Puig Inventada")).to_be_visible()
    query.fill("zzz")
    expect(sp.get_by_text("Cap coincidència.")).to_be_visible()
    sp.get_by_role("button", name="Soc jo l'autor").click()
    assert sp.locator("[data-sp-valor]").input_value() == "900"
    expect(sp.locator(".selector-persones-xip")).to_have_text("Jordi Inventat núm. 0101")
    expect(sp.get_by_role("button", name="Soc jo l'autor")).to_be_hidden()


@pytest.mark.parametrize(
    "q, message",
    [
        ("sessio", "La sessió ha caducat."),
        ("sessio401", "La sessió ha caducat."),
        ("denegat", "No tens permís per buscar persones."),
        ("error", "No s'ha pogut buscar. Torna-ho a provar."),
    ],
)
def test_session_denied_and_error_states(page, selector, page_checks, q, message):
    sp, _ = selector
    # La resposta d'error que la prova demana: ni la resposta ni el que Chromium en diu compten
    page_checks.expect(STATUS[q], "/en-construccio/selector-persones/cerca/")
    page_checks.ignore("selector-persones/cerca/")
    sp.get_by_label("Nom o número de soci").fill(q)
    expect(sp.locator(".avis", has_text=message)).to_be_visible()
    expect(sp.locator(".selector-persones-opcio")).to_have_count(0)


def test_the_selector_is_as_wide_as_a_form_field(selector):
    """T-DX-209: a «Fotos de la sortida» era més estret que els altres camps (68ch, no 40rem)."""
    sp, _ = selector
    assert sp.evaluate("e => getComputedStyle(e).maxInlineSize") == "640px"  # --amplada-formulari


def test_the_preview_shows_too_many_searches(page, selector, request):
    """T-M02-62 (P-895, decisió 113): l'estat «massa», neutre, a la vista prèvia (DISSENY)."""
    card = page.locator(".targeta", has=page.locator("#sp-massa"))
    expect(card.get_by_text("Has fet massa cerques; torna-ho a provar més tard.")).to_be_visible()
    expect(card.locator(".avis")).to_have_count(0)  # sense color d'error
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900})
        card.screenshot(path=CAPTURES / request.node.name / f"previa-massa-{width}.png")
