"""T-DX-334 (fase C del mapa de funcions per perfil; P-1121 A): l'Inici d'administració de la
secretaria i del tresorer és la seva cua de feina, no el menú repetit. Captures a 1280 i 390 px i,
a 320 px, sense desbordament. Només dades inventades."""

import datetime
import re

import pytest
from playwright.sync_api import expect

from apps.activities import catalogue, filings
from apps.activities.models import CertificationAgency
from apps.activities.tests.helpers import a_member
from apps.activities.tests.test_filings import padi_cert
from apps.core.models import ErasureRequest, LegalText
from apps.members.fee_rules import local_today
from apps.members.models import Member
from apps.members.tests.test_admissions import a_person, a_request
from apps.members.tests.test_cards import make_member as a_fee_member
from apps.members.tests.test_instalments_049 import annual
from apps.members.tests.test_roster import make_member
from apps.payments.models import DirectDebitRemittance, ProviderEvent
from apps.treasury.tests.test_reconciliation import lines
from apps.website.models import ContactMessage, ContactReason

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def tray(page):
    return page.get_by_role("region", name="Per fer ara")


def test_the_secretary_home_is_her_queue_and_each_figure_opens_its_list(
    page, live_server, texts, review
):
    a_request(a_person("Pendent", "Una"))
    a_request(a_person("Pendent", "Dues"))
    privacy, _ = LegalText.objects.get_or_create(
        kind="privacy", version=1, defaults={"content": "Política inventada"}
    )
    ContactMessage.objects.create(
        reason=ContactReason.objects.get(name="Quotes"),
        name="Laia Inventada",
        email="visitant.inventat@example.org",
        body="Quan es paga la quota d'enguany?",
        privacy_text=privacy,
    )
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    expect(page.get_by_role("heading", name="Administració del C.R.I.S.")).to_be_visible()
    expect(tray(page).get_by_role("link")).to_have_text(
        ["2 altes pendents", "1 missatge de contacte nou"]
    )
    # El menú ja no es repeteix en targetes: és a la barra lateral.
    expect(page.locator(".inici-admin-grup")).to_have_count(0)
    # Accions habituals: el que la secretaria comença, a un clic.
    shortcuts = page.get_by_role("region", name="Accions habituals")
    expect(shortcuts.get_by_role("link")).to_have_text(["Llistat de socis", "Alta presencial"])
    review("inici-secretaria")

    shortcuts.get_by_role("link", name="Alta presencial").click()
    expect(page).to_have_title(re.compile("^Alta presencial"))
    page.go_back()
    tray(page).get_by_role("link", name="2 altes pendents").click()
    expect(page).to_have_title(re.compile("^Altes pendents"))
    expect(page.get_by_role("link", name="Pendent Una", exact=True)).to_be_visible()
    expect(page.get_by_role("link", name="Pendent Dues", exact=True)).to_be_visible()


def test_the_treasurer_home_has_her_figures(page, live_server, transactional_db, review):
    ProviderEvent.objects.create(
        provider_code="fake", payload_hash="1" * 64, result=ProviderEvent.Result.TO_REVIEW
    )
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    expect(tray(page).get_by_role("link")).to_have_text(["1 notificació sense intent"])
    expect(page.locator(".inici-admin-grup")).to_have_count(0)
    review("inici-tresorer")


