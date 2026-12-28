# ruff: noqa: F811
"""ENC-103 (P-1258 A i P-1242 A, decisió 132; RN-T19, RN-M05b-17). Un càrrec que torna a «pendent»
quan la inscripció o el reforç ja és cancel·lat no el paga ningú: el tresorer hi casa la
transferència bona, i en surt una proposta de devolució nova, o l'anul·la amb un motiu. I qui porta
les inscripcions sap que se n'ha desfet la conciliació. Només dades inventades."""

import html
from uuid import uuid4

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import cancellation, closing, reinforcement
from apps.activities.charges import on_charge_paid, unpayable
from apps.activities.models import RefundProposal
from apps.core import audit, charges, erasure, events, guest_links
from apps.core.models import AuditEntry, Charge, Event, Notice, OutgoingEmail, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments import attempts, checkout, refund_views, refunds, resend
from apps.payments.models import PaymentAttempt, RefundRequest
from apps.payments.tests.test_refund_screens import LIST, decision_url
from apps.treasury import reconciliation
from apps.treasury.tests.test_reconciliation import lines, ref
from apps.treasury.tests.test_views import client_for

from .test_cancellation import fresh, provider  # noqa: F401 (provider: autouse)
from .test_reforc_cancellat_enc097 import DURING, account_of, cancel_course, leave
from .test_reinforcement import classes, course, propose  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
C, P, M = Charge.Status, RefundProposal.Status, PaymentAttempt.Method
WHY = "Casada amb la inscripció equivocada (inventat)."
GONE = "Aquest càrrec ja no s'ha de pagar: allò que pagava s'ha cancel·lat."
SYSTEM = audit.system("proves-enc-103")


@pytest.fixture
def treasurer(make_admin):
    return make_admin(Role.Code.TREASURER)


def match(charge, by, amount=None):
    """Una transferència de l'extracte, casada amb el càrrec, i el que en fa cada mòdul."""
    (line,) = lines(by, (amount or charge.amount_cents, f"TRANSF {ref(charge)}"))
    done = reconciliation.confirm(line, by=by)
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=charge.pk):
        events.deliver(event.pk)
    return done


@pytest.fixture
def undone(course, treasurer):
    """Curs i reforç pagats per transferència, curs cancel·lat i les dues conciliacions desfetes."""
    main = course.student.charge
    first = match(main, treasurer)
    extra = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    ).charge
    second = match(extra, treasurer)
    cancel_course(course)
    for done in (first, second):
        reconciliation.undo(done, reason=WHY, by=treasurer)
    return fresh(main, extra)


BOTH = pytest.mark.parametrize("which", [0, 1], ids=["curs", "reforç"])


# --- Ningú no el pot pagar ------------------------------------------------------------------------


@BOTH
@pytest.mark.parametrize("method", [M.CARD, M.BIZUM, M.TRANSFER])
def test_nobody_can_pay_it_with_any_method(undone, which, method, settings):
    settings.CLUB_IBAN_TRANSFERENCIES = "ES0000000000000000000000"
    charge = undone[which]
    before = charge.attempts.count()
    with pytest.raises(attempts.ChargeNotPayable) as error:
        checkout.start_payment(charge, method, account_of(charge))
    assert type(error.value) is attempts.ChargeNotPayable
    assert charge.attempts.count() == before
    assert checkout.payment_status(charge).state == checkout.CLOSED
    assert attempts.uncollectable([charge.pk]) == {charge.pk: attempts.NO_LONGER_DUE}


@BOTH
def test_the_member_reads_it_and_does_not_see_it_at_home(undone, which, login_as):
    charge = undone[which]
    client = login_as(account_of(charge), AREA_PERSONAL)
    page = main_of(html.unescape(client.get(reverse("payments:charge", args=[charge.pk])).text))
    assert GONE in page and "Paga amb" not in page
    home = html.unescape(client.get(reverse("core:home")).text)
    assert reverse("payments:charge", args=[charge.pk]) not in home
    client.post(reverse("payments:pay_card", args=[charge.pk]))  # escrit a mà: tampoc
    assert fresh(charge)[0].status == C.PENDING


def test_a_guest_gets_no_link_and_an_old_one_does_not_pay(course, treasurer, client):
    charge = course.student.charge
    charge.person.contact_email = "convidada@example.org"
    charge.person.save()
    link = guest_links.create(charge.person, charge, by=SYSTEM)
    url = OutgoingEmail.objects.get(template="enllac-convidat").body_text
    url = next(word for word in url.split() if "/convidat/" in word or "/enllac/" in word)
    done = match(charge, treasurer)
    cancel_course(course)
    reconciliation.undo(done, reason=WHY, by=treasurer)
    link.refresh_from_db()
    link.charge.refresh_from_db()
    assert not guest_links.can_pay(link)
    with pytest.raises(attempts.ChargeNotPayable):
        checkout.start_payment(charge, M.CARD, link)
    with pytest.raises(ValidationError, match="ja no s'ha de pagar"):
        guest_links.create(charge.person, charge, by=SYSTEM)
    assert resend.resendable() == []
    page = html.unescape(client.get("/" + url.split("/", 3)[3], follow=True).text)
    assert GONE in page and "Paga ara" not in page


