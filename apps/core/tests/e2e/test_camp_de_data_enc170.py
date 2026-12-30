"""ENC-170 (decisió 134) al navegador: el camp de data amb el calendari, amb el ratolí, amb el
teclat i sense JavaScript (criteri 4). Pantalles a 1280 i 390 px. Dates i noms d'exemple."""

import datetime
import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import Activity
from apps.activities.tests.helpers import an_outing, moment
from apps.core import club_calendar

from .conftest import login_admin, make_admin, settle

pytestmark = pytest.mark.e2e
HTMX = 30_000
OPEN_START = re.compile("Obre el calendari ?: Data d'inici")
SPLIT_WORDS_JS = """() => [...document.querySelectorAll('dialog[open] .calendari-nom')]
  .flatMap(cell => {
  const range = document.createRange();
  return [...cell.textContent.matchAll(/\\S+/g)].filter(word => {
    range.setStart(cell.firstChild, word.index);
    range.setEnd(cell.firstChild, word.index + word[0].length);
    return range.getClientRects().length > 1;
  }).map(word => word[0]);
})"""
GRID_OVERFLOW_JS = """() => {
  const grid = document.querySelector('dialog[open] table').getBoundingClientRect();
  return grid.right - document.documentElement.clientWidth;
}"""


@pytest.fixture
def form_url(live_server, transactional_db):
    secretary = make_admin("secretaria.prova", "secretary")
    days = [(datetime.date(2027, 3, 26), "Divendres Sant")]
    club_calendar.add(days, kind="holiday", by=secretary)
    closed = [(datetime.date(2027, 3, 29), "Manteniment de la piscina")]
    club_calendar.add(closed, kind="closed", by=secretary)
    manager = make_admin("cursos.prova", "courses_manager")
    an_outing(
        manager,
        title="Illes d'exemple",
        starts_on=datetime.date(2027, 3, 13),
        ends_on=datetime.date(2027, 3, 14),
        registration_closes_at=moment(2027, 3, 8, 20),
    )
    return f"{live_server.url}{reverse('administration:activity_outing_add')}"


def open_form(page, url):
    page.goto(url)
    page.get_by_label("Tipus d'activitat").select_option(label="Sortida de busseig")
    expect(page.locator("#id_starts_on")).to_be_visible(timeout=HTMX)


def test_a_day_is_picked_with_the_mouse_and_the_deadline_is_told(
    page, live_server, form_url, review
):
    login_admin(page, live_server.url, "cursos.prova")
    open_form(page, form_url)
    start, closes = page.locator("#id_starts_on"), page.locator("#id_registration_closes_at")
    start.fill("2027-03-09")
    expect(page.locator("#id_starts_on_nota")).to_have_text(
        "dimarts 9 de març de 2027.", timeout=HTMX
    )
    page.get_by_role("link", name=OPEN_START).click()
    dialog = page.get_by_role("dialog", name="Març 2027")
    expect(dialog.get_by_role("button", name="dimarts 9 de març de 2027")).to_be_focused(
        timeout=HTMX
    )
    expect(dialog.get_by_text("Illes d'exemple").first).to_be_visible()
    # A l'escriptori, cap nom de casella no es parteix a mig mot, i el peu no explica cap número.
    assert page.evaluate(SPLIT_WORDS_JS) == []
    expect(dialog.get_by_text("quantes activitats hi ha")).to_be_hidden()
    page.set_viewport_size({"width": 390, "height": 844})  # estrènyer amb el calendari obert
    settle(page)  # la finestra encara pot estar entrant, una mica més petita
    assert page.evaluate(GRID_OVERFLOW_JS) <= 0
    page.wait_for_function(  # de banda a banda, quan s'ha acabat d'obrir
        "() => Math.round(document.querySelector('dialog[open]').getBoundingClientRect().width)"
        " === 390"
    )
    expect(dialog.get_by_text("quantes activitats hi ha")).to_be_visible()
    page.set_viewport_size({"width": 1280, "height": 720})
    review("calendari-obert")
    dialog.get_by_role(
        "button", name="divendres 26 de març de 2027. Festiu: Divendres Sant"
    ).click()
    expect(dialog).to_be_hidden()
    expect(start).to_have_value("2027-03-26")  # un festiu es pot triar
    expect(page.locator("#id_starts_on_nota")).to_contain_text(
        "Festiu: Divendres Sant.", timeout=HTMX
    )

    closes.fill("2027-03-21T20:00")
    deadline = page.locator("#id_registration_closes_at_nota")
    expect(deadline).to_have_text(
        "diumenge 21 de març de 2027, 5 dies abans de l'inici.", timeout=HTMX
    )
    start.fill("2027-03-27")  # en canviar l'inici, el termini es torna a dir
    expect(deadline).to_contain_text("6 dies abans de l'inici", timeout=HTMX)
    page.get_by_role("link", name=re.compile("Obre el calendari ?: Data límit")).click()
    dialog.get_by_role("button", name="dissabte 20 de març de 2027").click()
    expect(closes).to_have_value("2027-03-20T20:00")  # l'hora que hi havia es queda
    expect(deadline).to_contain_text("dissabte 20 de març de 2027, 7 dies", timeout=HTMX)
    review("formulari-amb-les-dates")

    page.set_viewport_size({"width": 390, "height": 844})  # la graella de botons no hi cap
    with page.context.expect_page() as opened:
        page.get_by_role("link", name=OPEN_START).click()
    expect(opened.value.get_by_role("heading", name="Març 2027")).to_be_visible()
    expect(opened.value.locator("[data-dia]")).to_have_count(0)
    expect(start).to_have_value("2027-03-27")


