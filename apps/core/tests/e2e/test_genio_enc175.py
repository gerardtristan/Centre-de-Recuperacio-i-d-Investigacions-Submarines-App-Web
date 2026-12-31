"""ENC-175 al navegador (Genio): una pestanya es posa al costat amb el teclat, les dues meitats
conviuen, la finestra estreta no perd el que s'ha escrit, s'encongeix fins a la pestanya i una
pantalla que no es pot emmarcar s'obre sencera. Dades inventades."""

import pytest
from django.contrib.sessions.models import Session
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import an_open_outing

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

WIDE = {"width": 1280, "height": 900}
# El marc que el servidor no deixa obrir: com ho diu cada navegador
BLOCKED = ("ERR_BLOCKED_BY_RESPONSE", "SEC_ERROR_UNKNOWN", "X-Frame-Options", "Blocked a frame")


def _new_tab(page, base):
    """Espera que s'obri: un `goto` just després l'aturaria i canviaria la pestanya d'ara."""
    page.get_by_role("link", name="Pestanya nova").click()
    page.wait_for_url(base + reverse("administration:home"))


def _put_aside(tab):
    """El botó surt amb el cursor a sobre. Els noms, en arribar, tornen a pintar la barra, i Firefox
    no sap que el cursor hi és fins que es mou: primer, que hagin arribat."""
    expect(tab.locator(".solapa-costat")).to_have_count(1)
    tab.hover()
    tab.get_by_role("button", name="Posa-la al costat").click()


def test_two_screens_side_by_side(page, live_server, transactional_db, review, page_checks):
    admin = make_admin("admin.prova", "administrator")
    base = live_server.url
    login_admin(page, base, admin.login)
    page.set_viewport_size(WIDE)
    page.emulate_media(reduced_motion="reduce")
    page.goto(base + reverse("administration:places"))
    _new_tab(page, base)
    page.goto(base + reverse("administration:members_list"))

    # Amb el teclat: de la pestanya d'ara a la de «Llocs», i Tab fins a «Posa-la al costat».
    # El servidor ja ha dit quines hi poden anar.
    expect(page.locator(".solapa-costat")).to_have_count(1)
    page.locator(".solapa.es-activa a").focus()
    page.keyboard.press("ArrowLeft")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    panel = page.locator("aside.costat")
    frame = page.frame_locator("aside.costat iframe")
    expect(frame.get_by_role("heading", level=1)).to_have_text("Llocs")
    expect(frame.locator(".solapes")).to_be_hidden()
    expect(frame.locator(".barra-lateral")).to_be_hidden()
    assert page.evaluate("document.activeElement.tagName") == "IFRAME"

    separator = page.get_by_role("separator", name="Amplada de les dues pantalles")
    separator.focus()
    page.keyboard.press("ArrowLeft")
    expect(separator).to_have_attribute("aria-valuenow", "45")
    page.keyboard.press("F6")
    assert page.evaluate("document.activeElement.tagName") == "IFRAME"
    frame.get_by_role("heading", level=1).press("F6")
    assert page.evaluate("document.activeElement.id") == "contingut"
    review("costat")
    page.set_viewport_size(WIDE)

    # El que s'escriu al costat no es perd en estrènyer la finestra, i avisa abans de tancar.
    page.locator("aside.costat iframe").evaluate(
        "(f, url) => f.contentWindow.location.assign(url)", reverse("administration:place_add")
    )
    name = frame.get_by_role("textbox").first
    name.fill("Cala inventada")
    page.set_viewport_size({"width": 1000, "height": 800})
    expect(panel).to_be_hidden()
    expect(page.locator(".solapes-avis")).to_contain_text("torna a ser una pestanya")
    page.set_viewport_size(WIDE)
    expect(name).to_have_value("Cala inventada")

    # S'encongeix fins a la pestanya i en torna, sense recarregar.
    page.get_by_role("button", name="Encongeix-la fins a la pestanya").click()
    expect(panel).to_be_hidden()
    page.locator(".solapa.es-costat a").click()
    expect(panel).to_be_visible()
    expect(name).to_have_value("Cala inventada")
    assert page.url == base + reverse("administration:members_list")

    page.get_by_role("button", name="Tanca la pantalla del costat").click()
    page.get_by_role("button", name="Continua editant").click()
    expect(panel).to_be_visible()
    page.get_by_role("button", name="Tanca la pantalla del costat").click()
    page.get_by_role("button", name="Continua sense desar").click()
    expect(panel).to_have_count(0)

    # La meitat esquerra pot canviar de pantalla i la del costat hi continua.
    tab = page.locator(".solapa:not(.es-activa)").first
    _put_aside(tab)
    expect(panel).to_be_visible()
    page.goto(base + reverse("administration:members_list"))
    expect(panel).to_be_visible()

    # Una pantalla que no es pot emmarcar (els comptes) s'obre sencera.
    page_checks.ignore(*BLOCKED)
    page.locator("aside.costat iframe").evaluate(
        """(f, url) => { const a = f.contentDocument.createElement("a"); a.href = url;
           f.contentDocument.body.append(a); a.click(); }""",
        reverse("administration:accounts"),
    )
    page.wait_for_url(base + reverse("administration:accounts"))
    expect(panel).to_have_count(0)


