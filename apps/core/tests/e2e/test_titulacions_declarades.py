"""Titulacions declarades pel soci i homologació a mà al navegador (R18-09; P-1105; RN-M02-66): una
sòcia declara una titulació (agència, nivell i any, sense foto) i la veu «pendent de verificar»;
la secretaria la verifica i en carrega una altra, ja verificada, comprovant el carnet en persona.
Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import catalogue
from apps.activities.certification_records import ENABLED_KEY
from apps.activities.models import CertificationAgency, DiverCertification
from apps.activities.tests.helpers import a_member
from apps.core.models import Setting
from conftest import PASSWORD

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def two_levels():
    manager = make_admin("cursos.prova", "courses_manager")
    padi = CertificationAgency.objects.get(name="PADI")
    return (
        catalogue.create_level(by=manager, name="Open Water (inventat)", rank=10, agency=padi),
        catalogue.create_level(by=manager, name="Advanced (inventat)", rank=20, agency=padi),
    )


def test_a_member_declares_a_certification(page, live_server, transactional_db, review):
    two_levels()
    account = a_member("Sòcia")
    account.set_password(PASSWORD)
    account.save()
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    page.goto(f"{live_server.url}{reverse('activities:my_certifications')}")
    expect(page.get_by_role("heading", name="Declara una titulació")).to_be_visible()
    expect(page.locator("input[type=file]")).to_have_count(0)  # sense foto
    review("meves-titulacions-declara")
    page.get_by_label("Agència o federació").select_option(label="PADI")
    page.get_by_label("Nivell").select_option(label="Open Water (inventat) (PADI)")
    page.get_by_label("Any en què te la vas treure").fill("1900")
    page.get_by_role("button", name="Declara la titulació").click()
    expect(page.get_by_role("alert")).to_be_visible()  # any fora de rang: error visible
    review("meves-titulacions-error")
    page.get_by_label("Any en què te la vas treure").fill("2019")
    page.get_by_role("button", name="Declara la titulació").click()
    expect(page.get_by_text("Titulació declarada")).to_be_visible()
    expect(page.get_by_role("table")).to_contain_text("Pendent de verificar")
    expect(page.get_by_role("table")).to_contain_text("2019")
    review("meves-titulacions-pendent")
    assert DiverCertification.objects.get().source == "declared"


def test_the_secretary_verifies_and_loads_by_hand(page, live_server, transactional_db, review):
    levels = two_levels()
    member = a_member("Sòcia", account=False)
    DiverCertification.objects.create(
        person=member, level=levels[0], agency=levels[0].agency, source="declared",
        issued_on="2019-01-01",
    )  # fmt: skip
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    page.goto(
        f"{live_server.url}{reverse('administration:person_certifications', args=[member.pk])}"
    )
    expect(page.get_by_role("table")).to_contain_text("sense verificar")
    expect(page.get_by_role("table")).to_contain_text("2019")
    expect(page.get_by_role("table")).not_to_contain_text("01/01/2019")
    review("titulacions-persona-pendent")
    page.get_by_role("button", name="Verifica").click()
    expect(page.get_by_text("Titulació verificada.")).to_be_visible()
    page.get_by_label("Nivell").select_option(label="Advanced (inventat)")
    page.get_by_label("Número de la titulació").fill("PADI-0077")
    page.get_by_label("Ja he comprovat el carnet: deixa-la verificada").check()
    review("titulacions-persona-homologacio")
    page.get_by_role("button", name="Carrega la titulació").click()
    expect(page.get_by_text("Titulació carregada i verificada.")).to_be_visible()
    assert all(c.is_verified for c in DiverCertification.objects.all())
    review("titulacions-persona-verificades")


def test_reject_withdraw_and_turn_off(page, live_server, transactional_db, review):
    """P-1117 C (ENC-075): la secretaria en rebutja una amb motiu; la sòcia el veu, en retira una
    altra i, amb l'ajust apagat, ja no en pot declarar cap."""
    levels = two_levels()
    account = a_member("Sòcia")
    account.set_password(PASSWORD)
    account.save()
    for level in levels:
        DiverCertification.objects.create(
            person=account.person, level=level, agency=level.agency, source="declared",
            issued_on="2019-01-01",
        )  # fmt: skip
    login_admin(page, live_server.url, make_admin("secretaria.prova", "secretary").login)
    page.goto(
        f"{live_server.url}"
        f"{reverse('administration:person_certifications', args=[account.person_id])}"
    )
    page.locator("summary", has_text="Rebutja la titulació Open Water (inventat)").click()
    page.get_by_label("Motiu del rebuig").first.fill("El carnet és d'un altre nivell (inventat).")
    review("titulacions-persona-rebutja")
    page.get_by_role("button", name="Rebutja la titulació").first.click()
    expect(page.get_by_text("Titulació rebutjada.")).to_be_visible()
    expect(page.get_by_role("table")).to_contain_text("El carnet és d'un altre nivell")
    review("titulacions-persona-rebutjada")
    page.context.clear_cookies()

    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    mine = f"{live_server.url}{reverse('activities:my_certifications')}"
    page.goto(mine)
    expect(page.get_by_role("table")).to_contain_text("El carnet és d'un altre nivell")
    page.locator("summary", has_text="Retira la titulació Advanced (inventat)").click()
    review("meves-titulacions-retira")
    page.get_by_role("button", name="Sí, retira-la").click()
    expect(page.get_by_text("Titulació retirada.")).to_be_visible()
    expect(page.get_by_role("table")).not_to_contain_text("Advanced (inventat)")
    Setting.objects.filter(key=ENABLED_KEY).update(initial_value=False)
    page.goto(mine)
    expect(page.get_by_role("heading", name="Declara una titulació")).to_have_count(0)
    review("meves-titulacions-apagat")
