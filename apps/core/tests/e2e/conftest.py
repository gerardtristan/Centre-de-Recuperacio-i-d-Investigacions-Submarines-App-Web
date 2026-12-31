"""Proves e2e al navegador (T-M00-07): Playwright i `live_server` de pytest-django.

Només dades inventades. Només s'executen amb `pytest -m e2e` (pyproject.toml).

- El servidor en viu té la seva connexió: les dades s'han de confirmar de debò. Per això
  `transactional_db` es redefineix aquí amb la neteja de `CommittedDataTestCase` (esborra les
  files noves), perquè el TRUNCATE de pytest-django xoca amb els disparadors del registre
  d'activitat i esborraria les dades de les migracions.
- `page_checks` fa fallar la prova si hi ha errors a la consola, errors de JavaScript,
  peticions que no arriben o respostes 4xx/5xx que la prova no ha declarat.
- `capture` desa cada pantalla a 1280 i 390 px a `.e2e-captures/<prova>/`, fora de Git.
"""

import os
import re
from pathlib import Path
from urllib.parse import urlparse

import pyotp
import pytest
from django.conf import settings
from django.utils import timezone
from playwright.sync_api import expect

from apps.accounts.models import Account, TotpDevice
from apps.accounts.sessions import AUTOMATIC_HEADER
from apps.core import consents
from apps.core.crypto import encrypt
from apps.core.models import AccountRole, Person, Role, RolePermission, Setting
from apps.equipment.models import EquipmentListDefault
from apps.members.demo_data import _Builder
from apps.members.models import MembershipNumberCounter
from conftest import PASSWORD, committed_snapshot, delete_committed_rows

# Chromium dins del paquet de Playwright (a .venv), no a la memòria cau de l'usuari.
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")

# El mateix TOTP de proves que `make_admin` (apps/core/tests/conftest.py); no és cap secret.
TOTP_KEY = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"  # gitleaks:allow (TOTP inventat de les proves)
CAPTURES = Path(settings.BASE_DIR) / ".e2e-captures"
WIDTHS = (1280, 390)
TEXT_KINDS = ("privacy", "membership_terms", "guardian_authorization")


@pytest.fixture(scope="session", autouse=True)
def _async_unsafe_only_in_e2e():
    """Playwright síncron té un bucle d'esdeveniments obert al fil principal i Django hi
    rebutja l'ORM. Només a les e2e (CA-M00-07d)."""
    # shortcut: si les e2e s'executen juntes amb les altres (`-m ""`), queda posat fins al final
    # de la sessió; amb `pytest -m e2e` no n'hi ha cap altra. Les proves síncrones no ho noten.
    previous = os.environ.get("DJANGO_ALLOW_ASYNC_UNSAFE")
    os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
    yield
    if previous is None:
        os.environ.pop("DJANGO_ALLOW_ASYNC_UNSAFE", None)
    else:
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = previous


