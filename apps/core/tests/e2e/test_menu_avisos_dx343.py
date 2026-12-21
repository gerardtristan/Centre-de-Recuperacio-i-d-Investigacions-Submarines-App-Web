"""T-DX-343 (ENC-004; design-system §6.36): el comptador i el punt d'«Avisos» als menús de debò.
Soci: el punt al «+» (mòbil), a «El meu compte» i a «Més» (escriptori), i el número a «Avisos».
Administració: «Avisos» entre «Inici» i el dashboard amb el número; el punt al botó «Menú» del
mòbil; a la tauleta, el número a la cantonada de la icona. Sense avisos sense llegir, res.
Captures a 1280 i 390 px. Dades inventades."""

import re

import pytest
from playwright.sync_api import expect

from apps.core import notices
from apps.core.models import Notice
from conftest import PASSWORD

from .conftest import CAPTURES, login_admin, make_admin, settle

pytestmark = pytest.mark.e2e

HIDDEN = "hi ha avisos sense llegir"


def shot(page, request, name):
    folder = CAPTURES / request.node.name
    folder.mkdir(parents=True, exist_ok=True)
    settle(page)  # el ventall i el menú es mouen en obrir-se
    page.screenshot(path=folder / f"{name}.png")


def login_member(page, live_server, builder, member, unread):
    account = builder.personal(member.person)
    for n in range(unread):
        notices.create(account, f"Avís inventat {n + 1}", "Text inventat.")
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page.locator("nav.ramillete")).to_be_attached()


def inside(box, outer):
    return (
        box["x"] >= outer["x"] - 1
        and box["y"] >= outer["y"] - 1
        and box["x"] + box["width"] <= outer["x"] + outer["width"] + 1
        and box["y"] + box["height"] <= outer["y"] + outer["height"] + 1
    )


def test_member_menu_on_the_phone_dot_on_the_plus_then_on_the_group_then_the_number(
    page, live_server, builder, member, request, review
):
    login_member(page, live_server, builder, member, unread=2)
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{live_server.url}/")
    plus = page.get_by_role("button", name=f"Més opcions · {HIDDEN}")
    expect(plus).to_be_visible()
    dot = plus.locator(".safata-punt")
    expect(dot).to_be_visible()
    assert dot.bounding_box()["width"] > 0
    shot(page, request, "soci-mobil-1-barra")
    plus.click()
    expect(dot).not_to_be_visible()  # obert, el ventall ja porta el rastre
    group = page.locator(".ramillete-grup", has_text="El meu compte")
    expect(group.locator("summary .baliza-punt")).to_be_visible()
    expect(page.locator(".ramillete-grup summary .baliza-punt")).to_have_count(1)  # només ell
    shot(page, request, "soci-mobil-2-ventall")
    group.locator("summary").click()
    expect(
        group.locator("summary .baliza-punt")
    ).not_to_be_visible()  # el grup obert ja és a la vista
    pill = group.locator(".safata-comptador")
    expect(pill).to_have_count(1)
    expect(pill).to_contain_text("2")
    expect(pill.locator(".visualment-amagat")).to_have_text("avisos sense llegir")
    shot(page, request, "soci-mobil-3-grup-obert")
    review("menu-soci-avisos")


def test_member_menu_on_the_desktop_dot_on_more_then_the_number(
    page, live_server, builder, member, request, review
):
    login_member(page, live_server, builder, member, unread=3)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"{live_server.url}/")
    more = page.locator(".ramillete-lateral-mes")
    expect(more).to_be_visible()
    expect(more.locator(".baliza-punt")).to_be_visible()
    expect(more).to_contain_text(HIDDEN)
    shot(page, request, "soci-escriptori-1-mes-tancat")
    more.click()
    expect(more.locator(".baliza-punt")).not_to_be_visible()
    entry = page.locator("#ramillete-lateral-mes").get_by_role("link", name=re.compile("^Avisos"))
    expect(entry.locator(".safata-comptador")).to_contain_text("3")
    assert inside(entry.locator(".safata-comptador").bounding_box(), entry.bounding_box())
    shot(page, request, "soci-escriptori-2-mes-obert")
    review("menu-soci-avisos-escriptori")


@pytest.mark.parametrize("width", [390, 1280])
def test_member_menu_with_nothing_unread_has_no_dot_no_number_no_hidden_text(
    page, live_server, builder, member, request, width
):
    login_member(page, live_server, builder, member, unread=0)
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(f"{live_server.url}/")
    nav = page.locator("nav.ramillete")
    expect(nav.locator(".baliza-punt, .safata-punt, .safata-comptador")).to_have_count(0)
    expect(nav).not_to_contain_text("sense llegir")
    expect(
        page.get_by_role("button", name="Més opcions", exact=True)
        .or_(page.locator(".ramillete-lateral-mes"))
        .first
    ).to_be_attached()
    shot(page, request, f"soci-sense-avisos-{width}")