def test_a_started_reinforcement_is_still_owed_and_paid(course, make_admin):
    """P-1253 (A): el que ja s'havia començat, l'alumne que marxa el continua devent."""
    match(course.student.charge, make_admin(Role.Code.TREASURER))
    extra = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    ).charge
    leave(course, DURING, make_admin)
    assert fresh(extra)[0].status == C.PENDING and unpayable([extra.pk]) == set()
    assert checkout.payment_status(extra).state == checkout.PENDING
    assert "Hi ha 1 càrrec de reforç sense pagar." in closing.closing_blockers(course.activity)


# --- El tresorer hi casa la transferència bona ----------------------------------------------------


@BOTH
def test_matched_again_a_discarded_proposal_is_open_again_and_refunded_once(
    undone, treasurer, which
):
    charge = undone[which]
    proposal = RefundProposal.objects.get(charge=charge)
    cancellation.decide_refund(proposal, approve=False, note="Desfet.", by=treasurer)
    old_key = proposal.refund_key

    match(charge, treasurer)
    (proposal,) = fresh(proposal)
    assert (proposal.status, proposal.decided_by) == (P.PROPOSED, None)
    assert proposal.amount_cents == charge.amount_cents and proposal.refund_key != old_key
    entry = AuditEntry.objects.get(action=refunds.PROPOSED_AGAIN)
    assert entry.target_id == str(charge.pk)

    cancellation.decide_refund(proposal, approve=True, note="Curs anul·lat.", by=treasurer)
    assert fresh(charge)[0].status == C.CANCELLED
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=charge.pk):
        on_charge_paid(event)  # l'esdeveniment repetit no proposa ni torna res més
    assert RefundRequest.objects.filter(payment__charge=charge).count() == 1
    assert fresh(proposal)[0].status == P.DONE


@BOTH
def test_a_proposal_still_open_is_not_repeated(undone, treasurer, which):
    charge = undone[which]
    match(charge, treasurer)
    proposal = RefundProposal.objects.get(charge=charge)
    assert proposal.status == P.PROPOSED
    assert not AuditEntry.objects.filter(action=refunds.PROPOSED_AGAIN).exists()
    cancellation.decide_refund(proposal, approve=True, note="Curs anul·lat.", by=treasurer)
    assert fresh(charge)[0].status == C.CANCELLED


@BOTH
def test_discarded_with_the_good_payment_it_stays_discarded(undone, treasurer, which):
    """La decisió del tresorer sobre el pagament bo val: res no la torna a obrir sola."""
    charge = undone[which]
    match(charge, treasurer)
    proposal = RefundProposal.objects.get(charge=charge)
    cancellation.decide_refund(proposal, approve=False, note="Ho deixa al club.", by=treasurer)
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=charge.pk):
        on_charge_paid(event)
    cancellation.retry_pending_voids()
    assert fresh(proposal)[0].status == P.REJECTED


def test_the_new_proposal_is_only_what_is_left(undone, treasurer):
    charge = undone[0]
    proposal = RefundProposal.objects.get(charge=charge)
    cancellation.decide_refund(proposal, approve=False, note="Desfet.", by=treasurer)
    (line,) = lines(treasurer, (charge.amount_cents, f"TRANSF {ref(charge)}"))
    reconciliation.confirm(line, by=treasurer)
    (payment,) = charges.active_payments(charge)
    refunds.refund(payment, 1000, reason="Una part.", key=uuid4(), by=treasurer)
    for event in Event.objects.filter(name=events.CHARGE_PAID, payload__charge=charge.pk):
        on_charge_paid(event)
    assert fresh(proposal)[0].amount_cents == charge.amount_cents - 1000


# --- O l'anul·la ----------------------------------------------------------------------------------