def test_criterion_1_a_holiday_is_told_after_saving(page, live_server, form_url, review):
    outing = Activity.objects.get()
    login_admin(page, live_server.url, "cursos.prova")
    page.goto(f"{live_server.url}{reverse('administration:activity_edit', args=[outing.pk])}")
    page.locator("#id_starts_on").fill("2027-03-26")
    page.get_by_label("Data de final").fill("2027-03-27")
    page.get_by_role("button", name="Desa").click()
    expect(page.get_by_text("(Festiu: Divendres Sant). S'ha desat igualment.")).to_be_visible()
    review("avis-en-desar")
    outing.refresh_from_db()
    assert outing.starts_on == datetime.date(2027, 3, 26)


def test_criterion_4_the_whole_calendar_with_the_keyboard(page, live_server, form_url):
    login_admin(page, live_server.url, "cursos.prova")
    open_form(page, form_url)
    start = page.locator("#id_starts_on")
    start.fill("2027-03-30")
    link = page.get_by_role("link", name=OPEN_START)
    link.focus()
    page.keyboard.press("Enter")

    def on(name):
        expect(page.get_by_role("button", name=name)).to_be_focused(timeout=HTMX)

    on("dimarts 30 de març de 2027")
    page.keyboard.press("Home")
    on("dilluns 29 de març de 2027. El club tanca")
    page.keyboard.press("ArrowUp")
    on("dilluns 22 de març de 2027")
    page.keyboard.press("End")
    on("diumenge 28 de març de 2027")  # el dia que canvia l'hora
    page.keyboard.press("ArrowRight")
    on("dilluns 29 de març de 2027")
    page.keyboard.press("ArrowDown")  # ja és al mes següent
    on("dilluns 5 d'abril de 2027")
    page.keyboard.press("PageDown")
    on("dimecres 5 de maig de 2027")
    page.keyboard.press("PageUp")
    on("dilluns 5 d'abril de 2027")
    page.keyboard.press("Escape")  # tancar no canvia res
    expect(link).to_be_focused()
    expect(start).to_have_value("2027-03-30")

    page.keyboard.press("Enter")
    on("dimarts 30 de març de 2027")
    page.get_by_role("link", name="Després").click()
    expect(page.get_by_role("link", name=re.compile("Després ?: maig"))).to_be_focused(timeout=HTMX)
    page.get_by_role("button", name="divendres 30 d'abril de 2027").press("Enter")
    expect(start).to_have_value("2027-04-30")
    expect(link).to_be_focused()


