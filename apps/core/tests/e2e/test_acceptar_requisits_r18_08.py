"""R18-08 (P-1104; RN-M02-65; AC30): a la llista de participants, qui té AC30 veu «Accepta els
requisits» a la fila d'una inscripció amb requisits per revisar, n'obre la pantalla, hi escriu el
motiu (obligatori) i la llista passa a dir qui els ha acceptat i quan. Qui no té AC30 no veu el
botó i la ruta és «no trobat». Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import enrolment
from apps.activities.models import Enrolment
from apps.activities.tests.helpers import BEFORE_DEADLINE, a_member, an_open_outing

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e
BUTTON = "Accepta els requisits"
REASON = "Ha fet un curs equivalent en un altre club (motiu inventat)."


def _data():
    manager = make_admin("cursos.prova", "courses_manager")
    outing = an_open_outing(manager, title="Sortida inventada de requisits", min_age=16)
    for first in ("Falta", "Altra"):  # sense data de naixement: «edat desconeguda»
        account = a_member(first)
        enrolment.enrol(
            outing, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
        )
    return manager, outing, Enrolment.objects.get(person__first_name="Falta")


def test_the_manager_accepts_the_missing_requirements_with_a_reason(
    page, live_server, transactional_db, review
):
    manager, outing, row = _data()
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_participants", args=[outing.pk]))
    expect(page.get_by_role("rowheader", name="Falta Prova")).to_be_visible()
    expect(page.get_by_role("link", name=BUTTON)).to_have_count(2)  # una per fila
    review("participants-amb-boto")

    page.get_by_role("row", name="Falta Prova").get_by_role("link", name=BUTTON).click()
    expect(page.get_by_role("heading", name="Falta Prova", level=1)).to_be_visible()
    expect(page.get_by_text("Edat mínima: 16 anys")).to_be_visible()
    expect(page.get_by_text("No hi escriguis dades de salut")).to_be_visible()
    review("accepta-requisits")

    page.get_by_role("button", name=BUTTON).click()  # sense motiu
    expect(page.get_by_role("alert")).to_contain_text("Cal explicar el motiu")
    page.get_by_label("Motiu").fill(REASON)
    review("accepta-requisits-error")
    page.get_by_role("button", name=BUTTON).click()

    expect(page.get_by_role("status")).to_contain_text("Requisits acceptats.")
    today = timezone.localdate().strftime("%d/%m/%Y")
    expect(page.get_by_role("row", name="Falta Prova")).to_contain_text(
        f"Requisits acceptats per Cursos Prova, {today}."
    )
    expect(page.get_by_role("link", name=BUTTON)).to_have_count(1)  # només queda l'altra fila
    review("participants-acceptats")
    row.refresh_from_db()
    assert row.requirements_accepted_reason == REASON


def test_without_ac30_there_is_no_button_and_the_route_is_not_found(
    page, live_server, transactional_db, page_checks
):
    _manager, outing, row = _data()
    treasurer = make_admin("tresoreria.prova", "treasurer")
    url = reverse("administration:activity_accept_requirements", args=[outing.pk, row.pk])
    page_checks.expect(404, url)  # el «no trobat» de sempre, no un 403
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:activity_participants", args=[outing.pk]))
    expect(page.get_by_role("rowheader", name="Falta Prova")).to_be_visible()
    expect(page.get_by_role("link", name=BUTTON)).to_have_count(0)
    assert page.goto(live_server.url + url).status == 404
