"""«Sol·licituds de baixa» (ENC-076; P-1136 C, decisió 131; RN-M02-67; AC31): qui té el permís nou
respon amb motiu; acceptar cancel·la la inscripció i, si és pagada, només deixa la proposta de
devolució per al tresorer. Cap diner es mou. Només dades inventades."""

import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.accounts.tests.test_work_queue import queue
from apps.activities import (
    cancellation,
    leave_requests,
    member_cancellation,
    notifications,
    privacy,
)
from apps.activities.models import Activity, Enrolment, LeaveRequest, RefundProposal
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Charge, Notice, OutgoingEmail, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import an_open_outing, moment
from .test_baixa_del_soci_p1106 import money_snapshot
from .test_cancellation import enrol, fresh, pay, provider  # noqa: F401 (provider: autouse)

pytestmark = pytest.mark.django_db
R, S = Role.Code, LeaveRequest.Status
STARTED = moment(2027, 6, 14, 9)  # el dia que comença: el soci ja no pot cancel·lar sol
ASK, ANSWER = "Motiu inventat del soci.", "Resposta inventada del club."
URL = "administration:leave_requests"
HISTORY = reverse(URL, kwargs={"vista": "historial"})


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(R.SECRETARY)


def ask(manager, *, paid=False, **fields):
    row, account = enrol(an_open_outing(manager, **fields), None)
    Person.objects.filter(pk=row.person_id).update(contact_email=f"soci{row.pk}@example.org")
    if paid:
        pay(row, account)
        (row,) = fresh(row)
    member_cancellation.request_leave(row, by=account, reason=ASK, now=STARTED)
    return LeaveRequest.objects.get(enrolment=row), account


def decide(leave, by, accept, reason=ANSWER):
    return leave_requests.decide(leave, accept=accept, reason=reason, by=by, now=STARTED)


# --- La decisió ---------------------------------------------------------------------------------


def test_accepting_a_paid_one_cancels_it_and_only_proposes_the_refund(manager, secretary):
    leave, account = ask(manager, paid=True, max_places=1)
    waiting, _ = enrol(leave.enrolment.activity, None)
    before = money_snapshot()

    decide(leave, secretary, True)

    leave.refresh_from_db()
    (row,) = fresh(leave.enrolment)
    assert (leave.status, leave.decided_by, leave.decision_reason) == (
        S.ACCEPTED,
        secretary,
        ANSWER,
    )
    assert row.status == Enrolment.Status.CANCELLED and row.cancelled_by == secretary
    assert ANSWER not in row.cancelled_reason  # el text lliure només és a la sol·licitud
    (proposal,) = RefundProposal.objects.all()
    assert proposal.status == RefundProposal.Status.PROPOSED and proposal.refund_id is None
    assert row.charge.status == Charge.Status.PAID and money_snapshot() == before
    entry = AuditEntry.objects.get(action=leave_requests.DECIDED)
    assert (entry.actor_account_id, entry.reason, entry.new_value, entry.target_id) == (
        secretary.pk,
        ANSWER,
        S.ACCEPTED,
        str(leave.pk),
    )
    # Un sol avís al soci: la resposta, no també el de «inscripció cancel·lada».
    notices = Notice.objects.filter(account=account)
    assert notices.filter(title__startswith="Resposta a la teva baixa").count() == 1
    assert not notices.filter(title__startswith="Inscripció cancel·lada").exists()


def test_accepting_an_unpaid_one_cancels_the_charge_without_any_proposal(manager, secretary):
    leave, _ = ask(manager)
    decide(leave, secretary, True)
    (row,) = fresh(leave.enrolment)
    assert row.status == Enrolment.Status.CANCELLED
    assert row.charge.status == Charge.Status.CANCELLED and not RefundProposal.objects.exists()