def test_nothing_is_written_while_the_month_loads(page, live_server, form_url):
    errors, held = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    login_admin(page, live_server.url, "cursos.prova")
    open_form(page, form_url)
    start, end = page.locator("#id_starts_on"), page.locator("#id_ends_on")
    slow = re.compile(r"/calendari/\?")

    def release():
        for _n in range(50):  # la petició ja ha sortit; encara no té resposta
            if held:
                break
            page.wait_for_timeout(100)
        held.pop().continue_()
        page.unroute(slow)

    # El camp: un segon enllaç mentre el primer mes es carrega.
    start.fill("2027-03-30")
    page.route(slow, lambda route: held.append(route))
    page.get_by_role("link", name=OPEN_START).click()
    page.get_by_role("link", name=re.compile("Obre el calendari ?: Data de final")).click()
    release()
    dialog = page.get_by_role("dialog", name="Data d'inici · Març 2027")
    picked = dialog.get_by_role("button", name="dimarts 30 de març de 2027")
    expect(picked).to_be_focused(timeout=HTMX)

    # El dia: ↓ cap al mes següent i Retorn de seguida.
    page.route(slow, lambda route: held.append(route))
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    picked.click()
    release()
    april = page.get_by_role("dialog", name="Data d'inici · Abril 2027")
    expect(april.get_by_role("button", name="dimarts 6 d'abril de 2027")).to_be_focused(
        timeout=HTMX
    )
    expect(start).to_have_value("2027-03-30")
    page.keyboard.press("Enter")
    expect(start).to_have_value("2027-04-06")
    expect(end).to_have_value("")
    assert not errors


def test_after_a_failed_request_the_calendar_still_works(page, live_server, form_url, page_checks):
    login_admin(page, live_server.url, "cursos.prova")
    open_form(page, form_url)
    start, link = page.locator("#id_starts_on"), page.get_by_role("link", name=OPEN_START)
    start.fill("2027-03-30")
    # Els errors de xarxa els posa la prova; un de JavaScript la continuaria fent fallar.
    page_checks.ignore("/gestio/calendari/", "Failed to load resource", "consola: htmx:")
    asked = []
    page.on("dialog", lambda question: (asked.append(question.type), question.dismiss()))
    month = re.compile(r"/calendari/\?")
    failures = (lambda route: route.fulfill(status=500, body=""), lambda route: route.abort())
    for fail in failures:  # en obrir: el navegador pregunta abans de marxar del formulari
        page.route(month, fail)
        link.click()
        expect(link).not_to_have_attribute("aria-busy", "true")
        page.wait_for_timeout(300)
        page.unroute(month)
        expect(start).to_have_value("2027-03-30")
    assert asked == ["beforeunload"] * 2
    link.click()
    day = page.get_by_role("button", name="dimarts 30 de març de 2027")
    expect(day).to_be_focused(timeout=HTMX)
    for fail in failures:  # en canviar de mes: el que hi ha es queda i es pot tornar a provar
        page.route(month, fail)
        # Fins que la petició ha fallat: si es tragués abans la fallada, arribaria el mes d'abril.
        ended = "requestfinished" if fail is failures[0] else "requestfailed"
        with page.expect_event(ended, lambda request: month.search(request.url)):
            page.keyboard.press("ArrowDown")
        page.wait_for_timeout(300)
        page.unroute(month)
        expect(day).to_be_focused()
    page.keyboard.press("ArrowDown")
    expect(page.get_by_role("button", name="dimarts 6 d'abril de 2027")).to_be_focused(timeout=HTMX)
    page.keyboard.press("Enter")
    expect(start).to_have_value("2027-04-06")


