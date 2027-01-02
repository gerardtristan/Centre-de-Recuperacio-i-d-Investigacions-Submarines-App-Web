"""MAN-91 (ENC-184): «Per fer ara» a l'Inici del responsable de cursos i sortides, de l'instructor,
dels responsables de material i de comunicació i del Departament d'Història: cada línia obre la seva
llista ja filtrada, amb tantes files com diu. Captures a 1280 i 390 px. Només dades inventades."""

import re

import pytest
from playwright.sync_api import expect

from apps.accounts.tests import test_cua_material_i_web_man91 as gear_and_web
from apps.accounts.tests import test_cua_per_perfil_man91 as courses
from apps.activities.tests.helpers import a_course, an_outing
from apps.core.models import Role, RolePermission, Setting
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.website import newsletter, pages
from apps.website.models import PageEditor

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def tray(page):
    return page.get_by_role("region", name="Per fer ara")


def opens(page, line, url, rows=1):
    """Clica la línia: la llista surt amb el filtre a l'adreça i amb les files que diu."""
    tray(page).get_by_role("link", name=line, exact=True).click()
    expect(page).to_have_url(re.compile(re.escape(url)))
    expect(page.locator("main table").first.locator("tbody th[scope=row]")).to_have_count(rows)
    page.go_back()


def test_courses_and_outings(page, live_server, transactional_db, review):
    manager, teacher = (
        make_admin("cursos.prova", "courses_manager"),
        make_admin("marta", "instructor"),
    )
    for make in (a_course, an_outing):
        for case in (courses.review, courses.waiting, courses.short, courses.to_close):
            case(make, manager, teacher)
    courses.reinforcements(manager, teacher)
    courses.no_results(manager, teacher)
    login_admin(page, live_server.url, manager.login)
    expect(tray(page).get_by_role("link")).to_have_count(10)
    review("inici-cursos")
    opens(page, "1 curs amb inscripcions per revisar", "/cursos/?mostra=per-revisar")
    opens(page, "1 activitat amb places i gent en espera", "/activitats/?mostra=en-espera")
    opens(page, "1 curs amb reforços per programar", "/reforc/")
    opens(page, "1 activitat acabada sense resultats ambientals", "?estat=pendents")
    page.get_by_role("link", name="1 curs amb sessions sense prou instructors").click()
    review("cursos-sense-instructors")


def test_the_instructor(page, live_server, transactional_db, review):
    manager, teacher = (
        make_admin("cursos.prova", "courses_manager"),
        make_admin("marta", "instructor"),
    )
    courses.to_assess(manager, teacher)
    courses.no_roll(manager, teacher)
    courses.unsaid(manager, teacher)
    login_admin(page, live_server.url, teacher.login)
    expect(tray(page).get_by_role("link")).to_have_text([
        "2 sessions teves els propers dies",
        "1 llista per passar",
        "1 pràctica amb avaluacions per posar",
        "1 sessió sense dir si pots",
    ])  # fmt: skip
    review("inici-instructor")
    opens(page, "2 sessions teves els propers dies", "?estat=properes", rows=2)
    opens(page, "1 llista per passar", "?estat=meves-sense-llista")
    tray(page).get_by_role("link", name="avaluacions per posar").click()
    review("per-avaluar")
    page.get_by_role("link", name="Full d'avaluació").click()
    expect(page.get_by_text("Ada Prova").first).to_be_visible()
    page.goto(f"{live_server.url}/gestio/")
    tray(page).get_by_role("link", name="sense dir si pots").click()
    expect(page).to_have_url(re.compile(r"\?estat=sense-dir#sessions$"))
    expect(page.get_by_role("cell", name="No ho ha dit")).to_have_count(1)
    review("sense-dir")


def test_the_equipment_manager(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    keeper = make_admin("material.prova", "equipment_manager")
    for case in (
        gear_and_web.dates, gear_and_web.unreturned, gear_and_web.to_prepare,
        gear_and_web.in_review,
    ):  # fmt: skip
        case(manager, keeper, None)
    login_admin(page, live_server.url, keeper.login)
    expect(tray(page).get_by_role("link")).to_have_text([
        "1 peça amb la revisió vençuda",
        "1 activitat amb material sense tornar",
        "1 activitat amb material per preparar",
        "2 peces amb la revisió a punt de vèncer",
        "1 peça en revisió",
    ])  # fmt: skip
    review("inici-material")
    opens(page, "1 activitat amb material sense tornar", "?estat=no-retornat")
    opens(page, "2 peces amb la revisió a punt de vèncer", "?estat=aviat", rows=2)
    opens(page, "1 peça en revisió", "/inventari/?estat=in_review")
    tray(page).get_by_role("link", name="material per preparar").click()
    review("material-per-preparar")


def test_communication_and_history(page, live_server, transactional_db, review):
    Setting.objects.filter(key__in=(newsletter.ENABLED, pages.REVIEW_FLOW)).update(
        initial_value=True
    )
    editor = make_admin("comunicacio.prova", "communications_manager")
    history = make_admin("historia.prova", "history_department")
    for case in (
        gear_and_web.news_drafts, gear_and_web.newsletter_drafts, gear_and_web.pages_to_review,
        gear_and_web.scheduled,
    ):  # fmt: skip
        case(None, None, editor)
    mine = gear_and_web.a_page(editor, "historia-inventada")
    PageEditor.objects.create(page=mine, account=history)
    RolePermission.objects.create(
        role=Role.objects.get(code="history_department"),
        permission_code=pages.PERMISSION,
        scope=SCOPE_OWN_PAGES,
    )
    login_admin(page, live_server.url, editor.login)
    expect(tray(page).get_by_role("link")).to_have_count(5)
    review("inici-comunicacio")
    opens(page, "1 notícia en esborrany", "/noticies/?estat=esborrany")
    opens(page, "1 butlletí per enviar", "/butlleti/?estat=esborrany")
    tray(page).get_by_role("link", name="publicació programada").click()
    review("pagines-programades")
    page.context.clear_cookies()

    login_admin(page, live_server.url, history.login)
    expect(tray(page).get_by_role("link")).to_have_text(["1 pàgina per publicar"])
    review("inici-historia")
    opens(page, "1 pàgina per publicar", "/pagines/?estat=esborrany")