def test_refusing_changes_nothing_tells_the_member_and_they_can_ask_again(manager, secretary):
    leave, account = ask(manager, paid=True)
    before = money_snapshot()
    decide(leave, secretary, False)
    leave.refresh_from_db()
    (row,) = fresh(leave.enrolment)
    assert leave.status == S.REFUSED and row.status == Enrolment.Status.CONFIRMED
    assert not RefundProposal.objects.exists() and money_snapshot() == before
    mail = OutgoingEmail.objects.get(template=notifications.LEAVE_ANSWER)
    assert ANSWER in mail.body_text and "la inscripció continua" in mail.body_text
    assert mail.person == account.person
    member_cancellation.request_leave(row, by=account, reason="Un altre motiu.", now=STARTED)
    assert [r.status for r in row.leave_requests.order_by("pk")] == [S.REFUSED, S.PENDING]


def test_the_answer_needs_a_reason_and_is_given_once(manager, secretary):
    leave, _ = ask(manager)
    for wrong in ("", "  ", "x" * 501):
        with pytest.raises(ValidationError):
            decide(leave, secretary, True, wrong)
    decide(leave, secretary, False)
    with pytest.raises(ValidationError, match="ja està tancada"):
        decide(leave, secretary, True)
    (row,) = fresh(leave.enrolment)
    assert row.status == Enrolment.Status.PENDING_PAYMENT


def test_nobody_answers_their_own(manager, secretary):
    leave, account = ask(manager)
    secretary.person = account.person
    with pytest.raises(ValidationError, match="una altra persona"):
        decide(leave, secretary, True)
    leave.refresh_from_db()
    assert leave.status == S.PENDING


def test_a_closed_activity_can_only_be_refused(manager, secretary):
    leave, _ = ask(manager)
    Activity.objects.filter(pk=leave.enrolment.activity_id).update(status=Activity.Status.DONE)
    with pytest.raises(ValidationError, match="ja està tancada"):
        decide(leave, secretary, True)
    (row,) = fresh(leave.enrolment)
    assert row.status in Enrolment.LIVE
    decide(leave, secretary, False)


# --- El permís nou (AC31): la secretaria sense AC5 ----------------------------------------------


def test_the_secretary_answers_but_still_cannot_cancel_for_the_participant(manager, secretary):
    leave, _ = ask(manager)
    with pytest.raises(Http404):
        cancellation.cancel_enrolment(leave.enrolment, by=secretary, reason=ANSWER, now=STARTED)
    decide(leave, secretary, True)


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.EQUIPMENT_MANAGER, R.HISTORY_DEPARTMENT, R.BOARD])
def test_the_other_roles_get_not_found(role, manager, make_admin, login_as):  # noqa: F811
    leave, account = ask(manager)
    other = make_admin(role)
    with pytest.raises(Http404):
        decide(leave, other, True)
    client = login_as(other, AREA_ADMIN)
    assert client.get(reverse(URL)).status_code == 404
    data = {"sollicitud": leave.pk, "decisio": "accepta", "motiu": ANSWER}
    assert client.post(reverse(URL), data).status_code == 404
    with pytest.raises(Http404):  # ni el mateix soci amb el seu compte personal
        decide(leave, account, True)
    leave.refresh_from_db()
    assert leave.status == S.PENDING


# --- L'avís, la cua i la pantalla ---------------------------------------------------------------


def test_the_mail_goes_to_who_has_the_permission_without_the_reason(manager, secretary, make_admin):  # noqa: F811
    board = make_admin(R.BOARD)
    for account, to in ((secretary, "secretaria"), (board, "junta")):
        account.notification_email = f"{to}@example.org"
        account.save()
    ask(manager, paid=True)
    (mail,) = OutgoingEmail.objects.filter(template=notifications.LEAVE_REQUEST)
    assert mail.to_address == "secretaria@example.org"
    assert ASK not in mail.body_text and reverse(URL) in mail.body_text
    assert "Cap diner no torna sol" in mail.body_text


def test_the_queue_of_the_home_counts_the_pending_ones(manager, secretary, make_admin):  # noqa: F811
    leave, _ = ask(manager)
    assert leave_requests.pending_count(secretary) == 1
    assert leave_requests.pending_count(make_admin(R.BOARD)) == 0
    assert queue(secretary)["baixa d&#x27;activitat demanada"] == (1, reverse(URL))
    decide(leave, secretary, False)
    assert leave_requests.pending_count(secretary) == 0