def test_an_expired_session_asks_before_leaving_the_form(page, live_server, form_url, page_checks):
    login_admin(page, live_server.url, "cursos.prova")
    open_form(page, form_url)
    page_checks.ignore("/gestio/calendari/", "Failed to load resource", "consola: ")
    start, asked = page.locator("#id_starts_on"), []
    leave = []
    page.on(
        "dialog",
        lambda question: (
            asked.append(question.type),
            question.accept() if leave else question.dismiss(),
        ),
    )
    expired = {"status": 401, "headers": {"HX-Redirect": "/gestio/entrar/"}, "body": ""}
    start.fill("2027-03-30")
    page.get_by_role("link", name=OPEN_START).click()
    expect(page.get_by_role("button", name="dimarts 30 de març de 2027")).to_be_focused(
        timeout=HTMX
    )
    page.route(re.compile("/calendari/"), lambda route: route.fulfill(**expired))
    page.keyboard.press("PageDown")  # canviar de mes
    page.wait_for_timeout(500)
    assert asked == ["beforeunload"]
    page.keyboard.press("Escape")
    start.fill("2027-04-01")  # el text de sota: ja ho ha preguntat, i s'hi queda
    page.wait_for_timeout(500)
    expect(start).to_have_value("2027-04-01")
    expect(page.locator("#id_starts_on_nota")).to_be_empty()  # no el dia d'abans
    page.unroute(re.compile("/calendari/"))
    # El calendari no ho torna a preguntar, però el formulari té canvis sense desar (ENC-155):
    # en marxar es pregunta una vegada, i amb el sí se'n surt.
    assert len(asked) == 1
    leave.append(True)
    page.get_by_role("link", name="Tornar a les activitats").click()
    expect(page).to_have_url(re.compile("/activitats/$"))
    assert len(asked) == 2


def test_a_form_that_redraws_itself_still_counts_as_unsaved(
    page, live_server, form_url, page_checks
):
    login_admin(page, live_server.url, "cursos.prova")
    open_form(page, form_url)  # es redibuixa amb els camps del tipus: no s'ha desat res
    asked = []
    page.on("dialog", lambda question: (asked.append(question.type), question.dismiss()))
    page.get_by_role("link", name="Pestanya nova").click()
    page.wait_for_timeout(300)
    assert asked == ["beforeunload"]


def test_an_hour_nobody_chose_is_never_silent(page, live_server, form_url, review):
    login_admin(page, live_server.url, "cursos.prova")
    open_form(page, form_url)
    closes = page.locator("#id_registration_closes_at")
    note = page.locator("#id_registration_closes_at_nota")
    link = page.get_by_role("link", name=re.compile("Obre el calendari ?: Data límit"))
    closes.focus()
    for _n in range(3):  # dia, mes i any, en blanc
        page.keyboard.press("Tab")
    page.keyboard.type("2030")
    assert closes.evaluate("input => input.validity.badInput")
    link.click()  # només hi ha l'hora: no s'hi escriu res a sobre
    expect(note).to_contain_text("a mitges")
    expect(page.get_by_role("dialog")).to_have_count(0)
    assert closes.evaluate("input => input.validity.badInput")  # l'hora hi continua
    review("hora-sense-data")

    closes.fill("")
    link.click()
    page.get_by_role("dialog").locator("[data-dia][tabindex='0']").click()
    expect(closes).to_have_value(re.compile("T00:00$"))
    expect(note).to_contain_text("Comprova l'hora: ara són les 00:00.", timeout=HTMX)
    closes.fill("2027-03-09T00:00")  # escrita a mà, ja no cal comprovar-la
    expect(note).to_have_text("dimarts 9 de març de 2027.", timeout=HTMX)

    closes.evaluate("input => { input.value = '12027-03-09T20:15'; }")  # un any de cinc xifres
    link.click()
    page.get_by_role("dialog").locator("[data-dia][tabindex='0']").click()
    expect(closes).to_have_value(re.compile(r"^\d{4}-\d\d-\d\dT20:15$"))


