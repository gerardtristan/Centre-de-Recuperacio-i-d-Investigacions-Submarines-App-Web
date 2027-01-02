"""R18-10 (P-1106; RN-M02-67; AC4): a «Les meves activitats», la sòcia cancel·la una inscripció
sense pagament (la plaça queda lliure) i, quan l'activitat ja ha començat, només pot demanar la
baixa al club (la inscripció continua). ENC-076 (P-1136 C; AC31): la secretaria respon a
«Sol·licituds de baixa», sempre amb motiu, i la sòcia en veu la resposta. Pantalles a 1280, 390 i
320 px. Només dades inventades."""

import pytest
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import enrolment, member_cancellation
from apps.activities.models import Activity, Enrolment, RefundProposal
from apps.activities.tests.helpers import a_member, an_open_outing
from apps.activities.tests.test_cancellation import pay, provider  # noqa: F401 (provider: autouse)
from apps.core.models import AuditEntry

from .conftest import login_admin, make_admin
from .test_activitats_meves import log_in

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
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

    page.get_by_role("link", name=CANCEL).click()  # ENC-169: s'obre la finestra
    expect(page.get_by_role("dialog", name="Et vols desapuntar?")).to_be_visible()
    expect(page.get_by_role("link", name="M'hi quedo")).to_be_focused()
    expect(page.get_by_text("No has pagat res: no hi ha cap devolució.")).to_be_visible()
    expect(page.get_by_text("No hi escriguis dades de salut")).to_be_visible()
    page.get_by_label("Motiu (opcional)").fill(REASON)
    review("cancella-sense-pagament")
    page.get_by_role("button", name="Desapunta'm").dblclick()  # dos clics, una acció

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


def test_the_club_answers_the_leave_requests_with_a_reason(
    page, live_server, transactional_db, review
):
    outing, account, row = _enrolled("Sortida inventada per respondre")
    Activity.objects.filter(pk=outing.pk).update(starts_on=timezone.localdate())
    row = Enrolment.objects.get(pk=row.pk)
    member_cancellation.request_leave(row, by=account, reason=REASON)
    login_admin(page, live_server.url, make_admin("secretaria.prova", "secretary").login)
    page.goto(live_server.url + reverse("administration:leave_requests"))
    expect(page.get_by_role("heading", name="Sòcia Prova")).to_be_visible()
    expect(page.get_by_text(REASON)).to_be_visible()
    review("sollicituds-de-baixa")

    page.get_by_label("Motiu de la resposta").fill("L'activitat ja ha començat (inventat).")
    page.get_by_role("button", name="No l'acceptis").click()
    expect(page.get_by_role("status")).to_contain_text("Baixa no acceptada")
    page.get_by_role("link", name="Historial", exact=True).click()  # ENC-145
    expect(page.get_by_role("cell", name="No acceptada")).to_be_visible()
    review("sollicituds-de-baixa-tancades")
    assert row.leave_requests.get().status == "refused"

    page.context.clear_cookies()
    log_in(page, live_server, account)
    page.goto(live_server.url + reverse("activities:mine"))
    expect(page.get_by_text("El club no ha acceptat la teva baixa")).to_be_visible()
    expect(page.get_by_role("link", name=REQUEST)).to_be_visible()  # en pot demanar una altra
    review("meves-activitats-resposta")
    row.refresh_from_db()
    assert row.status != Enrolment.Status.CANCELLED


def test_accepting_a_paid_leave_says_that_no_money_returns_by_itself(
    page, live_server, transactional_db, review
):
    """Una baixa pagada: la pantalla ho diu abans d'acceptar-la i només en queda la proposta de
    devolució per al tresorer."""
    outing, account, row = _enrolled("Sortida inventada pagada")
    pay(row, account)
    Activity.objects.filter(pk=outing.pk).update(starts_on=timezone.localdate())
    row = Enrolment.objects.get(pk=row.pk)
    member_cancellation.request_leave(row, by=account, reason=REASON)
    login_admin(page, live_server.url, make_admin("secretaria.prova", "secretary").login)
    page.goto(live_server.url + reverse("administration:leave_requests"))
    expect(page.get_by_text("Pagada", exact=True)).to_be_visible()
    expect(page.get_by_text("Cap diner no torna sol.")).to_be_visible()
    expect(page.get_by_text("45,00")).to_have_count(0)  # la Secretaria no veu l'import
    review("sollicituds-de-baixa-pagada")

    page.get_by_label("Motiu de la resposta").fill("D'acord (inventat).")
    page.get_by_role("button", name="Accepta la baixa").click()
    expect(page.get_by_role("status")).to_contain_text("Baixa acceptada")
    proposal = RefundProposal.objects.get(enrolment=row)
    assert proposal.status == RefundProposal.Status.PROPOSED and proposal.refund_id is None