def test_the_screen_answers_and_keeps_the_history_without_contact_data(
    login_as, manager, secretary
):
    leave, account = ask(manager, paid=True)
    client = login_as(secretary, AREA_ADMIN)

    def page(url=None):
        return html.unescape(client.get(url or reverse(URL)).content.decode())

    text = page()
    assert ASK in text and leave.enrolment.activity.title in text and "Pagada" in text
    assert "45,00" not in text  # cap import: Secretaria no veu els diners de l'activitat
    assert f"soci{leave.enrolment_id}@example.org" not in text and "dades de salut" in text
    data = {"sollicitud": leave.pk, "decisio": "rebutja", "motiu": " "}
    failed = client.post(reverse(URL), data)
    assert failed.status_code == 200
    assert "Escriu el motiu" in html.unescape(failed.content.decode())
    done = client.post(reverse(URL), data | {"motiu": ANSWER})
    assert (done.status_code, done["Location"]) == (303, reverse(URL))
    assert "No hi ha cap baixa per respondre." in page()
    text = page(HISTORY)
    assert ANSWER in text and str(secretary.person) in text
    for wrong in ({"sollicitud": "x"}, {"decisio": "esborra"}, {"sollicitud": 999999}):
        assert client.post(reverse(URL), data | wrong).status_code == 404


def test_one_that_no_longer_needs_an_answer_goes_to_the_closed_ones(login_as, manager, secretary):
    leave, _ = ask(manager)
    cancellation.cancel_enrolment(
        leave.enrolment, by=manager, reason="Motiu inventat.", now=moment(2027, 6, 1)
    )
    assert leave_requests.pending_count(secretary) == 0
    client = login_as(secretary, AREA_ADMIN)
    data = {"sollicitud": leave.pk, "decisio": "accepta", "motiu": ANSWER}
    text = html.unescape(client.post(reverse(URL), data).content.decode())
    assert "ja està tancada" in text
    assert "Ja no cal respondre-la" in html.unescape(client.get(HISTORY).content.decode())


def test_the_member_sees_the_answer_and_can_ask_again_only_after_a_refusal(
    login_as, manager, secretary
):
    row, account = enrol(an_open_outing(manager), None)
    pay(row, account)  # pagada i amb l'ajust a 0: només una sol·licitud
    member_cancellation.request_leave(row, by=account, reason=ASK)
    client = login_as(account, AREA_PERSONAL)
    url = reverse("activities:enrolment_cancel", args=[row.pk])

    def mine():
        return html.unescape(client.get(reverse("activities:mine")).content.decode())

    assert "Sol·licitud de baixa enviada" in mine() and url not in mine()
    leave_requests.decide(row.leave_requests.get(), accept=False, reason=ANSWER, by=secretary)
    text = mine()
    assert "El club no ha acceptat la teva baixa" in text and ANSWER in text and url in text


# --- RGPD ---------------------------------------------------------------------------------------


def test_the_requests_are_exported_and_their_reasons_erased_also_from_the_log(
    manager,
    secretary,
    make_admin,  # noqa: F811
):
    leave, account = ask(manager)
    pending, other = ask(manager)
    decide(leave, secretary, True)
    (row,) = privacy.export(account.person)["sollicituds_de_baixa"]
    assert (row["motiu"], row["resposta"], row["estat"]) == (ASK, ANSWER, "Acceptada")
    admin = make_admin(R.ADMINISTRATOR)
    for person in (account.person, other.person):
        core_privacy.anonymise_person(person, by=admin)
    leave.refresh_from_db()
    pending.refresh_from_db()
    assert ASK not in leave.reason and ANSWER not in leave.decision_reason
    assert leave.decision_reason and pending.reason != ASK and pending.decision_reason == ""
    log = AuditEntry.objects.filter(target_type="activities.leaverequest")
    assert log.count() == 3  # dues de demanades i una de resposta: hi són, sense el text lliure
    assert not log.filter(reason__in=(ASK, ANSWER)).exists()
