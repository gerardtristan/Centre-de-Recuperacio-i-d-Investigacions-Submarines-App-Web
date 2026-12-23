"""Ajustos al navegador (T-AJ-02; 055, RN-AJ-05, CA-AJ-01 i 05; RN-RP-22): l'administrador
canvia un valor de pagaments des del menú (un valor fora de rang no es desa) i el tresorer, amb
«Cons.», veu el valor i l'historial sense formulari. Ajustos de socis (T-M01-32): el tresorer
programa un preu i canvia els recordatoris. Codis de retorn (P-291): el tresorer en canvia
l'acció. Textos dels correus (T-M00-08), àrea de socis: la secretaria edita el de la baixa; àrea
d'activitats (ENC-018): l'administrador edita el del termini de pagament. Tipus de soci (T-M01-52):
l'administrador en crea un amb el seu preu i el desactiva. Mètodes del proveïdor (P-131):
l'administrador atura el Bizum amb nota i un codi TOTP nou. Pantalles a 1280, 390 i
320 px."""

from datetime import datetime, timedelta

import pyotp
import pytest
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import business_settings, consents
from apps.core.models import Role, RolePermission, Setting

from .conftest import TOTP_KEY, login_admin, make_admin, menu_entry
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e

KEY = "payments.bizum_ui_timeout_minutes"
GIVE_UP = "payments.safety_net_give_up_hours"
LABEL = "Minuts que la pantalla espera la confirmació d'un Bizum"
GIVE_UP_LABEL = (
    "Hores que la xarxa de seguretat torna a provar una ordre abans de deixar-la a revisar"
)


def test_administrator_changes_a_value_and_treasurer_only_sees_it(page, live_server, review):
    # Les creen les migracions del 05b (T-M05b-22 i 28); aquí, si encara no hi són.
    for key, initial, low, high in ((KEY, 15, 5, 30), (GIVE_UP, 24, 24, 168)):
        Setting.objects.get_or_create(
            key=key,
            defaults={"module": "payments", "value_type": "integer", "initial_value": initial,
                      "min_value": low, "max_value": high},
        )  # fmt: skip
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    expect(page.get_by_role("heading", name="Ajustos de pagaments")).to_be_visible()
    # El valor de la 093 (T-M05b-28).
    expect(page.get_by_role("link", name=f"Canvia: {GIVE_UP_LABEL}")).to_be_visible()
    review("apartat")

    page.get_by_role("link", name=f"Canvia: {LABEL}").click()
    page.get_by_label("Valor nou").fill("31")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    review("fora-de-rang")

    page.get_by_label("Valor nou").fill("20")
    page.get_by_label("Nota").fill("Prova inventada")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    expect(page.get_by_role("cell", name="Prova inventada")).to_be_visible()
    review("desat")
    assert business_settings.get(KEY) == 20

    page.context.clear_cookies()
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    page.get_by_role("link", name=f"Historial: {LABEL}").click()
    expect(page.get_by_text("Pots veure aquest valor, però no canviar-lo.")).to_be_visible()
    expect(page.get_by_role("button", name="Desa el valor")).to_have_count(0)
    review("nomes-consulta")


def test_treasurer_schedules_a_member_price_and_edits_the_reminders(page, live_server, review):
    # T-M01-32: l'apartat de socis (les claus les crea `members/0022`). El tresorer programa un
    # preu nou amb data i nota (VC-01) i canvia la llista de recordatoris (VC-02); el text del
    # darrere del carnet (VC-03) només el pot veure.
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de socis").click()
    expect(page.get_by_role("heading", name="Ajustos de socis")).to_be_visible()
    review("socis-apartat")

    page.get_by_role("link", name="Canvia: Quota anual de cada tipus de soci: Simpatitzant").click()
    page.get_by_label("Valor nou").fill("40,00")
    page.get_by_label("En vigor des de").fill(
        (timezone.localdate() + timedelta(days=30)).isoformat()
    )
    page.get_by_label("Nota").fill("Assemblea inventada")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("socis-preu-programat")
    assert business_settings.get("members.annual_fee_cents.supporter") == 3500

    page.get_by_role("link", name="Ajustos de socis").click()
    expect(page.get_by_role("cell", name="40,00 € des del")).to_be_visible()
    page.get_by_role("link", name="Canvia: Dies dels recordatoris de quota").click()
    page.get_by_label("Valor nou").fill("-10, 0, 0")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    page.get_by_label("Valor nou").fill("-10, 0, 20")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("socis-recordatoris")
    assert business_settings.get("members.fee_reminder_offsets") == [-10, 0, 20]

    page.get_by_role("link", name="Ajustos de socis").click()
    page.get_by_role("link", name="Historial: Text del darrere del carnet").click()
    expect(page.get_by_text("Pots veure aquest valor, però no canviar-lo.")).to_be_visible()


