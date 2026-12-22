"""R18-10 (P-1106; RN-M02-67; AC4): a «Les meves activitats», la sòcia cancel·la una inscripció
sense pagament (la plaça queda lliure) i, quan l'activitat ja ha començat, només pot demanar la
baixa al club (la inscripció continua). Pantalles a 1280, 390 i 320 px. Només dades
inventades."""

import pytest
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import enrolment
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_member, an_open_outing
from apps.core.models import AuditEntry

from .conftest import make_admin
from .test_activitats_meves import log_in

pytestmark = pytest.mark.e2e
CANCEL, REQUEST = "Cancel·la la inscripció", "Demana la baixa"
REASON = "No puc venir aquell dia (motiu inventat)."


def _enrolled(title):
    manager = make_admin("cursos.prova", "courses_manager")
    manager.notification_email = "responsable@example.org"  # qui rep la sol·licitud de baixa
    manager.save()
    outing = an_open_outing(manager, title=title, price_member_cents=4500)
    account = a_member("Sòcia")
    with transaction.atomic():
        row = enrolment.enrol(outing, account.person, channel="account", actor=account)
    return outing, account, row


def test_the_member_cancels_an_unpaid_enrolment(page, live_server, transactional_db, review):
    outing, account, row = _enrolled("Sortida inventada de baixa")
    log_in(page, live_server, account)
    page.goto(live_server.url + reverse("activities:mine"))
    expect(page.get_by_role("heading", name=outing.title)).to_be_visible()
    expect(page.get_by_role("link", name=REQUEST)).to_have_count(0)
    review("meves-activitats-amb-boto")

    page.get_by_role("link", name=CANCEL).click()
    expect(page.get_by_role("heading", name=CANCEL, level=1)).to_be_visible()
    expect(page.get_by_text("No has pagat res: no hi ha cap devolució.")).to_be_visible()
    expect(page.get_by_text("No hi escriguis dades de salut")).to_be_visible()
    page.get_by_label("Motiu (opcional)").fill(REASON)
    review("cancella-sense-pagament")
    page.get_by_role("button", name=CANCEL).click()

    expect(page.get_by_role("status")).to_contain_text("Inscripció cancel·lada.")
    expect(page.get_by_role("link", name=CANCEL)).to_have_count(0)
    review("meves-activitats-cancellada")
    row.refresh_from_db()
    assert row.status == Enrolment.Status.CANCELLED


def test_once_started_the_member_can_only_ask_for_the_leave(
    page, live_server, transactional_db, review
):
    outing, account, row = _enrolled("Sortida inventada ja començada")
    Activity.objects.filter(pk=outing.pk).update(starts_on=timezone.localdate())
    log_in(page, live_server, account)
    page.goto(live_server.url + reverse("activities:mine"))
    expect(page.get_by_role("link", name=CANCEL)).to_have_count(0)

    page.get_by_role("link", name=REQUEST).click()
    expect(page.get_by_role("heading", name=REQUEST, level=1)).to_be_visible()
    expect(page.get_by_text("No és una cancel·lació")).to_be_visible()
    page.get_by_role("button", name="Envia la sol·licitud de baixa").click()  # sense motiu
    expect(page.get_by_role("alert")).to_contain_text("motiu")
    page.get_by_label("Motiu").fill(REASON)
    review("demana-la-baixa")
    page.get_by_role("button", name="Envia la sol·licitud de baixa").click()

    expect(page.get_by_role("status")).to_contain_text(
        "Sol·licitud enviada: el club te'n respondrà."
    )
    expect(page.get_by_text("Sol·licitud de baixa enviada")).to_be_visible()
    expect(page.get_by_role("link", name=REQUEST)).to_have_count(0)  # només una per inscripció
    review("meves-activitats-sollicitud")
    row.refresh_from_db()
    assert row.status != Enrolment.Status.CANCELLED  # la inscripció continua
    assert AuditEntry.objects.filter(action="activities.enrolment.leave_requested").count() == 1
