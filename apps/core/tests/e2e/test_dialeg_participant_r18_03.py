"""R18-03 (P-1114; decisió 126): a la llista de participants, el nom d'un soci obre una fitxa
resumida en un diàleg (tipus de soci i requisits). S'hi va amb el teclat, Esc el tanca i el focus
torna al nom. Qui no té «Socis: llista» (el responsable de cursos) hi veu el nom com a text i la
ruta és «no trobat»; un convidat tampoc no és mai un enllaç. Pantalles a 1280, 390 i 320 px.
Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities import enrolment
from apps.activities.tests.helpers import BEFORE_DEADLINE, a_member, an_open_outing
from apps.members.models import Member

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def _data():
    manager = make_admin("cursos.prova", "courses_manager")
    treasurer = make_admin("tresoreria.prova", "treasurer")
    outing = an_open_outing(manager, title="Sortida inventada del diàleg", min_age=16)
    rows = {}
    for first in ("Alumna", "Convidada"):
        account = a_member(first)
        rows[first] = enrolment.enrol(
            outing, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
        )
    Member.objects.filter(person=rows["Convidada"].person).delete()  # cap fitxa de soci
    return manager, treasurer, outing, rows["Alumna"]


def test_the_name_opens_the_card_in_a_dialog_and_closing_returns_the_focus(
    page, live_server, transactional_db, review
):
    _manager, treasurer, outing, _row = _data()
    login_admin(page, live_server.url, treasurer.login)
    page.goto(live_server.url + reverse("administration:activity_participants", args=[outing.pk]))
    link = page.get_by_role("link", name="Alumna Prova", exact=True)
    expect(link).to_be_visible()
    # Una convidada no té fitxa: el nom no és cap enllaç (sí que en té el del pagament a mà).
    expect(page.get_by_role("link", name="Convidada Prova", exact=True)).to_have_count(0)
    expect(page.get_by_role("rowheader", name="Convidada Prova")).to_be_visible()
    review("participants-nom-amb-enllac")

    link.focus()
    page.keyboard.press("Enter")  # amb el teclat, com amb el ratolí
    dialog = page.get_by_role("dialog", name="Alumna Prova")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_text("Tipus de soci")).to_be_visible()
    expect(dialog.get_by_text("Edat mínima: 16 anys")).to_be_visible()
    expect(dialog.get_by_role("link", name="Obre la fitxa del soci")).to_be_visible()
    expect(dialog).not_to_contain_text("@")  # cap correu, ni telèfon, ni document
    expect(dialog.get_by_role("button", name="Tanca").first).to_be_focused()
    review("fitxa-participant")

    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(link).to_be_focused()

    link.click()  # i amb el botó «Tanca»
    expect(dialog).to_be_visible()
    dialog.get_by_role("button", name="Tanca").last.click()
    expect(dialog).to_be_hidden()
    expect(link).to_be_focused()


def test_without_members_list_the_name_is_plain_text_and_the_route_is_not_found(
    page, live_server, transactional_db, page_checks
):
    manager, _treasurer, outing, row = _data()
    login_admin(page, live_server.url, manager.login)
    page.goto(live_server.url + reverse("administration:activity_participants", args=[outing.pk]))
    expect(page.get_by_role("rowheader", name="Alumna Prova")).to_be_visible()
    expect(page.get_by_role("link", name="Alumna Prova", exact=True)).to_have_count(0)
    url = reverse("administration:activity_participant_card", args=[outing.pk, row.pk])
    page_checks.expect(404, url)
    assert page.goto(live_server.url + url).status == 404