def test_treasurer_moves_a_return_code_to_another_action(page, live_server, review):
    # P-291 (095): els codis de retorn són ajustos de pagaments (`payments/0021`). Un codi no pot
    # ser a totes dues llistes: primer es treu de «bloquegen el mandat» i després va a «reintent».
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    expect(page.get_by_role("cell", name="AC04, MD01").first).to_be_visible()
    review("codis-retorn-apartat")

    page.get_by_role("link", name="Canvia: Codis de retorn que proposen un reintent").click()
    page.get_by_label("Valor nou").fill("AM04, MD01")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("MD01 ja és a una altra llista")).to_be_visible()
    review("codis-retorn-conflicte")

    page.get_by_role("link", name="Ajustos de pagaments").click()
    page.get_by_role("link", name="Canvia: Codis de retorn que bloquegen el mandat").click()
    page.get_by_label("Valor nou").fill("AC04")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    page.get_by_role("link", name="Canvia: Codis de retorn que proposen un reintent").click()
    page.get_by_label("Valor nou").fill("AM04, MD01")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("codis-retorn-desat")
    assert business_settings.get("payments.return_codes_retry") == "AM04, MD01"


def test_secretary_previews_and_publishes_the_leave_email(page, live_server, review):
    # T-M00-08 (085, S-1 i S-3): el text del correu de baixa (`core/0047`), amb la vista prèvia
    # amb dades inventades, un text amb HTML que no es desa i la publicació amb l'historial.
    key = "texts-members.baixa-efectiva"
    Setting.objects.get_or_create(
        key=key,
        defaults={
            "module": "texts-members",
            "value_type": "text",
            "initial_value": "",
            "max_length": 5000,
        },
    )
    RolePermission.objects.get_or_create(
        role=Role.objects.get(code="secretary"),
        permission_code="settings.section.texts-members",
        defaults={"scope": "all"},
    )
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    menu_entry(page, "Ajustos").click()
    area = "Textos dels correus i de l'ajuda: socis"
    page.get_by_role("link", name=area).click()
    expect(page.get_by_role("heading", name=area)).to_be_visible()
    review("textos-apartat")

    page.get_by_role("link", name="Canvia: Correu de baixa efectiva").click()
    expect(page.get_by_label("Valor nou")).to_contain_text("des del {data}.")
    page.get_by_label("Valor nou").fill("Baixa feta\n\nHola,\n\nDes del {data} ja no ets soci.")
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.get_by_text("Des del 31/12/2026 ja no ets soci.")).to_be_visible()
    review("textos-vista-previa")

    page.get_by_label("Valor nou").fill("Baixa feta\n\n<b>Hola</b>")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()

    page.get_by_label("Valor nou").fill("Baixa feta\n\nHola,\n\nDes del {data} ja no ets soci.")
    page.get_by_label("Nota").fill("Text inventat")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    expect(page.get_by_role("cell", name="Text inventat")).to_be_visible()
    review("textos-desat")
    assert business_settings.get(key).startswith("Baixa feta\n\nHola,")


def _open_settings_with_text(page, live_server, key):
    """El text i la cel·la de l'administrador (els crea una migració), i «Ajustos» obert."""
    area = key.split(".")[0]
    Setting.objects.get_or_create(
        key=key,
        defaults={"module": area, "value_type": "text", "initial_value": "", "max_length": 5000},
    )
    RolePermission.objects.get_or_create(
        role=Role.objects.get(code="administrator"),
        permission_code=f"settings.section.{area}",
        defaults={"scope": "all"},
    )
    login_admin(page, live_server.url, make_admin("admin.prova", "administrator").login)
    menu_entry(page, "Ajustos").click()