def test_criterion_4_without_javascript(browser, live_server, form_url):
    plain = browser.new_page(java_script_enabled=False)
    login_admin(plain, live_server.url, "cursos.prova")
    plain.goto(form_url)
    plain.get_by_label("Tipus d'activitat").select_option(label="Sortida de busseig")
    plain.get_by_role("button", name="Continua").click()
    plain.get_by_label("Data d'inici").fill("2027-03-09")
    with plain.context.expect_page() as opened:  # en una pestanya nova: el formulari no es perd
        plain.get_by_role("link", name=OPEN_START).click()
    month = opened.value
    month.goto(f"{live_server.url}{reverse('administration:calendar_month')}?data=2027-02-09")
    month.get_by_role("link", name="Després").click()
    expect(month.get_by_text("Festiu: Divendres Sant")).to_be_visible()
    expect(month.locator("[data-dia]")).to_have_count(0)
    month.set_viewport_size({"width": 390, "height": 844})
    folder = ".e2e-captures/test_criterion_4_without_javascript"
    month.screenshot(path=f"{folder}/mes-sense-javascript-390.png", full_page=True)
    expect(plain.get_by_label("Data d'inici")).to_have_value("2027-03-09")
    plain.context.close()


def test_on_a_phone_there_is_only_the_phone_picker(browser, live_server, form_url):
    context = browser.new_context(has_touch=True, is_mobile=True,
                                  viewport={"width": 390, "height": 844})  # fmt: skip
    phone = context.new_page()
    login_admin(phone, live_server.url, "cursos.prova")
    open_form(phone, form_url)
    expect(phone.get_by_role("link", name="Obre el calendari")).to_have_count(0)
    expect(phone.get_by_label("Data d'inici")).to_have_attribute("type", "date")
    phone.get_by_label("Tipus d'activitat").select_option(label="Reunió")  # uns altres camps
    expect(phone.locator("#id_place_text")).to_be_visible(timeout=HTMX)
    expect(phone.get_by_role("link", name="Obre el calendari")).to_have_count(0)
    context.close()


def test_the_copy_window_opens_the_calendar_on_top(page, live_server, form_url, review):
    """«Duplica» del llistat: el calendari surt en una segona finestra i en tancar-se torna a la
    primera amb el dia triat."""
    login_admin(page, live_server.url, "cursos.prova")
    page.goto(f"{live_server.url}{reverse('administration:activities')}")
    page.get_by_role("link", name=re.compile("Duplica ?: Illes d'exemple")).click()
    copy = page.get_by_role("dialog", name="Còpia de «Illes d'exemple»")
    copy.get_by_label("Data d'inici de la còpia").fill("2027-03-20")
    review("duplica-amb-calendari")
    copy.get_by_role("link", name=re.compile("Obre el calendari")).click()
    month = page.get_by_role("dialog", name="Març 2027")
    month.get_by_role("button", name="divendres 26 de març de 2027").click(timeout=HTMX)
    expect(month).to_be_hidden()
    expect(copy.get_by_label("Data d'inici de la còpia")).to_have_value("2027-03-26")
    expect(copy.get_by_role("status").first).to_contain_text(
        "Festiu: Divendres Sant.", timeout=HTMX
    )
    # Escriure la data i enviar de seguida: la petició de la nota no fa perdre l'enviament.
    page.route(re.compile(r"/calendari/dia/"), lambda route: None)  # no contesta mai
    copy.get_by_label("Data d'inici de la còpia").dispatch_event("change")
    copy.get_by_role("button", name="Crea la còpia").click()
    expect(page.get_by_text("(Festiu: Divendres Sant). S'ha desat igualment.")).to_be_visible()
    assert Activity.objects.filter(starts_on=datetime.date(2027, 3, 26)).exists()


def test_the_other_forms_with_the_common_field(page, live_server, form_url, review):
    """Reobrir les inscripcions, a les dues amplades."""
    outing = Activity.objects.get()
    Activity.objects.update(status=Activity.Status.REGISTRATION_CLOSED)
    login_admin(page, live_server.url, "cursos.prova")
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    expect(page.get_by_label("Data límit nova (opcional)")).to_be_visible()
    review("reobrir-amb-calendari")