@pytest.fixture
def transactional_db(_async_unsafe_only_in_e2e, django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        tables, start = committed_snapshot()
        # Les e2e aproven altes de debò i el comptador de números (una fila de les migracions)
        # avança: es torna al valor d'abans, perquè una altra execució amb `--reuse-db` no
        # comenci amb un comptador desfasat.
        counter = MembershipNumberCounter.objects.values_list("last_number", flat=True).first()
        # El mateix amb els ajustos de les migracions: algunes e2e en canvien el valor inicial (per
        # exemple, encenen els terminis) i, sense això, una prova unitària posterior amb
        # `--reuse-db` els trobaria canviats (T-F1-01).
        initial = dict(Setting.objects.values_list("pk", "initial_value"))
        # I amb la matriu de permisos: una e2e que treu o estreny una cel·la (`make_admin(...,
        # without=...)`) no la deixa canviada per a la prova següent (RN-RP-23).
        matrix = set(RolePermission.objects.values_list("role_id", "permission_code", "scope"))
        # I amb la llista de material per defecte dels tipus inicials (P-1348): les dades de
        # demostració en trien una de nova, que no es podria esborrar si encara la fan servir.
        defaults = dict(EquipmentListDefault.objects.values_list("pk", "equipment_list"))
        yield
        for pk, equipment_list in defaults.items():
            EquipmentListDefault.objects.filter(pk=pk).update(equipment_list=equipment_list)
        delete_committed_rows(tables, start)
        if counter is not None:
            MembershipNumberCounter.objects.filter(pk=1).update(last_number=counter)
        for pk, value in Setting.objects.filter(pk__in=initial).values_list("pk", "initial_value"):
            if value != initial[pk]:
                Setting.objects.filter(pk=pk).update(initial_value=initial[pk])
        now = set(RolePermission.objects.values_list("role_id", "permission_code", "scope"))
        for role_id, code, scope in matrix - now:
            RolePermission.objects.update_or_create(
                role_id=role_id, permission_code=code, defaults={"scope": scope}
            )


@pytest.fixture
def browser_context_args(browser_context_args, browser_name):
    """A WebKit, el que demana una pàgina amb el treballador de servei (`sw.js`) no passa per les
    respostes simulades (`page.route`). Els de la PWA es proven a Chromium."""
    if browser_name == "chromium":
        return browser_context_args
    return {**browser_context_args, "service_workers": "block"}


STATIC_RESOURCE_TYPES = frozenset({"script", "stylesheet", "image", "font"})


# Firefox · WebKit
LEFT_BEHIND = ("NS_BINDING_ABORTED", "<unknown error>", "Load request cancelled", "cancelled")


class PageChecks:
    def __init__(self, page):
        self.problems = []
        self.expected = set()  # (estat, camí) que la prova espera
        self.downloads = set()  # camins de descàrregues que la prova espera
        # Consultes automàtiques (HTMX cada pocs segons) que han trobat la sessió ja tancada.
        self.automatic_denied = set()
        self._console_resource = []  # (camí, text): es resolen en acabar
        # Textos d'errors que la prova espera (`ignore`). Safari no coneix `interactive-widget`
        # (ENC-169) i ho diu: el teclat hi tapa la pàgina com sempre, i res més no canvia.
        # Una lletra que encara venia de camí, Firefox la diu a la consola (codi d'aturada).
        self.ignored = ('"interactive-widget" not recognized', "status=2152398850")
        page.on("console", self._console)
        page.on("pageerror", lambda error: self.problems.append(f"JavaScript: {error}"))
        page.on("requestfailed", self._failed)
        page.on("response", self._response)

    def final_problems(self):
        """Els problemes, sense el missatge de consola de les consultes automàtiques denegades
        (Chromium l'escriu a part de la resposta, i pot arribar abans o després)."""
        console = [
            f"consola: {text}"
            for path, text in self._console_resource
            if path not in self.automatic_denied
        ]
        return [p for p in self.problems + console if not any(text in p for text in self.ignored)]

    def ignore(self, *texts):
        """Errors que la prova espera (per exemple, sense connexió): no compten ni a `problems`
        ni a la consola, encara que arribin després de cridar-ho (P-315)."""
        self.ignored += texts

    def expect(self, status, path):
        self.expected.add((status, path))

    def expect_download(self, path_prefix):
        """Chromium avorta (`net::ERR_ABORTED`) la navegació que es converteix en una descàrrega:
        no és cap error si la prova l'espera. Només aquest error i només en aquest camí."""
        self.downloads.add(path_prefix)

    def _console(self, message):
        # Chromium també escriu a la consola les respostes 4xx: les que la prova espera no compten.
        path = urlparse((message.location or {}).get("url", "")).path
        declared = message.text.startswith("Failed to load resource") and any(
            path == expected for _, expected in self.expected
        )
        if message.type != "error" or declared:
            return
        if message.text.startswith("Failed to load resource"):
            self._console_resource.append((path, message.text))
        else:
            self.problems.append(f"consola: {message.text}")

    def _failed(self, request):
        path = urlparse(request.url).path
        if request.failure == "net::ERR_ABORTED" and any(
            path.startswith(prefix) for prefix in self.downloads
        ):
            return
        # Firefox i WebKit (`--browser`, ENC-182 d) també diuen que s'atura el que encara venia de
        # camí quan la pàgina en deixa pas a una altra; Chromium, no. El que falla de debò surt com
        # a 4xx o 5xx a `_response`.
        if request.failure in LEFT_BEHIND:
            return
        # Un fitxer estàtic (guió, full d'estil, imatge, lletra) que la pàgina encara carregava
        # quan la prova n'ha obert una altra: Chromium l'avorta. No és cap error de la pàgina, i
        # un fitxer que falta surt com a 404 a `_response`, mai aquí. Una petició de dades (fetch
        # o XHR, HTMX) avortada continua comptant.
        if (
            request.failure == "net::ERR_ABORTED"
            and request.resource_type in STATIC_RESOURCE_TYPES
            and path.startswith("/static/")
        ):
            return
        # La vista prèvia d'un fitxer triat (T-DX-116, RN-M09-25) és un URL blob: en memòria, que
        # no surt mai a la xarxa: l'avorten el canvi de pàgina en desar o el Chromium sense
        # finestra, que no té visor de PDF.
        if request.failure == "net::ERR_ABORTED" and request.url.startswith("blob:"):
            return
        # Un iframe (la vista prèvia de l'editor de la web) que encara carregava quan la pàgina ha
        # navegat (desar, Desfés, moure un bloc): Chromium n'avorta el document. Amb la màquina
        # carregada passava de tant en tant. Un error del servidor surt com a 4xx o 5xx a
        # `_response`, mai aquí; la navegació de la pàgina mateixa avortada continua comptant.
        frame = getattr(request, "frame", None)
        if (
            request.failure == "net::ERR_ABORTED"
            and request.resource_type == "document"
            and frame is not None
            and frame.parent_frame is not None
        ):
            return
        self.problems.append(f"petició fallida: {request.method} {request.url} ({request.failure})")

    def _response(self, response):
        path = urlparse(response.url).path
        ((header, value),) = AUTOMATIC_HEADER.items()
        if response.status in (401, 403) and response.request.headers.get(header.lower()) == value:
            # Una consulta automàtica que surt quan la sessió s'acaba (en sortir, en canviar de
            # compte o en acabar la prova) no és cap error de la pàgina. Si la prova en depèn,
            # el seu `expect` ja falla.
            self.automatic_denied.add(path)
            return
        if response.status >= 400 and (response.status, path) not in self.expected:
            self.problems.append(f"{response.status} {response.request.method} {response.url}")


_warmed = []


@pytest.fixture(autouse=True)
def _warm_first_load(request):
    """P-313: la primera càrrega d'una tanda arrenca en fred el servidor i el navegador (9 s amb
    la memòria cau del disc buida, 0,3 s les següents) i, amb la màquina carregada, passava dels
    30 s de Playwright. Abans de la primera prova amb `live_server`, una visita d'escalfament a
    `/entrar/` en un context a part, una sola vegada per tanda. És l'únic temps llarg: els de les
    proves no canvien."""
    if _warmed or "live_server" not in request.fixturenames:
        return
    request.getfixturevalue("transactional_db")  # el servidor en viu consulta la base de dades
    url = request.getfixturevalue("live_server").url
    context = request.getfixturevalue("browser").new_context()
    context.new_page().goto(f"{url}/entrar/", timeout=120_000)
    context.close()
    _warmed.append(url)


@pytest.fixture(autouse=True)
def page_checks(page):
    checks = PageChecks(page)
    clear_cookies = page.context.clear_cookies

    def clear_when_quiet(**options):
        # Una resposta en vol (els títols de les pestanyes, ENC-155) tornaria a posar la galeta.
        page.wait_for_load_state("networkidle")
        clear_cookies(**options)

    page.context.clear_cookies = clear_when_quiet
    yield checks
    problems = checks.final_problems()
    assert not problems, "Problemes al navegador:\n" + "\n".join(problems)


def settle(page):
    """Espera que acabin les animacions de la pàgina (el rebut que surt, el segell…) abans de la
    captura. Totes són finites (D20: l'única contínua seria Oleaje, que s'atura sola en proves)."""
    page.evaluate(
        "() => Promise.all(document.getAnimations()"
        ".filter(a => a.effect?.getTiming().iterations !== Infinity"
        " && a.effect.target.checkVisibility()).map(a => a.finished))"
        ".catch(() => null)"
    )


@pytest.fixture
def capture(page, request):
    folder = CAPTURES / request.node.name

    def shoot(name):
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 900})
            settle(page)
            page.screenshot(path=folder / f"{name}-{width}.png", full_page=True)
        page.set_viewport_size({"width": WIDTHS[0], "height": 900})

    return shoot