@pytest.mark.parametrize(
    ("key", "section", "email", "shown"),
    [
        (
            "texts-licences.avis-venciment-llicencia",
            "llicències",
            "Avís al titular que la llicència caduca",
            "La teva llicència federativa (Llicència anual) caduca el 15/01/2027",
        ),
        (
            "texts-equipment.avis-carrec-lloguer",
            "material",
            "Càrrec del material llogat",
            "El lloguer té un càrrec de 12,00 €",
        ),
        (
            "texts-website.butlleti",
            "web pública",
            "Butlletí: el que envolta el contingut",
            "Reps aquest butlletí perquè t'hi vas subscriure al web del C.R.I.S.",
        ),
        (
            "texts-payments.avis-previ-remesa",
            "pagaments",
            "Avís abans de cobrar la quota domiciliada",
            "Referència del mandat: CRIS000000M01",
        ),
        (
            "texts-expenses.avis-ajut-despeses-fora",
            "despeses, marges, ajuts i facturació",
            "Ajuts: despeses fora del paquet de justificació",
            "2 despeses n'han quedat fora",
        ),
    ],
    ids=["licences", "equipment", "website", "payments", "expenses"],
)
def test_administrator_previews_the_emails_of_a_module(
    page, live_server, review, key, section, email, shown
):
    # ENC-018 (b) i (d): les àrees de llicències (`licences/0011`), material (`equipment/0014`),
    # web pública (`website/0037`) i, de la (c), pagaments (`payments/0035`)
    # i, de la (e), el mòdul 09 (`expenses/0013`).
    _open_settings_with_text(page, live_server, key)
    page.get_by_role("link", name=f"Textos dels correus: {section}").click()
    review("textos-modul-apartat")
    page.get_by_role("link", name=f"Canvia: {email}").click()
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.get_by_text(shown)).to_be_visible()
    review("textos-modul-vista-previa")


def test_administrator_edits_an_activity_email(page, live_server, review):
    # ENC-018: l'àrea dels correus d'activitats (`core/0117` i `activities/0037`), amb una variable
    # obligatòria que no es pot treure, la vista prèvia i la publicació.
    key = "texts-activities.termini-pagament"
    _open_settings_with_text(page, live_server, key)
    page.get_by_role("link", name="Textos dels correus: activitats").click()
    review("textos-activitats-apartat")

    page.get_by_role("link", name="Canvia: Termini per pagar la inscripció").click()
    text = "Paga {activitat}\n\nHola,\n\nPaga {import} abans del {termini}."
    page.get_by_label("Valor nou").fill(text)
    page.get_by_role("button", name="Desa el valor").click()
    expect(
        page.get_by_text("Falta una variable obligatòria d'aquest correu: {enllac}.")
    ).to_be_visible()
    review("textos-activitats-falta-enllac")

    page.get_by_label("Valor nou").fill(f"{text}\n{{enllac}}")
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.get_by_text("Paga 45,00 € abans del 15/01/2027 10:00.")).to_be_visible()
    review("textos-activitats-vista-previa")

    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    assert business_settings.get(key) == f"{text}\n{{enllac}}"


def test_secretary_edits_a_profile_help_text_and_the_member_sees_it(
    page, live_server, review, builder, member, secretary
):
    # T-M00-08e: la resposta d'un plafó «Ajuda» del perfil (`core/0051`), amb la vista prèvia,
    # una variable que no es desa i la publicació; el soci la veu al seu perfil.
    login_admin(page, live_server.url, secretary.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Textos dels correus i de l'ajuda: socis").click()
    page.get_by_role("link", name="Canvia: Ajuda d'«El meu perfil»: Com canvio el nom").click()
    expect(page.get_by_label("Valor nou")).to_have_value(
        "Per canviar el nom o el document, adreça't a la secretaria."
    )
    page.get_by_label("Valor nou").fill("Escriu a {nom}.")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    new = "Escriu a la secretaria des del formulari de contacte. Text inventat."
    page.get_by_label("Valor nou").fill(new)
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.get_by_text("Encara no s'ha desat res.")).to_be_visible()
    review("ajuda-vista-previa")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()

    page.context.clear_cookies()
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}/socis/perfil/")
    expect(page.get_by_text(new)).to_be_visible()
    review("ajuda-perfil")


