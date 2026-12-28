"""ENC-097: els càrrecs de les classes de reforç segueixen la inscripció quan es cancel·la
(RN-M02-12, 13, 15 i 37; P-M02-D passos 3 i 4). Abans es quedaven pendents i es podien pagar, o
pagats sense cap proposta de devolució. Només dades inventades."""

import html
from uuid import uuid4

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import (
    cancellation,
    closing,
    deadlines,
    enrolment,
    leave_requests,
    member_cancellation,
    notifications,
    reinforcement,
)
from apps.activities.models import Enrolment, LeaveRequest, RefundProposal
from apps.core import business_settings, charges
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Charge, OutgoingEmail, Payment, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.margins.services import activity_margin
from apps.payments import attempts, checkout, refunds
from apps.payments.models import PaymentAttempt, RefundRequest
from apps.payments.providers.base import ProviderError
from apps.payments.providers.fake import FakeProvider
from apps.payments.tests.test_processing import notify, run_queue
from apps.payments.tests.test_refund_screens import LIST, decision_url, fresh_code
from apps.treasury.tests.test_views import client_for

from .helpers import BEFORE_DEADLINE, a_member, an_open_outing, moment
from .test_cancellation import fresh, provider  # noqa: F401 (provider: autouse)
from .test_reinforcement import classes, confirmed, course, propose  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
C, P = Charge.Status, RefundProposal.Status
WIND = "Vent fort (inventat)."
DURING = moment(2027, 6, 21, 12)  # la primera classe de reforç ja s'ha fet; la segona, no


def account_of(charge):
    return Account.objects.get(person=charge.person, kind=Account.Kind.PERSONAL)


def pay(charge):
    checkout.start_payment(charge, PaymentAttempt.Method.CARD, account_of(charge))
    attempt = PaymentAttempt.objects.get(charge=charge)
    notify(attempt, event_id=f"ev-{attempt.pk}")
    run_queue()


@pytest.fixture
def extra(course):  # noqa: F811
    """El càrrec, de 30 €, del reforç confirmat d'un alumne que ja ha pagat el curs."""
    pay(course.student.charge)
    proposal = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    )
    return proposal.charge


def cancel_course(course, now=BEFORE_DEADLINE):  # noqa: F811
    return cancellation.cancel_activity(course.activity, by=course.manager, reason=WIND, now=now)


def leave(course, now, make_admin):  # noqa: F811
    """El club accepta la baixa que ha demanat l'alumne."""
    request = LeaveRequest.objects.create(enrolment=course.student, reason="Motiu inventat.")
    leave_requests.decide(
        request, accept=True, reason="D'acord.", by=make_admin(Role.Code.SECRETARY), now=now
    )


def proposed():
    return {p.charge_id: p.amount_cents for p in RefundProposal.objects.all()}


# --- El club cancel·la el curs --------------------------------------------------------------------


@pytest.mark.parametrize("now", [BEFORE_DEADLINE, DURING])  # amb una classe feta, també
def test_a_pending_reinforcement_is_voided_and_cannot_be_paid(course, extra, now):  # noqa: F811
    cancel_course(course, now)
    (extra,) = fresh(extra)
    assert (extra.status, extra.cancel_reason) == (C.CANCELLED, WIND)
    assert proposed() == {course.student.charge_id: course.student.charge.amount_cents}
    assert not any("reforç" in reason for reason in closing.closing_blockers(course.activity))
    with pytest.raises(attempts.ChargeNotPayable):
        checkout.start_payment(extra, PaymentAttempt.Method.CARD, account_of(extra))