@pytest.mark.parametrize("cookie", ["kept", "gone"])
@pytest.mark.parametrize("half", ["left", "side"])
def test_when_the_session_ends_both_halves_lead_to_sign_in(
    page, live_server, transactional_db, page_checks, half, cookie
):
    """ENC-175, criteri 3: caduca la sessió i, des de qualsevol meitat, s'arriba a entrar. Quan
    caduca de debò, la galeta encara hi és i pot sortir abans «La sessió ha caducat», sencera."""
    admin = make_admin("admin.prova", "administrator")
    base = live_server.url
    login_admin(page, base, admin.login)
    page.set_viewport_size(WIDE)
    page.emulate_media(reduced_motion="reduce")  # sense gest: el clic no cau a mig camí
    page.goto(base + reverse("administration:places"))
    _new_tab(page, base)
    page.goto(base + reverse("administration:members_list"))
    tab = page.locator(".solapa:not(.es-activa)").first
    _put_aside(tab)
    frame = page.frame_locator("aside.costat iframe")
    expect(frame.get_by_role("heading", level=1)).to_have_text("Llocs")

    page_checks.ignore(*BLOCKED, "401")
    if cookie == "gone":
        page.context.clear_cookies()
    else:
        Session.objects.all().delete()
    if half == "side":
        frame.get_by_role("link", name="Lloc nou").click()
    else:
        page.get_by_role("link", name="Alta presencial").click()
    again = page.get_by_role("link", name="Tornar a entrar")
    expect(again.or_(page.get_by_label("Contrasenya"))).to_be_visible()
    if again.is_visible():
        again.click()
    page.wait_for_url(lambda url: reverse("administration:login") in url)
    expect(page.locator("aside.costat")).to_have_count(0)
    expect(page.get_by_label("Contrasenya")).to_be_visible()


def _tab(page, path):
    return page.locator(f'.solapa:has(a[href="{path}"])')


def _side_by_side(page, base, path, left="administration:members_list"):
    """`path` al costat i `left` a l'esquerra."""
    page.set_viewport_size(WIDE)
    page.emulate_media(reduced_motion="reduce")
    page.goto(base + path)
    _new_tab(page, base)
    page.goto(base + reverse(left))
    tab = _tab(page, path)
    _put_aside(tab)
    return page.locator("aside.costat"), page.frame_locator("aside.costat iframe")


def _go(page, path):
    frame = page.locator("aside.costat iframe")
    frame.evaluate("(f, u) => f.contentWindow.location.assign(u)", path)


def test_the_side_screen_stays_on_screens_without_a_tab_name(
    page, live_server, transactional_db, page_checks
):
    """Dins del marc es va a «Edita» i a l'horari d'una activitat: el servidor no els dona nom,
    però el panell hi continua, i el marc diu quina pantalla és."""
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada")
    login_admin(page, live_server.url, manager.login)
    fitxa = reverse("administration:activity_detail", args=[outing.pk])
    panel, frame = _side_by_side(page, live_server.url, fitxa, "administration:activities")
    marc = page.locator("aside.costat iframe")
    expect(frame.get_by_role("heading", level=1)).to_have_text("Sortida inventada")
    for route in ("activity_edit", "activity_schedule"):
        with page.expect_response(live_server.url + reverse("administration:tab_titles")) as answer:
            _go(page, reverse(f"administration:{route}", args=[outing.pk]))
        answer.value.finished()
        page.wait_for_timeout(300)  # que la barra es torni a pintar amb la resposta
        heading = frame.get_by_role("heading", level=1)
        expect(heading).to_be_visible()
        expect(panel).to_be_visible()
        title = marc.evaluate("f => f.contentDocument.title.split(' · ')[0]")
        expect(marc).to_have_attribute("title", title)
        expect(panel).to_have_attribute("aria-label", f"Al costat: {title}")