def test_administrator_creates_a_type_with_its_price_and_deactivates_it(page, live_server, review):
    # T-M01-52 (091, RN-M01-107); s'hi arriba pel menú (T-DX-56).
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    sidebar = page.locator("#barra-lateral")
    menu_entry(page, "Tipus de soci").click()
    expect(page.get_by_role("heading", name="Tipus de soci", exact=True)).to_be_visible()
    expect(sidebar.get_by_role("link", name="Tipus de soci")).to_have_attribute(
        "aria-current", "page"
    )
    review("tipus-llista")

    page.get_by_label("Nom").fill("Juvenil")
    page.get_by_label("Codi").fill("juvenil")
    page.get_by_label("Quota anual").fill("20,00")
    page.get_by_label("De ple dret").check()
    page.get_by_label("Edat mínima").fill("10")
    page.get_by_role("button", name="Crea el tipus").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    review("tipus-ple-dret-menor")

    page.get_by_label("De ple dret").uncheck()
    page.get_by_role("button", name="Crea el tipus").click()
    expect(page.get_by_text("Tipus creat amb el seu preu.")).to_be_visible()
    expect(page.get_by_role("link", name="20,00 €")).to_be_visible()

    page.get_by_role("link", name="Edita: Juvenil").click()
    page.get_by_label("Actiu").uncheck()
    review("tipus-edita")
    page.get_by_role("button", name="Desa el tipus").click()
    expect(page.get_by_text("Tipus desat.")).to_be_visible()
    expect(page.get_by_role("cell", name="Inactiu")).to_be_visible()
    review("tipus-desactivat")
    page.get_by_role("link", name="20,00 €").click()
    expect(
        page.get_by_role("heading", name="Quota anual de cada tipus de soci: Juvenil")
    ).to_be_visible()


def test_administrator_reviews_and_publishes_a_legal_text(page, live_server, review):
    # T-M00-08b (M12): l'administrador publica una versió nova de les condicions de soci. Primer
    # la revisa (el text com el veurà la persona) i després la publica amb una nota.
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("main").get_by_role(
        "link", name="Textos legals"
    ).click()  # també al menú (T-DX-236)
    expect(page.get_by_role("heading", name="Textos legals")).to_be_visible()
    review("legals-llista")

    page.get_by_role("link", name="Versions: Condicions de soci").click()
    page.get_by_label("Text de la versió nova").fill(
        "Condicions inventades.\n\nSegon paràgraf de prova."
    )
    page.get_by_label("Nota").fill("Primera versió de prova")
    page.get_by_role("button", name="Revisa el text").click()
    expect(page.get_by_role("heading", name="Així el veurà la persona")).to_be_visible()
    review("legals-revisio")

    page.get_by_role("button", name="Publica la versió 1").click()
    expect(page.get_by_text("Versió 1 publicada")).to_be_visible()
    expect(page.get_by_role("cell", name="Primera versió de prova")).to_be_visible()
    review("legals-publicat")
    assert consents.current_text("membership_terms").content == (
        "Condicions inventades.\n\nSegon paràgraf de prova."
    )


def test_administrator_stops_bizum_with_a_totp_code(page, live_server, review):
    # P-131 (095): la configuració del proveïdor, amb codi TOTP nou i nota (`payments/0026`).
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    label = "Mètodes actius del proveïdor: Bizum"
    page.get_by_role("link", name=f"Canvia: {label}").click()
    page.get_by_label("Valor nou").select_option("0")
    page.get_by_label("Nota").fill("Prova inventada")
    page.get_by_label("El teu codi TOTP").fill("000000")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    review("proveidor-codi-erroni")

    page.get_by_label("Valor nou").select_option("0")
    page.get_by_label("Nota").fill("Prova inventada")
    page.get_by_label("El teu codi TOTP").fill(
        pyotp.TOTP(TOTP_KEY).at(datetime.now(), counter_offset=1)
    )
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("proveidor-desat")
    assert business_settings.get("payments.provider.bizum_enabled") is False


