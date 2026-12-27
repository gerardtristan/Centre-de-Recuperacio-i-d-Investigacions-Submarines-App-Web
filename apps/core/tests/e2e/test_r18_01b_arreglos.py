"""R18-01b: arreglos de la revisió de captures de la #821, #830, #837 i #840, al navegador.
Cada pantalla tocada es desa a 1280, 390 i 320 px (clar i fosc) i, a 320 px, no es desplaça de
costat. Només dades inventades."""

import pytest
from django.conf import settings
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import enrolment, sessions
from apps.activities.models import Session
from apps.activities.tests.helpers import (
    BEFORE_DEADLINE,
    a_member,
    a_place,
    an_open_course,
    moment,
)
from apps.core.models import Person
from apps.members.models import MemberRequest
from apps.treasury.tests.test_reconciliation import lines

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

ADMIN = settings.ADMIN_URL_PATH
DISPLAY_JS = "(el) => getComputedStyle(el).display"


def test_an_empty_participant_cell_does_not_show_its_label_on_the_phone(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    course = an_open_course(manager, title="Curs inventat de participants", max_places=1)
    sessions.add_session(
        course, by=manager, kind=Session.Kind.POOL, starts_at=moment(2027, 6, 14, 9),
        ends_at=moment(2027, 6, 14, 11), place=a_place(manager),
    )  # fmt: skip
    for first in ("Alumna", "Espera"):  # la segona queda a la llista d'espera
        account = a_member(first)
        enrolment.enrol(course, account.person, channel="account", actor=account,
                        now=BEFORE_DEADLINE)  # fmt: skip
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_participants", args=[course.pk]))
    expect(page.get_by_role("rowheader", name="Alumna Prova")).to_be_visible()
    empty = page.locator('td[data-etiqueta="Posició a la llista d\'espera"].cel-buida')
    filled = page.locator('td[data-etiqueta="Posició a la llista d\'espera"]:not(.cel-buida)')
    assert empty.count() == 1 and filled.count() == 1
    review("participants-1280")  # amb la taula a 1280, la cel·la buida hi és (queda en blanc)
    assert empty.evaluate(DISPLAY_JS) == "table-cell"
    page.set_viewport_size({"width": 390, "height": 900})
    assert empty.evaluate(DISPLAY_JS) == "none" and filled.evaluate(DISPLAY_JS) != "none"
    assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0


def test_the_pending_join_tab_has_no_name_and_the_files_sentence_is_true(
    page, live_server, builder, review
):
    person = Person.objects.create(
        first_name="Laia", last_name="Dorada Rap", origin=Person.Origin.WEB,
        contact_email="laia.dorada@example.org",
    )  # fmt: skip
    join = MemberRequest.objects.create(
        kind=MemberRequest.Kind.JOIN, person=person, requested_type=builder.supporter,
        channel=MemberRequest.Channel.WEB,
    )  # fmt: skip
    login_admin(page, live_server.url, builder.secretary.login)
    page.goto(live_server.url + reverse("administration:join_request_detail", args=[join.pk]))
    expect(page.get_by_role("heading", name="Laia Dorada Rap")).to_be_visible()
    solapa = page.locator('meta[name="cris-solapa"]')
    assert solapa.get_attribute("content") == f"Alta {join.pk}"  # ENC-136: sense el nom (P-96)
    sentence = "L'alta no porta cap fitxer: qui la revisa mira el document original en persona."
    expect(page.get_by_text(sentence)).to_be_visible()
    expect(page.get_by_text("marca la casella")).to_have_count(0)  # cap casella per a aquesta alta
    expect(page.get_by_role("heading", name="Fitxers adjunts")).to_have_count(0)
    review("alta-detall")


def test_the_statement_import_is_a_button_in_the_reconciliation(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:treasury_reconciliation"))
    expect(page.get_by_role("heading", name="No queda cap línia per conciliar")).to_be_visible()
    buttons = page.get_by_role("link", name="Importa un extracte")
    expect(buttons).to_have_count(2)  # la capçalera i el missatge de l'estat buit
    for button in (buttons.first, buttons.last):
        assert "boto" in button.get_attribute("class").split()
    review("conciliacio-buida")
    buttons.last.click()
    expect(page.get_by_role("heading", name="Importa un extracte")).to_be_visible()
    review("extracte-importa")
    lines(treasurer, (9500, "TRANSF DE PROVA INVENTADA"), (-2000, "REBUT DE PROVA INVENTAT"))
    page.goto(live_server.url + reverse("administration:treasury_reconciliation"))
    expect(page.get_by_role("link", name="Importa un extracte")).to_have_count(1)
    review("conciliacio-amb-linies")


def test_the_empty_fees_list_says_it_is_empty_and_the_filtered_one_blames_the_filters(
    page, live_server, transactional_db, review
):
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:fees"))
    expect(page.get_by_text("Encara no hi ha cap quota.")).to_be_visible()
    expect(page.get_by_text("Cap soci coincideix amb els filtres.")).to_have_count(0)
    review("quotes-buit")
    page.goto(live_server.url + reverse("administration:fees") + "?estat=active")
    expect(page.get_by_text("Cap soci coincideix amb els filtres.")).to_be_visible()
    review("quotes-filtrades")


def test_the_catalogue_empty_mode_option_says_the_general_value(
    page, live_server, transactional_db, review
):
    manager = make_admin("cursos.prova", "courses_manager")
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:catalogue"))
    general = page.get_by_role("option", name="El de l'ajust general (Avís)")
    assert general.count() >= 2  # a cada tipus i al formulari de crear-ne un
    create = page.locator("form", has=page.get_by_role("button", name="Crea el tipus"))
    mode = create.get_by_label("Mode de requisits per defecte")
    assert mode.locator("option").first.inner_text() == "El de l'ajust general (Avís)"
    expect(create.get_by_role("option", name="Cap")).to_have_count(0)
    review("cataleg-tipus")
