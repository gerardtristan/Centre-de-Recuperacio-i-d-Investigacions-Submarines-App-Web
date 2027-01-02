"""ENC-174 (Retorno, design-system §6.41): al mòbil, cada botó de la barra del soci recorda on eres;
l'enrere del telèfon i la fletxa van al mateix lloc; en sortir no en queda res. Només dades
inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import Activity
from apps.activities.tests.helpers import an_open_outing
from apps.members.models import AnnualFee
from conftest import PASSWORD

from .conftest import make_admin

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]

PHONE = {"width": 390, "height": 500}  # baix, perquè la pantalla es pugui desplaçar
STORE = "sessionStorage.getItem('cris-retorn')"


def bar(page):
    return page.get_by_role("navigation", name="Àrea de socis").locator(".ramillete-barra")


def tab(page, name):
    bar(page).get_by_role("link", name=name).click()


def login(page, live_server, builder, member):
    account = builder.personal(member.person)
    page.set_viewport_size(PHONE)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(bar(page)).to_be_visible()


def outing():
    manager = make_admin("cursos.prova", "courses_manager")
    return an_open_outing(manager, title="Sortida inventada a la cala")


def to_the_outing(page, live_server, activity):
    """Activitats, el catàleg i la sortida, clicant: tres pantalles del mateix apartat."""
    tab(page, "Activitats")
    page.get_by_role("link", name="Mira els cursos i les sortides").click()
    # El camí l'apunta un script: cal que la pantalla hagi acabat de carregar abans de sortir-ne.
    page.wait_for_url(f"{live_server.url}{reverse('activities:public_list')}")
    page.get_by_role("link", name="Més informació").click()
    detail = f"{live_server.url}{reverse('activities:public_detail', args=[activity.pk])}"
    expect(page).to_have_url(detail)
    page.wait_for_load_state()
    return detail


def arrow(page):
    return page.locator("main .retorn")


def test_each_button_keeps_its_way(page, live_server, builder, member, review, page_checks):
    activity = outing()
    login(page, live_server, builder, member)
    mine = f"{live_server.url}{reverse('activities:mine')}"
    catalogue = f"{live_server.url}{reverse('activities:public_list')}"
    detail = to_the_outing(page, live_server, activity)
    expect(arrow(page)).to_have_attribute("href", reverse("activities:public_list"))
    page.evaluate("window.scrollTo(0, 120)")

    tab(page, "Carnet")
    expect(arrow(page)).to_have_count(0)  # al principi d'un apartat no n'hi ha
    tab(page, "Activitats")
    expect(page).to_have_url(detail)
    page.wait_for_function("Math.abs(window.scrollY - 120) < 3")
    review("retorn-sortida")
    page.set_viewport_size(PHONE)

    page.go_back()  # l'enrere del telèfon: la pantalla anterior de l'apartat, no el carnet
    expect(page).to_have_url(catalogue)
    expect(arrow(page)).to_have_accessible_name("Enrere: Activitats")
    arrow(page).click()
    expect(page).to_have_url(mine)
    expect(arrow(page)).to_have_count(0)

    to_the_outing(page, live_server, activity)
    tab(page, "Carnet")
    tab(page, "Activitats")
    expect(page).to_have_url(detail)
    arrow(page).press("Enter")  # amb el teclat, al mateix lloc que l'enrere
    expect(page).to_have_url(catalogue)

    tab(page, "Activitats")  # el botó on ja ets: al principi de l'apartat
    expect(page).to_have_url(mine)
    tab(page, "Carnet")
    tab(page, "Activitats")
    expect(page).to_have_url(mine)


def test_a_screen_that_is_gone_opens_the_start(page, live_server, builder, member, page_checks):
    activity = outing()
    login(page, live_server, builder, member)
    to_the_outing(page, live_server, activity)
    tab(page, "Carnet")
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.DRAFT)
    page_checks.expect(404, reverse("activities:public_detail", args=[activity.pk]))
    tab(page, "Activitats")
    expect(page).to_have_url(f"{live_server.url}{reverse('activities:mine')}")


def test_a_link_from_outside_a_payment_and_logging_out(
    page, live_server, builder, member, page_checks
):
    activity = outing()
    login(page, live_server, builder, member)
    # Com des d'un correu: sense venir de cap pantalla, enrere és el principi de l'apartat.
    page.goto(f"{live_server.url}{reverse('activities:public_detail', args=[activity.pk])}")
    expect(arrow(page)).to_have_attribute("href", reverse("activities:mine"))

    # Les pantalles de pagament no es recorden.
    charge = AnnualFee.objects.get(member=member).charge_id
    tab(page, "Quotes")
    fees = page.url
    page.goto(f"{live_server.url}{reverse('payments:charge', args=[charge])}")
    expect(arrow(page)).to_have_count(0)
    tab(page, "Carnet")
    tab(page, "Quotes")
    expect(page).to_have_url(fees)
    assert "pagaments" not in page.evaluate(STORE)

    page.get_by_role("button", name="Surt").click()
    page.wait_for_url("**/entrar/**")
    page.wait_for_load_state()
    assert page.evaluate(STORE) is None


def test_a_half_filled_form_asks_first(page, live_server, builder, member, review, page_checks):
    login(page, live_server, builder, member)
    profile = f"{live_server.url}{reverse('members:profile')}"
    page.goto(profile)
    field = page.locator("main form[method=post] input[type=text]").first
    field.fill("Text a mitges")
    field.blur()  # mentre s'escriu, la barra s'amaga (ENC-169)
    tab(page, "Inici")
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("heading", name="Vols marxar?")).to_be_visible()
    review("retorn-formulari-a-mitges")
    page.set_viewport_size(PHONE)
    dialog.get_by_role("button", name="Continua editant").click()
    expect(page).to_have_url(profile)
    expect(field).to_have_value("Text a mitges")
    field.blur()
    assert "Text a mitges" not in (page.evaluate(STORE) or "")
    tab(page, "Inici")
    page.get_by_role("dialog").get_by_role("button", name="Marxa sense desar").click()
    expect(page).to_have_url(f"{live_server.url}/")