def test_a_paid_reinforcement_has_its_own_proposal_and_its_own_refund(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    pay(extra)
    main = course.student.charge
    assert len(cancel_course(course)) == 2
    assert proposed() == {main.pk: main.amount_cents, extra.pk: 3000}
    assert "Hi ha 2 propostes de devolució sense fer." in closing.closing_blockers(course.activity)

    treasurer = make_admin(Role.Code.TREASURER)
    html = main_of(client_for(treasurer).get(LIST).content.decode())
    assert html.count(">Inscripció</td>") == 2 and extra.concept in html

    for proposal in RefundProposal.objects.all():
        cancellation.decide_refund(proposal, approve=True, note="Vent.", by=treasurer)
    done = RefundRequest.objects.values_list("payment__charge", "amount_cents")
    assert dict(done) == {main.pk: main.amount_cents, extra.pk: 3000}
    assert {charge.status for charge in fresh(main, extra)} == {C.CANCELLED}
    assert closing.closing_blockers(course.activity) == []


def test_all_the_charges_are_locked_at_once_and_in_order(course, extra):  # noqa: F811
    """Com qui casa una transferència de diversos càrrecs: no s'esperen l'un a l'altre."""
    other = confirmed(course.activity, "Una altra")
    with CaptureQueriesContext(connection) as queries:
        cancel_course(course)
    locks = [q["sql"] for q in queries if "FOR UPDATE" in q["sql"]]
    first = next(sql for sql in locks if 'FROM "core_charge"' in sql)
    assert 'ORDER BY "core_charge"."id"' in first
    assert all(str(pk) in first for pk in (course.student.charge_id, extra.pk, other.charge_id))


@pytest.mark.parametrize(
    ("result", "status", "amounts"), [("paid", C.PAID, [3000]), ("expired", C.CANCELLED, [])]
)
def test_rn_m02_37_a_reinforcement_being_paid_waits_for_its_attempt(
    course,  # noqa: F811
    extra,
    result,
    status,
    amounts,
):
    checkout.start_payment(extra, PaymentAttempt.Method.BIZUM, account_of(extra))
    attempt = PaymentAttempt.objects.get(charge=extra)
    cancel_course(course)
    (row, extra) = fresh(course.student, extra)
    assert (row.status, extra.status) == (Enrolment.Status.CANCELLED, C.PENDING)
    assert cancellation.retry_pending_voids() == 0  # encara en curs
    assert Enrolment.objects.get(pk=row.pk).void_pending_since == BEFORE_DEADLINE

    notify(attempt, status=result, event_id=f"ev-{attempt.pk}")
    run_queue()
    assert cancellation.retry_pending_voids() == 1
    assert cancellation.retry_pending_voids() == 0  # idempotent

    (row, extra) = fresh(row, extra)
    assert (row.void_pending_since, extra.status) == (None, status)
    rest = RefundProposal.objects.exclude(charge=row.charge)
    assert list(rest.values_list("amount_cents", flat=True)) == amounts


# --- L'alumne es dona de baixa ---------------------------------------------------------------


def test_leaving_before_any_class_voids_the_pending_reinforcement(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    leave(course, moment(2027, 6, 14, 12), make_admin)
    assert fresh(extra)[0].status == C.CANCELLED
    assert list(proposed()) == [course.student.charge_id]


def test_leaving_after_a_class_does_not_forgive_the_reinforcement(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    """P-1253: ningú no perd ni torna diners sense que ho decideixi una persona."""
    leave(course, DURING, make_admin)
    assert fresh(extra)[0].status == C.PENDING
    assert "Hi ha 1 càrrec de reforç sense pagar." in closing.closing_blockers(course.activity)
    assert course.student.charge_id in proposed() and extra.pk not in proposed()


@pytest.mark.parametrize(
    ("result", "status", "amount"), [("paid", C.PAID, 3000), ("expired", C.PENDING, None)]
)
def test_rn_m02_37_a_started_reinforcement_being_paid_waits_too(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
    result,
    status,
    amount,
):
    """Si el pagament entra, en queda la proposta; si no, es continua devent (P-1253)."""
    checkout.start_payment(extra, PaymentAttempt.Method.BIZUM, account_of(extra))
    leave(course, DURING, make_admin)
    notify(PaymentAttempt.objects.get(charge=extra), status=result, event_id="ev-reforc")
    run_queue()
    assert cancellation.retry_pending_voids() == 1
    assert fresh(extra)[0].status == status and proposed().get(extra.pk) == amount


@pytest.mark.parametrize(
    ("known", "since", "status"),
    [
        (True, DURING, C.CANCELLED),  # l'altra proposta no ha començat
        (True, moment(2027, 6, 26, 12), C.PENDING),  # totes dues han començat
        (False, DURING, C.PENDING),  # una classe d'abans que no diu de quina és: totes dues
    ],
)
def test_p_1253_each_reinforcement_is_owed_only_if_it_has_started(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
    known,
    since,
    status,
):
    if not known:
        course.student.reinforcement_sessions.update(reinforcement_request=None)
    data = classes(course, 6)[5:]  # el 25/06, després de DURING
    other = reinforcement.confirm(propose(course, 1), by=course.manager, sessions_data=data).charge
    leave(course, since, make_admin)
    assert [charge.status for charge in fresh(extra, other)] == [C.PENDING, status]


def test_leaving_with_the_reinforcement_paid_asks_the_treasurer(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    pay(extra)
    leave(course, DURING, make_admin)
    assert proposed()[extra.pk] == 3000 and fresh(extra)[0].status == C.PAID
    assert set(RefundProposal.objects.values_list("status", flat=True)) == {P.PROPOSED}


def cancel_page(login_as, row):
    client = login_as(Account.objects.get(person=row.person, kind="personal"), AREA_PERSONAL)
    url = reverse("activities:enrolment_cancel", args=[row.pk])
    return html.unescape(client.get(url).content.decode())


def test_rn_m02_67_the_member_reads_everything_already_paid(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
    login_as,
):
    business_settings.change(
        member_cancellation.DEADLINE_KEY, 7, make_admin(Role.Code.ADMINISTRATOR), "Prova."
    )
    main = course.student.charge.amount_cents
    assert f"Ja has pagat {charges.euros(main)}" in cancel_page(login_as, course.student)
    pay(extra)
    assert f"Ja has pagat {charges.euros(main + 3000)}" in cancel_page(login_as, course.student)


def test_rn_m02_67_a_free_course_with_a_paid_reinforcement_is_paid(
    course,  # noqa: F811
    make_admin,  # noqa: F811
    login_as,
):
    """Sense termini (VC-73 a 0), demana la baixa, i qui la respon veu que hi ha un pagament."""
    row = course.student
    Enrolment.objects.filter(pk=row.pk).update(charge=None, price_cents=0)
    done = reinforcement.confirm(
        propose(course), by=course.manager, sessions_data=classes(course, 2)
    )
    (row,) = fresh(row)
    assert member_cancellation.route(row, BEFORE_DEADLINE) == member_cancellation.CANCEL
    pay(done.charge)
    (row,) = fresh(row)
    assert "Ja l'has pagada" in cancel_page(login_as, row)

    secretary = make_admin(Role.Code.SECRETARY)
    secretary.notification_email = "secretaria@example.org"
    secretary.save()
    member_cancellation.request_leave(
        row, by=account_of(done.charge), reason="Motiu inventat.", now=BEFORE_DEADLINE
    )
    mail = OutgoingEmail.objects.get(
        template=notifications.LEAVE_REQUEST, to_address=secretary.notification_email
    )
    assert "La inscripció és pagada" in mail.body_text
    client = login_as(secretary, AREA_ADMIN)
    text = main_of(client.get(reverse("administration:leave_requests")).content.decode())
    assert "Pagada" in text and "Cap pagament fet" not in text


# --- El tresorer ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("back", "discarded"), [(1000, False), (1000, True), (3000, False), (3000, True)]
)
def test_a_refund_not_made_yet_hides_nothing(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
    back,
    discarded,
):
    """Una devolució pendent o descartada no ha tornat res: la proposta és de tot el pagat (P-250),
    i continua oberta si es descarta després de cancel·lar."""
    pay(extra)
    treasurer = make_admin(Role.Code.TREASURER)
    request = RefundRequest.objects.create(
        key=uuid4(), payment=charges.active_payments(extra)[0], amount_cents=back,
        reason="Prova.", channel=RefundRequest.Channel.PROVIDER, requested_by=treasurer,
    )  # fmt: skip
    if discarded:
        refunds.discard(request, reason="Prova.", by=treasurer)
    cancel_course(course)
    if not discarded:
        refunds.discard(request, reason="Prova.", by=treasurer)
    assert proposed().get(extra.pk) == 3000


@pytest.fixture
def fails(monkeypatch):
    """Fa la devolució amb el proveïdor caigut: queda pendent. Torna la petició."""

    def down(*args):
        raise ProviderError("caigut (inventat)")

    def attempt(action):
        with monkeypatch.context() as patch:
            patch.setattr(FakeProvider, "refund", down)
            with pytest.raises(ProviderError):
                action()
        return RefundRequest.objects.get(status="pending")

    return attempt


def approve(proposal, by):
    return cancellation.decide_refund(proposal, approve=True, note="Vent.", by=by)


def test_a_proposal_whose_refund_was_discarded_can_still_be_done(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
    fails,
):
    """El proveïdor cau, el tresorer descarta la devolució (P-250) i torna a fer la proposta."""
    treasurer = make_admin(Role.Code.TREASURER)
    pay(extra)
    cancel_course(course)
    proposal = RefundProposal.objects.get(charge=extra)
    refunds.discard(fails(lambda: approve(proposal, treasurer)), reason="No feta.", by=treasurer)
    approve(proposal, treasurer)
    assert fresh(extra)[0].status == C.CANCELLED
    assert sorted(RefundRequest.objects.values_list("status", flat=True)) == ["discarded", "done"]


def test_a_refund_discarded_while_it_is_retried_is_not_sent(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
    fails,
    monkeypatch,
):
    """Una persona la torna a provar i una altra la descarta just abans del pany: el proveïdor no
    la rep, i la proposta es pot tornar a fer una sola vegada (RN-T11)."""
    treasurer = make_admin(Role.Code.TREASURER)
    pay(extra)
    cancel_course(course)
    proposal = RefundProposal.objects.get(charge=extra)
    stuck = fails(lambda: approve(proposal, treasurer))
    sent, complete, send = [], refunds._complete, FakeProvider.refund

    def discarded_meanwhile(request, by):
        refunds.discard(stuck, reason="No feta.", by=treasurer)
        return complete(request, by)

    def counted(self, payment, amount, key):
        sent.append(amount)
        return send(self, payment, amount, key)

    monkeypatch.setattr(FakeProvider, "refund", counted)
    with monkeypatch.context() as patch:
        patch.setattr(refunds, "_complete", discarded_meanwhile)
        with pytest.raises(refunds.RefundRejected, match="descartada"):
            approve(proposal, treasurer)
    assert sent == []
    approve(proposal, treasurer)
    assert sent == [3000]


@pytest.mark.parametrize("amount", [1000, 3000])
def test_a_pending_refund_done_after_cancelling_leaves_only_the_rest(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
    fails,
    amount,
):
    treasurer = make_admin(Role.Code.TREASURER)
    pay(extra)
    (payment,) = charges.active_payments(extra)

    def by_hand():
        refunds.refund(payment, amount, reason="Demanada.", key=key, by=treasurer)

    key = uuid4()
    fails(by_hand)
    cancel_course(course)
    by_hand()  # el proveïdor torna i la pendent es fa
    proposal = RefundProposal.objects.get(charge=extra)
    if amount == 3000:
        with pytest.raises(refunds.RefundRejected, match="Descarta la proposta"):
            approve(proposal, treasurer)
    else:
        approve(proposal, treasurer)
        assert proposal.amount_cents == 2000  # el que diu la pantalla en acabar
    amounts = RefundRequest.objects.filter(status="done").values_list("amount_cents", flat=True)
    assert sum(amounts) == 3000


def test_after_a_partial_refund_the_proposal_gives_back_the_rest(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    pay(extra)
    treasurer = make_admin(Role.Code.TREASURER)
    (payment,) = charges.active_payments(extra)
    refunds.refund(payment, 1000, reason="Mitja classe.", key=uuid4(), by=treasurer)
    cancel_course(course)
    proposal = RefundProposal.objects.get(charge=extra)
    cancellation.decide_refund(proposal, approve=True, note="Vent.", by=treasurer)
    amounts = RefundRequest.objects.filter(payment=payment).values_list("amount_cents", flat=True)
    assert sorted(amounts) == [1000, 2000] and fresh(extra)[0].status == C.CANCELLED


def test_045_a_payment_undone_after_cancelling_is_explained(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    treasurer = make_admin(Role.Code.TREASURER)
    charges.record_payment(
        extra, method=Payment.Method.TRANSFER, origin="reconciliation", by=treasurer
    )
    cancel_course(course)
    charges.revert_paid_transfer(fresh(extra)[0], "Casada per error.", by=treasurer)
    proposal = RefundProposal.objects.get(charge=extra)
    client, url = client_for(treasurer), decision_url("inscripcio", proposal)

    response = client.post(url, {"accio": "fes", "reason": "Vent.", "code": fresh_code(client)})
    assert response.status_code == 200
    assert "no hi ha res per tornar" in main_of(html.unescape(response.content.decode()))
    assert not RefundRequest.objects.filter(payment__charge=extra).exists()

    client.post(url, {"accio": "descarta", "reason": "Pagament desfet."})
    proposal.refresh_from_db()
    assert proposal.status == P.REJECTED


@pytest.mark.parametrize("which", ["inscripció", "reforç"])
def test_p_1087_a_reverted_payment_tells_who_enrols(course, extra, make_admin, which):  # noqa: F811
    manager = make_admin(Role.Code.COURSES_MANAGER)
    manager.notification_email = "cursos@example.org"
    manager.save()
    charge = extra if which == "reforç" else course.student.charge
    assert notifications.notify_payment_reverted(charge) > 0
    mail = OutgoingEmail.objects.get(to_address=manager.notification_email)
    assert f"Càrrec {charge.pk}: {charge.concept}" in mail.body_text


# --- La caducitat de les places ---------------------------------------------------------------


def test_expiring_locks_all_the_charges_at_once_and_in_order(make_admin):  # noqa: F811
    """Com en cancel·lar: qui casa una transferència de diversos càrrecs no s'hi creua."""
    outing = an_open_outing(make_admin(Role.Code.COURSES_MANAGER))
    rows = [
        enrolment.enrol(outing, who.person, channel="account", actor=who, now=BEFORE_DEADLINE)
        for who in (a_member("Una"), a_member("Dues"))
    ]
    with CaptureQueriesContext(connection) as queries:
        done = deadlines.run_deadlines(now=moment(2027, 6, 10, 19))
    assert done["expired_unpaid"] == 2
    assert {charge.status for charge in fresh(*(row.charge for row in rows))} == {C.CANCELLED}
    locks = [q["sql"] for q in queries if "FOR UPDATE" in q["sql"]]
    first = next(sql for sql in locks if 'FROM "core_charge"' in sql)
    assert 'ORDER BY "core_charge"."id"' in first
    assert all(str(row.charge_id) in first for row in rows)


def test_rn_m09_06_the_forecast_only_counts_the_reinforcement_of_who_is_in(course, extra):  # noqa: F811
    pay(extra)
    price = course.student.price_cents
    assert activity_margin(course.activity).income_enrolments_cents == price + 3000
    cancel_course(course)  # la devolució encara és per decidir
    assert activity_margin(course.activity).income_enrolments_cents == 0


# --- L'esborrat RGPD ------------------------------------------------------------------------


def test_the_reason_leaves_the_log_of_the_reinforcement_charge_too(
    course,  # noqa: F811
    extra,
    make_admin,  # noqa: F811
):
    """P-1138 B: el motiu de cancel·lar és text lliure, també al registre d'aquest càrrec."""
    cancel_course(course)
    entry = AuditEntry.objects.get(target_type="core.charge", target_id=extra.pk, reason=WIND)
    person = core_privacy.anonymise_person(
        course.student.person, by=make_admin(Role.Code.ADMINISTRATOR)
    )
    assert AuditEntry.objects.get(pk=entry.pk).reason == person.anonymous_ref