def test_treasurer_changes_the_renewal_notice_months(page, live_server, review):
    """T-M01-43e (P-399): els mesos de l'avís de renovació, abans a l'entorn, són un ajust de
    socis que edita el tresorer, d'1 a 6; un 0 no es desa."""
    treasurer = make_admin("tresoreria.avis", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de socis").click()
    expect(
        page.get_by_role("cell", name="Mesos d'antelació de l'avís de renovació")
    ).to_be_visible()
    page.get_by_role("link", name="Canvia: Mesos d'antelació de l'avís de renovació").click()
    page.get_by_label("Valor nou").fill("0")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    review("socis-avis-renovacio-error")
    page.get_by_label("Valor nou").fill("2")
    page.get_by_label("Nota").fill("Prova inventada")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("socis-avis-renovacio")
    assert business_settings.get("members.renewal_notice_months") == 2


def test_treasurer_changes_the_transfer_reminder_days(page, live_server, review):
    """T-M05b-22c (VC-16; RN-M05b-09): els dies que s'espera una transferència abans del
    recordatori, de 7 a 60, els edita el tresorer; un 6 no es desa."""
    treasurer = make_admin("tresoreria.transfer", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de pagaments").click()
    label = "Dies que s'espera una transferència abans del recordatori"
    expect(page.get_by_role("cell", name=label)).to_be_visible()
    review("pagaments-recordatori-transferencia-apartat")
    page.get_by_role("link", name=f"Canvia: {label}").click()
    page.get_by_label("Valor nou").fill("6")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    review("pagaments-recordatori-transferencia-error")
    page.get_by_label("Valor nou").fill("20")
    page.get_by_label("Nota").fill("Prova inventada")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("pagaments-recordatori-transferencia")
    assert business_settings.get("payments.transfer_reminder_days") == 20


def test_president_edits_the_home_news_and_admin_a_dashboard_help_text(page, live_server, review):
    """T-M07-02 (M07-4, M07-6): el President, amb WP1, canvia les notícies de la portada però no
    l'interruptor del butlletí. P-488 (M08-6): l'administrador escriu el text d'ajuda d'un
    indicador del dashboard, que la fila anomena pel nom de l'indicador."""
    president = make_admin("presidencia.web", "president")
    login_admin(page, live_server.url, president.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de la web pública").click()
    expect(page.get_by_role("cell", name="Notícies a la portada")).to_be_visible()
    expect(page.get_by_role("link", name="Canvia: Butlletí actiu")).to_have_count(0)
    review("web-ajustos-apartat")
    page.get_by_role("link", name="Canvia: Notícies a la portada").click()
    page.get_by_label("Valor nou").fill("5")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    assert business_settings.get("website.news_on_home") == 5

    page.context.clear_cookies()
    admin = make_admin("admin.dashboard", "administrator")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos del dashboard").click()
    label = "Text d'ajuda d'un indicador: Socis actius"
    expect(page.get_by_role("link", name=f"Canvia: {label}", exact=True)).to_be_visible()
    review("dashboard-ajustos-apartat")
    page.get_by_role("link", name=f"Canvia: {label}", exact=True).click()
    page.get_by_label("Valor nou").fill("Inclou els socis d'honor (inventat).")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("dashboard-ajustos-text-ajuda")
    assert business_settings.get("dashboard.help_text.active_members").startswith("Inclou")


def test_dashboard_help_texts_are_short_cards_on_a_phone(page, live_server, review):
    # T-DX-103: els 25 textos d'ajuda del dashboard (buits d'inici). A 390 px cada targeta deixa
    # fora les cel·les sense valor (`cel-buida`) i l'enllaç diu «Canvia»; a 1280 px hi tornen.
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos del dashboard").click()
    expect(page.get_by_role("heading", name="Ajustos del dashboard")).to_be_visible()
    empty = page.locator("tbody td.cel-buida")
    assert empty.count() >= 25
    expect(empty.first).to_be_visible()  # a la taula, «—»
    page.set_viewport_size({"width": 390, "height": 844})
    assert all(not cell.is_visible() for cell in empty.all())
    first = page.locator("tbody .cel-accions a").first
    expect(first.locator('[aria-hidden="true"]')).to_have_text("Canvia")  # el nom, al lector
    page.set_viewport_size({"width": 1280, "height": 900})
    review("dashboard-apartat")