NARROW = 320  # amplada mínima que demana la definició de fet de les pantalles
ALL_WIDTHS = (1280, 1024, 390, NARROW)  # amb E2E_CAPTURES_ALL=1, en clar i en fosc


# Cap transició ni animació amb final en marxa (les que no acaben mai no compten, ni les del que no
# es veu: dins d'un plegable tancat, Firefox no les comença fins que s'obre).
SETTLED_JS = """
() => document.getAnimations().every((animation) => {
  const timing = animation.effect && animation.effect.getComputedTiming();
  const seen = animation.effect && animation.effect.target.checkVisibility();
  return animation.playState !== "running" || !timing || timing.endTime === Infinity || !seen;
})
"""


@pytest.fixture
def review(page, request, capture):
    """Com `capture` i, a més, la pantalla a 320 px en clar i en fosc. Falla si a 320 px la
    pàgina es desplaça de costat (algun element no hi cap)."""
    folder = CAPTURES / request.node.name

    def shoot(name):
        capture(name)
        if os.environ.get("E2E_CAPTURES_ALL"):
            all_widths(name)
        page.set_viewport_size({"width": NARROW, "height": 800})
        for theme in ("light", "dark"):
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            # Els botons tenen transició de color: la captura espera que acabi (auto-espera de
            # Playwright sobre una condició, no un temps fix; T-DX-64).
            page.wait_for_function(SETTLED_JS)
            page.screenshot(path=folder / f"{name}-{NARROW}-{theme}.png", full_page=True)
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        page.evaluate("document.documentElement.removeAttribute('data-theme')")
        page.set_viewport_size({"width": WIDTHS[0], "height": 900})
        assert overflow <= 0, f"«{name}» es desplaça de costat a {NARROW} px ({overflow} px)"

    def all_widths(name):
        # Revisió visual en local (sessió de DISSENY): totes les amplades en clar i en fosc.
        # El CI no posa la variable i fa només les quatre captures de sempre.
        for width in ALL_WIDTHS:
            page.set_viewport_size({"width": width, "height": 900})
            for theme in ("light", "dark"):
                page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
                page.wait_for_function(SETTLED_JS)
                page.screenshot(path=folder / f"{name}-{width}-{theme}.png", full_page=True)
        page.evaluate("document.documentElement.removeAttribute('data-theme')")

    return shoot