def test_nothing_typed_at_the_side_is_lost_without_asking(
    page, live_server, transactional_db, page_checks
):
    admin = make_admin("admin.prova", "administrator")
    base = live_server.url
    login_admin(page, base, admin.login)
    panel, frame = _side_by_side(page, base, reverse("administration:places"))
    frame.get_by_role("link", name="Lloc nou").click()
    name = frame.get_by_role("textbox").first
    name.fill("Cala inventada")

    # Un enllaç de dins el marc: el navegador pregunta, i qui es queda no perd res.
    asked = []
    page.once("dialog", lambda dialog: (asked.append(dialog.type), dialog.dismiss()))
    with page.expect_event("dialog"):
        frame.get_by_role("link", name="Cancel·la").click(no_wait_after=True)
    assert asked == ["beforeunload"]
    expect(name).to_have_value("Cala inventada")

    # Enviar una finestra de dins el marc no dona per desat el que hi ha escrit a la pantalla.
    frame.locator("body").evaluate(
        """body => { const d = body.ownerDocument.createElement("dialog");
           d.innerHTML = "<form><input></form>"; body.append(d);
           const f = d.firstChild; f.addEventListener("submit", e => e.preventDefault());
           f.requestSubmit(); d.remove(); }"""
    )

    # Tancar la pestanya d'ara navega: es pregunta abans de treure-la de la barra.
    current = page.locator(".solapa.es-activa")
    current.get_by_role("button", name="Tanca la pestanya").click()
    page.get_by_role("button", name="Continua editant").click()
    expect(current).to_have_count(1)
    expect(name).to_have_value("Cala inventada")

    # En tancar el panell, el focus va a la seva pestanya.
    page.get_by_role("button", name="Tanca la pantalla del costat").click()
    page.get_by_role("button", name="Continua sense desar").click()
    expect(panel).to_have_count(0)
    expect(_tab(page, reverse("administration:place_add")).locator("a")).to_be_focused()


def test_a_link_that_leaves_the_frame_is_not_where_the_window_goes(
    page, live_server, transactional_db, page_checks
):
    admin = make_admin("admin.prova", "administrator")
    base = live_server.url
    login_admin(page, base, admin.login)
    page.context.route("https://fora.invalid/**", lambda route: route.fulfill(body=""))
    panel, frame = _side_by_side(page, base, reverse("administration:places"))
    expect(frame.get_by_role("heading", level=1)).to_have_text("Llocs")
    frame.locator("body").evaluate(
        """body => { const a = body.ownerDocument.createElement("a"); a.id = "fora";
           a.href = "https://fora.invalid/"; a.target = "_blank"; a.textContent = "Fora";
           body.prepend(a); }"""
    )
    with page.expect_popup() as popup:
        frame.locator("#fora").click()
    popup.value.close()

    page_checks.ignore(*BLOCKED)
    page.context.clear_cookies()
    page.locator("aside.costat iframe").evaluate("f => f.contentWindow.location.reload()")
    page.wait_for_url(lambda url: reverse("administration:login") in url)


def test_without_the_side_script_the_tab_still_opens(
    page, live_server, transactional_db, page_checks
):
    admin = make_admin("admin.prova", "administrator")
    base = live_server.url
    login_admin(page, base, admin.login)
    _side_by_side(page, base, reverse("administration:places"))
    page_checks.ignore("ERR_FAILED", "costat.js")
    page.route("**/costat*.js", lambda route: route.abort())
    page.reload()
    _tab(page, reverse("administration:places")).locator("a").click()
    page.wait_for_url(base + reverse("administration:places"))
