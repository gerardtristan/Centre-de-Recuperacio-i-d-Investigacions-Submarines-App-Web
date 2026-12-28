"""Duplicar una activitat al navegador (T-M02-06c3): el responsable en crea una còpia per a una
altra data des de la fitxa i arriba al formulari per revisar-la. Pantalles a 1280, 390 i 320 px
(clar i fosc). Només dades inventades."""

import re

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.helpers import an_open_outing

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
# ENC-125: el formulari s'envia amb HTMX; la resposta arriba després del clic, que no l'espera.
HTMX = 30_000
# El nom accessible porta el títol amagat al darrere («Duplica : títol»), i «Fitxa», també.
DUPLICATE = re.compile(r"^Duplica")


def test_manager_duplicates_an_outing(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada per duplicar")
    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[outing.pk])}")
    page.get_by_text("Duplica l'activitat").click()
    page.get_by_label("Data d'inici de la còpia").fill("2027-09-14")
    review("activitat-duplicar")
    page.get_by_role("button", name="Crea la còpia").click()
    expect(page.get_by_text("Còpia creada en esborrany.")).to_be_visible(timeout=HTMX)
    expect(page.get_by_role("heading", name="Edita l'activitat")).to_be_visible()


def test_manager_duplicates_from_the_list_in_a_dialog(page, live_server, transactional_db, review):
    """ENC-125: «Duplica» a la fila obre el formulari de la fitxa a la finestra comuna; un error de
    data es diu dins de la finestra, i amb la data, es va a la còpia."""
    manager = make_admin("cursos.prova", "courses_manager")
    an_open_outing(manager, title="Sortida inventada per duplicar")
    login_admin(page, live_server.url, manager.login)
    listing = f"{live_server.url}{reverse('administration:activities')}"
    page.goto(listing)
    review("llistat-amb-duplica")
    page.get_by_role("link", name=DUPLICATE).click()
    dialog = page.get_by_role("dialog", name="Còpia de «Sortida inventada per duplicar»")
    expect(dialog).to_be_visible(timeout=HTMX)
    dialog.get_by_role("button", name="Crea la còpia").click()
    expect(dialog.get_by_role("alert")).to_have_text(
        "Escriu la data d'inici de la còpia.", timeout=HTMX
    )
    page.wait_for_timeout(500)  # l'HTMX ja ha acabat d'assentar l'error
    expect(page.get_by_text("Hi ha filtres sense aplicar")).to_be_hidden()  # no s'ha filtrat res
    expect(page).to_have_url(listing)  # l'error es diu a la finestra, sense sortir del llistat
    review("llistat-duplica-error")
    dialog.get_by_label("Data d'inici de la còpia").fill("2027-09-14")
    dialog.get_by_role("button", name="Crea la còpia").click()
    expect(page.get_by_text("Còpia creada en esborrany.")).to_be_visible(timeout=HTMX)
    expect(page.get_by_role("heading", name="Edita l'activitat")).to_be_visible()


def test_without_javascript_the_link_goes_to_the_form_of_the_detail(
    browser, live_server, transactional_db
):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada per duplicar")
    context = browser.new_context(java_script_enabled=False)
    plain = context.new_page()
    login_admin(plain, live_server.url, manager.login)
    plain.goto(f"{live_server.url}{reverse('administration:activities')}")
    plain.get_by_role("link", name=DUPLICATE).click()
    detail = reverse("administration:activity_detail", args=[outing.pk])
    expect(plain).to_have_url(f"{live_server.url}{detail}?duplica=1#duplica")
    plain.get_by_label("Data d'inici de la còpia").fill("2027-09-14")
    plain.get_by_role("button", name="Crea la còpia").click()
    expect(plain.get_by_text("Còpia creada en esborrany.")).to_be_visible()
    context.close()