def make_admin(username, *roles, without=()):
    """`without`: permisos trets a aquests rols a l'editor (l'administrador neix amb tots els
    editables, RN-RP-23)."""
    person = Person.objects.create(
        first_name=username.split(".")[0].title(), last_name="Prova", origin="in_person"
    )
    account = Account.objects.create_admin(
        person, username, PASSWORD, notification_email=f"{username}@example.org"
    )
    TotpDevice.objects.create(
        account=account, secret_encrypted=encrypt(TOTP_KEY), confirmed_at=timezone.now()
    )
    for code in roles:
        AccountRole.objects.create(admin_account=account, role=Role.objects.get(code=code))
    RolePermission.objects.filter(role__code__in=roles, permission_code__in=without).delete()
    return account


@pytest.fixture
def texts(transactional_db):
    """Textos legals vigents: sense, el formulari d'alta no es pot enviar."""
    publisher = make_admin("administracio.prova", "administrator")
    for kind in TEXT_KINDS:
        consents.publish_text(kind, f"Text de prova: {kind}.", by=publisher)
    return publisher


@pytest.fixture
def secretary(texts):
    return make_admin("secretaria.prova", "secretary")


@pytest.fixture
def builder(texts, secretary):
    return _Builder(secretary=secretary, treasurer=None, admin=texts, password=PASSWORD)


@pytest.fixture
def member(builder):
    """Soci de ple dret amb l'alta aprovada i la quota pagada, pels serveis del 01."""
    return builder.paid_member(
        "Pere",
        "Prova Inventat",
        "pere.prova@example.org",
        builder.full,
        privacy=True,
        membership_terms=True,
    )


def login_admin(page, base_url, username, capture=None):
    """Entrada d'administrador: nom d'usuari i contrasenya, i després el codi TOTP."""
    page.goto(f"{base_url}/{settings.ADMIN_URL_PATH}/entrar/")
    if capture:
        capture("entrada")
    page.get_by_label("Nom d'usuari").fill(username)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    if capture:
        capture("codi")
    page.get_by_label("Codi").fill(pyotp.TOTP(TOTP_KEY).now())
    page.get_by_role("button", name="Verificar").click()
    # Espera que el codi s'hagi acceptat: un `goto` just després pot avançar-se al POST i
    # trobar-se sense sessió, a l'entrada (inestable al CI de la #660).
    expect(page).not_to_have_url(re.compile(r"/entrar/codi/"))
    page.wait_for_load_state()  # amb els estils i els guions, com després d'un `goto` (ENC-060)


def login_visitor(page, base_url, email="visitant.prova@example.org"):
    """T-M01-53 (108, C.1): «Fer-se soci» només amb la sessió d'un compte personal. Un compte
    sense soci entra i torna a «Fer-se soci» (`next`)."""
    person = Person.objects.create(first_name="Visitant", origin=Person.Origin.WEB)
    account = Account.objects.create_personal(person, email, PASSWORD)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.ACTIVE)
    page.goto(f"{base_url}/entrar/?next=/fer-se-soci/")
    page.get_by_label("Correu electrònic").fill(email)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    # El formulari es veu abans que arribi HTMX: un canvi de la data de naixement fet llavors no
    # torna a dibuixar res (ENC-060).
    page.wait_for_load_state()


def menu_entry(page, name, group=None):
    """Una entrada del menú de l'administració, a punt per clicar (T-DX-62): si és dins d'un grup
    plegat, primer s'obre el grup, com faria qui fa servir el menú."""
    sidebar = page.locator("#barra-lateral")
    if group:  # ENC-143: «Informes» és a dos grups
        sidebar = sidebar.locator("li.lateral-grup", has=page.locator("summary", has_text=group))
    link = sidebar.get_by_role("link", name=name, exact=True)
    if not link.is_visible():
        # Un enllaç d'un <details> tancat no és a l'arbre d'accessibilitat: el grup, pel text.
        sidebar.locator("details", has_text=name).locator("summary").click()
    return link