@BOTH
def test_the_treasurer_voids_it_from_refunds_with_a_reason(undone, treasurer, which):
    charge = undone[which]
    client = client_for(treasurer)
    page = main_of(html.unescape(client.get(LIST).text))
    assert page.count(">Càrrec que ja no s'ha de pagar</td>") == 2 and charge.concept in page
    assert refund_views.waiting_count(treasurer) == 4  # dues propostes i dos càrrecs

    url = decision_url("carrec", charge)
    page = main_of(html.unescape(client.get(url).text))
    assert "Anul·la el càrrec" in page and "Fes la devolució" not in page
    answer = html.unescape(client.post(url, {"accio": "anulla", "reason": " "}).text)
    assert "Per anul·lar un càrrec cal un motiu." in main_of(answer)
    client.post(url, {"accio": "fes", "reason": "No."})  # aquesta acció no és d'un càrrec
    assert fresh(charge)[0].status == C.PENDING

    assert client.post(url, {"accio": "anulla", "reason": "No ha arribat."}).status_code == 302
    assert (fresh(charge)[0].status, charge.cancel_reason) == (C.CANCELLED, "No ha arribat.")
    entry = AuditEntry.objects.filter(target_type="core.charge", target_id=str(charge.pk)).last()
    assert (entry.actor_account, entry.new_value) == (treasurer, C.CANCELLED)
    assert client.post(url, {"accio": "anulla", "reason": "Un altre cop."}).status_code == 404
    page = main_of(html.unescape(client.get(LIST).text))
    assert page.count(">Càrrec que ja no s'ha de pagar</td>") == 1


def test_discarded_the_course_can_be_closed_and_the_person_erased(undone, treasurer):
    for proposal in RefundProposal.objects.all():
        cancellation.decide_refund(proposal, approve=False, note="Desfet.", by=treasurer)
    assert closing.closing_blockers(proposal.enrolment.activity) == []
    person = undone[0].person
    assert any("càrrecs pendents" in reason for reason in erasure.blockers(person))
    for charge in undone:
        refunds.void_charge(charge, reason="No ha arribat.", by=treasurer)
    assert erasure.blockers(person) == []


@pytest.mark.parametrize("role", [Role.Code.SECRETARY, Role.Code.COURSES_MANAGER, "president"])
def test_only_the_treasurer_voids_it(undone, make_admin, role):
    account = make_admin(role)
    with pytest.raises(Http404):
        refunds.void_charge(undone[0], reason="Prova.", by=account)
    url = decision_url("carrec", undone[0])
    assert client_for(account).post(url, {"accio": "anulla", "reason": "x"}).status_code == 404
    assert fresh(undone[0])[0].status == C.PENDING


def test_it_is_not_voided_with_money_that_may_have_arrived(undone, treasurer):
    main, extra = undone
    lines(treasurer, (main.amount_cents, f"TRANSF {ref(main)}"))  # l'extracte ja la proposa
    with pytest.raises(ValidationError, match="per confirmar"):
        refunds.void_charge(main, reason="Prova.", by=treasurer)
    stale = Charge.objects.get(pk=extra.pk)
    match(extra, treasurer)  # es paga mentre el tresorer té la pàgina oberta
    with pytest.raises(ValidationError, match="ja no està pendent"):
        refunds.void_charge(stale, reason="Prova.", by=treasurer)
    assert fresh(extra)[0].status == C.PAID


def test_only_charges_that_are_no_longer_due_are_listed(course, treasurer):
    """El d'una inscripció viva no surt a «Devolucions» ni s'hi pot anul·lar per l'adreça."""
    charge = course.student.charge
    assert not refunds.charges_to_void().exists()
    client = client_for(treasurer)
    url = decision_url("carrec", charge)
    assert client.get(url).status_code == 404
    assert client.post(url, {"accio": "anulla", "reason": "x"}).status_code == 404


# --- (b) Qui porta les inscripcions ho sap (P-1242) -----------------------------------------------


@BOTH
def test_undoing_a_transfer_tells_who_handles_the_enrolment(course, treasurer, make_admin, which):
    manager = course.manager
    manager.notification_email = "cursos@example.org"
    manager.save()
    charge = course.student.charge
    done = match(charge, treasurer)
    if which:
        charge = reinforcement.confirm(
            propose(course), by=manager, sessions_data=classes(course, 2)
        ).charge
        done = match(charge, treasurer)
    Notice.objects.all().delete()
    reconciliation.undo(done, reason=WHY, by=treasurer)
    [notice] = Notice.objects.filter(account=manager)
    assert notice.title == "El pagament s'ha anul·lat i el càrrec torna a estar pendent"
    assert notice.url == reverse("administration:activity_participants", args=[course.activity.pk])
    [mail] = OutgoingEmail.objects.filter(template="avis-pagament-anullat")
    assert mail.to_address == "cursos@example.org" and f"Càrrec {charge.pk}:" in mail.body_text
    assert course.student.person.last_name not in mail.body_text
    course.student.refresh_from_db()
    assert course.student.status == "confirmed"  # no canvia sola: la persona encara la pot pagar
    assert unpayable([charge.pk]) == set()
