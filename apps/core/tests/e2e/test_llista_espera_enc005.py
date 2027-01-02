"""ENC-005 al navegador. A Participants, «Gestiona» una fila: el responsable mou algú de la llista
d'espera amb motiu (AC16) i cancel·la una inscripció en nom del participant amb motiu (AC5); la
plaça que s'allibera s'ofereix al primer de la llista, que l'accepta a «Les meves activitats».
Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import enrolment
from apps.activities.models import Enrolment
from apps.activities.tests.helpers import a_member, an_open_outing

from .conftest import login_admin, make_admin
from .test_activitats_meves import log_in

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
REASON = "Motiu inventat de proves."


def test_move_cancel_on_behalf_and_accept_the_offer(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada plena", max_places=1)
    accounts = {}
    for first in ("Ocupa", "Primera", "Segona", "Tercera"):
        accounts[first] = a_member(first)
        enrolment.enrol(outing, accounts[first].person, channel="account", actor=accounts[first])

    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_participants", args=[outing.pk]))
    expect(page.get_by_role("link", name="Gestiona")).to_have_count(4)
    review("participants-gestiona")

    page.get_by_role("row", name="Tercera Prova").get_by_role("link", name="Gestiona").click()
    expect(page.get_by_text("posició 3 de 3")).to_be_visible()
    expect(page.get_by_role("button", name="Ofereix la plaça")).to_have_count(0)  # cap lliure
    review("gestiona-llista-espera")
    page.get_by_label("Posició nova").fill("1")
    page.get_by_role("button", name="Mou", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("cal un motiu")
    page.locator("#mou-motiu").fill(REASON)
    page.get_by_role("button", name="Mou", exact=True).click()
    expect(page.get_by_role("status")).to_contain_text("Posició desada.")
    expect(page.get_by_role("row", name="Tercera Prova")).to_contain_text("1")

    page.get_by_role("row", name="Ocupa Prova").get_by_role("link", name="Gestiona").click()
    page.locator("#cancella-motiu").fill(REASON)
    review("gestiona-cancella")
    page.get_by_role("button", name="Cancel·la la inscripció").click()
    expect(page.get_by_role("status")).to_contain_text("Inscripció cancel·lada.")
    tercera = Enrolment.objects.get(person=accounts["Tercera"].person)
    assert tercera.status == Enrolment.Status.OFFERED  # la plaça, a la primera de la llista

    log_in(page, live_server, accounts["Tercera"])
    page.goto(f"{live_server.url}{reverse('activities:mine')}")
    expect(page.get_by_text("Per acceptar-la, fins al")).to_be_visible()
    review("meves-placa-oferta")
    page.get_by_role("button", name="Accepta la plaça").click()
    expect(page.get_by_text("Plaça acceptada.")).to_be_visible()
    expect(page.get_by_role("link", name="Paga-la")).to_be_visible()
    tercera.refresh_from_db()
    assert tercera.status == Enrolment.Status.PENDING_PAYMENT