def test_an_empty_queue_says_so_without_links(page, live_server, transactional_db, review):
    treasurer = make_admin("tresoreria.buida", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    expect(tray(page).get_by_text("Res pendent ara.")).to_be_visible()
    expect(tray(page).get_by_role("link")).to_have_count(0)
    review("inici-buit")


def test_the_president_has_the_joins_and_changes(page, live_server, transactional_db, review):
    """T-DX-335: el president veu les altes i els canvis que decideix (encara amb targetes)."""
    a_request(a_person("Pendent", "Presidència"))
    president = make_admin("presidencia.prova", "president")
    login_admin(page, live_server.url, president.login)
    expect(tray(page).get_by_role("link")).to_have_text(["1 alta pendent"])
    review("inici-president")


def test_the_secretary_has_the_pending_homologations(page, live_server, texts, review):
    """T-DX-337 (ENC-014): la xifra de les homologacions pendents porta a la seva llista."""
    secretary = make_admin("secretaria.homologacions", "secretary")
    manager = make_admin("cursos.homologacions", "courses_manager")
    padi = CertificationAgency.objects.get(name="PADI")
    level = catalogue.create_level(by=manager, name="Open Water (inventat)", rank=10, agency=padi)
    login_admin(page, live_server.url, secretary.login)
    expect(tray(page).get_by_role("link", name="homologació")).to_have_count(0)  # a 0 no surt
    review("inici-secretaria-sense-homologacions")
    filings.request_homologation(padi_cert(a_member().person, level), by=secretary)
    page.reload()
    link = tray(page).get_by_role("link", name="homologació pendent")
    expect(link).to_have_text("1 homologació pendent")
    review("inici-secretaria-homologacions")
    link.click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Homologacions pendents")


def test_the_treasurer_has_the_unpaid_the_bank_lines_and_the_remittances(
    page, live_server, transactional_db, review
):
    """T-DX-338 (ENC-014): tres xifres més a la cua del tresorer, cadascuna amb la seva llista."""
    treasurer = make_admin("tresoreria.comptadors", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    expect(tray(page).get_by_text("Res pendent ara.")).to_be_visible()
    review("inici-tresorer-sense-comptadors")
    make_member(1, "Anna", status=Member.Status.UNPAID)
    make_member(2, "Pere", status=Member.Status.UNPAID)
    lines(treasurer, (1234, "INGRES INVENTAT A"), (5678, "INGRES INVENTAT B"))
    DirectDebitRemittance.objects.create(
        period="2026-12", collection_date=datetime.date(2026, 12, 20), item_count=1,
        status=DirectDebitRemittance.Status.DRAFT, total_cents=3500, created_by=treasurer,
    )  # fmt: skip
    page.reload()
    expect(tray(page).get_by_role("link")).to_have_text(
        ["2 socis impagats", "2 línies bancàries sense conciliar", "1 remesa per enviar"]
    )
    review("inici-tresorer-comptadors")
    tray(page).get_by_role("link", name="socis impagats").click()
    expect(page).to_have_url(re.compile(r"/socis/.*estat=unpaid"))
    expect(page.get_by_role("rowheader", name=re.compile("Anna Mero"))).to_be_visible()
    page.go_back()
    tray(page).get_by_role("link", name="sense conciliar").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Queden 2 línies per conciliar")
    page.go_back()
    tray(page).get_by_role("link", name="remesa per enviar").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Remeses")


def test_the_treasurer_has_the_candidates_to_unpaid(page, live_server, transactional_db, review):
    """T-DX-344 (ENC-015): la xifra porta a «Quotes i impagats» filtrat pels candidats."""
    treasurer = make_admin("tresoreria.candidats", "treasurer")
    overdue = local_today() - datetime.timedelta(days=40)
    annual(a_fee_member("Anna", 1301, document="00000001R"), overdue)
    annual(a_fee_member("Berta", 1302, document="00000002W"), overdue)
    login_admin(page, live_server.url, treasurer.login)
    link = tray(page).get_by_role("link", name="candidats a impagat")
    expect(link).to_have_text("2 candidats a impagat")
    review("inici-tresorer-candidats")
    link.click()
    expect(page).to_have_url(re.compile(r"/quotes/.*quota=candidat"))
    expect(page.get_by_text("Candidat a impagat", exact=False).first).to_be_visible()
    expect(page.get_by_role("rowheader")).to_have_count(2)
    review("quotes-candidats")


def test_the_administrator_has_the_gdpr_requests(page, live_server, transactional_db, review):
    """T-DX-346 (MAN-33): la xifra porta a les sol·licituds pendents, ressaltades."""
    administrator = make_admin("administracio.rgpd", "administrator")
    ErasureRequest.objects.create(
        person=a_person("Pendent", "Esborrat"), requested_by=administrator
    )
    login_admin(page, live_server.url, administrator.login)
    link = tray(page).get_by_role("link", name="RGPD")
    expect(link).to_have_text("1 sol·licitud RGPD pendent")
    review("inici-administrador")
    link.click()
    expect(page).to_have_url(re.compile(r"/rgpd/#pendents-titol$"))
    expect(page.get_by_role("rowheader").or_(page.locator("td.cel-nom")).first).to_be_visible()
    review("rgpd-pendents")