def test_admin_menu_avisos_between_home_and_dashboard_with_the_number(
    page, live_server, request, review
):
    administrator = make_admin("administracio.prova", "administrator")
    notices.create(administrator, "Avís inventat 1", "Text inventat.")
    notices.create(administrator, "Avís inventat 2", "Text inventat.")
    login_admin(page, live_server.url, administrator.login)
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"{live_server.url}/gestio/")
    solts = page.locator("#barra-lateral .lateral-solt")
    names = [re.sub(r"\s+", " ", t).strip() for t in solts.all_inner_texts()]
    assert names[0] == "Inici" and names[1].startswith("Avisos 2") and names[2] == "Dashboard"
    avisos = solts.nth(1)
    expect(avisos.locator(".safata-comptador")).to_contain_text("2")
    expect(avisos.locator(".visualment-amagat")).to_have_text("avisos sense llegir")
    assert inside(avisos.locator(".safata-comptador").bounding_box(), avisos.bounding_box())
    # A l'Inici, «Avisos» ja té la targeta: no surt també com a botó principal.
    expect(
        page.locator("main .inici-admin-solts").get_by_role("link", name="Avisos")
    ).to_have_count(0)
    shot(page, request, "admin-escriptori")

    page.set_viewport_size({"width": 390, "height": 800})  # mòbil: el botó «Menú» porta el punt
    page.goto(f"{live_server.url}/gestio/")
    button = page.get_by_role("button", name=re.compile("^Menú"))
    expect(button.locator(".baliza-punt")).to_be_visible()
    expect(button).to_contain_text(HIDDEN)
    shot(page, request, "admin-mobil-1-boto")
    button.click()
    expect(button.locator(".baliza-punt")).not_to_be_visible()  # obert, el número ja és a la vista
    expect(page.locator("#barra-lateral .safata-comptador")).to_be_visible()
    shot(page, request, "admin-mobil-2-obert")

    page.set_viewport_size({"width": 768, "height": 900})  # tauleta: carril de 72 px amb icones
    page.goto(f"{live_server.url}/gestio/")
    link = page.locator("#barra-lateral .lateral-solt").nth(1)
    pill = link.locator(".safata-comptador")
    expect(pill).to_be_visible()
    assert inside(pill.bounding_box(), page.locator("#barra-lateral").bounding_box())
    assert link.bounding_box()["width"] < 120  # carril: només la icona
    shot(page, request, "admin-tauleta-carril")
    review("menu-admin-avisos")


def test_admin_menu_without_unread_notices_shows_nothing_extra(page, live_server, request):
    administrator = make_admin("administracio.prova", "administrator")
    read = notices.create(administrator, "Avís inventat llegit")
    notices.mark_read(administrator, read.pk)
    login_admin(page, live_server.url, administrator.login)
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 800})
        page.goto(f"{live_server.url}/gestio/")
        expect(
            page.locator("#barra-lateral .safata-comptador, .boto-menu .baliza-punt")
        ).to_have_count(0)
        expect(page.locator("#barra-lateral, .boto-menu").first).not_to_contain_text("sense llegir")
        shot(page, request, f"admin-sense-avisos-{width}")
    expect(page.locator('#barra-lateral a[href="/gestio/avisos/"]')).to_be_attached()


@pytest.mark.parametrize(("how_many", "shown"), [(12, "12"), (150, "99+")])
def test_admin_rail_number_with_two_digits_and_the_cap_stays_inside_the_rail(
    page, live_server, request, how_many, shown
):
    administrator = make_admin("administracio.prova", "administrator")
    Notice.objects.bulk_create(
        [Notice(account=administrator, title=f"Avís inventat {n}") for n in range(how_many)]
    )
    login_admin(page, live_server.url, administrator.login)
    page.set_viewport_size({"width": 768, "height": 900})
    page.goto(f"{live_server.url}/gestio/")
    rail = page.locator("#barra-lateral").bounding_box()
    link = page.locator("#barra-lateral .lateral-solt").nth(1)
    pill = link.locator(".safata-comptador")
    expect(pill).to_contain_text(shown)
    box = pill.bounding_box()
    assert box["x"] >= rail["x"] and box["x"] + box["width"] <= rail["x"] + rail["width"]
    icon = link.locator("svg").bounding_box()
    across = min(icon["x"] + icon["width"], box["x"] + box["width"]) - max(icon["x"], box["x"])
    down = min(icon["y"] + icon["height"], box["y"] + box["height"]) - max(icon["y"], box["y"])
    overlap = max(0, across) * max(0, down)
    assert overlap < 0.25 * icon["width"] * icon["height"]  # toca la cantonada, no tapa la icona
    shot(page, request, f"admin-tauleta-carril-{shown.replace('+', 'mes')}")
