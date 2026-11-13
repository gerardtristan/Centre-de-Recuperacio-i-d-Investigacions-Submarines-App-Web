"""Cancel·lacions i propostes de devolució (T-M02-15; RN-M02-12 i RN-M02-13; CA-M02-14 i
CA-M02-15; AC4, AC17 i AC18), i el RGPD de les inscripcions (L-M02-07). Només dades inventades.
"""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.urls import reverse

from apps.activities import cancellation, enrolment, notifications, privacy, states, waitlist
from apps.activities.models import Activity, Enrolment, RefundProposal
from apps.core.models import AuditEntry, Charge, OutgoingEmail, Person
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import (
    AFTER_DEADLINE,
    BEFORE_DEADLINE,
    REASON,
    a_member,
    a_personal_account,
    an_open_outing,
    at,
    client_for,
    pay,
)

pytestmark = pytest.mark.django_db

S = Enrolment.Status
P = RefundProposal.Status
NOW = BEFORE_DEADLINE
WEATHER = "Previsió de mala mar (motiu inventat)."


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin("courses_manager")


def enrol(activity, account=None, *, now=NOW):
    account = account or a_member()
    return enrolment.enrol(activity, account.person, channel="account", actor=account, now=now)


def paid(activity, account=None):
    row = enrol(activity, account)
    pay(row.charge)
    waitlist.activity_charges.on_charge_paid({"charge_id": row.charge_id})
    row.refresh_from_db()
    assert row.status == S.CONFIRMED
    return row


def account_of(row):
    return row.person.accounts.get(kind="personal")


def mails(template):
    return OutgoingEmail.objects.filter(template=template).order_by("pk")


# --- CA-M02-14: el participant cancel·la ---------------------------------------------------------


def test_ca_m02_14_cancelling_a_paid_enrolment_proposes_a_refund_and_refunds_nothing(manager):
    outing = an_open_outing(manager)
    row = paid(outing)
    account = account_of(row)

    proposal = cancellation.cancel_enrolment(row, actor=account, now=NOW)

    row.refresh_from_db()
    assert row.status == S.CANCELLED
    assert row.cancelled_reason == cancellation.PARTICIPANT_REASON
    assert row.cancelled_by == account
    assert (proposal.status, proposal.amount_cents) == (P.PROPOSED, 4500)
    assert (proposal.enrolment, proposal.charge) == (row, row.charge)
    assert proposal.proposed_by is None  # la crea el sistema
    assert row.charge.status == Charge.Status.PAID  # cap devolució sense el tresorer
    assert AuditEntry.objects.filter(action=cancellation.PROPOSED).count() == 1
    sent = mails(notifications.ENROLMENT_CANCELLED).get()
    assert sent.to_address == account.login and "devolució" in sent.body_text


def test_cancelling_an_unpaid_enrolment_voids_the_charge_and_offers_the_place(manager):
    outing = an_open_outing(manager, max_places=1)
    row, waiting = enrol(outing), enrol(outing)

    assert cancellation.cancel_enrolment(row, actor=account_of(row), now=NOW) is None

    row.refresh_from_db()
    waiting.refresh_from_db()
    assert row.status == S.CANCELLED and row.payment_due_at is None
    assert row.charge.status == Charge.Status.CANCELLED
    assert row.charge.cancel_reason == cancellation.PARTICIPANT_REASON
    assert waiting.status == S.OFFERED  # la plaça passa al primer de la llista
    assert not RefundProposal.objects.exists()


def test_rn_m02_12_the_participant_cannot_cancel_after_the_deadline(manager):
    outing = an_open_outing(manager)
    row = paid(outing)

    assert cancellation.can_cancel_own(row, NOW)
    assert not cancellation.can_cancel_own(row, AFTER_DEADLINE)
    with pytest.raises(cancellation.CancellationClosed):
        cancellation.cancel_enrolment(row, actor=account_of(row), now=AFTER_DEADLINE)

    row.refresh_from_db()
    assert row.status == S.CONFIRMED and not RefundProposal.objects.exists()


def test_closing_by_hand_before_the_deadline_still_lets_the_participant_cancel(manager):
    outing = an_open_outing(manager)
    row = enrol(outing)
    states.close_registration(outing, by=manager, now=NOW)

    cancellation.cancel_enrolment(row, actor=account_of(row), now=NOW)

    row.refresh_from_db()
    assert row.status == S.CANCELLED


def test_leaving_the_waiting_list_closes_the_gap(manager):
    outing = an_open_outing(manager, max_places=1)
    enrol(outing)
    first, second, third = enrol(outing), enrol(outing), enrol(outing)

    cancellation.cancel_enrolment(second, actor=account_of(second), now=NOW)

    assert list(enrolment.waitlist(outing)) == [first, third]
    assert [r.waitlist_position for r in enrolment.waitlist(outing)] == [1, 2]
    second.refresh_from_db()
    assert second.status == S.CANCELLED and second.waitlist_position is None


def test_someone_with_an_offer_who_cancels_is_cancelled_and_the_next_gets_it(manager):
    outing = an_open_outing(manager, max_places=1)
    inside, first, second = enrol(outing), enrol(outing), enrol(outing)
    cancellation.cancel_enrolment(inside, actor=account_of(inside), now=NOW)
    first.refresh_from_db()
    assert first.status == S.OFFERED

    cancellation.cancel_enrolment(first, actor=account_of(first), now=NOW)

    first.refresh_from_db()
    second.refresh_from_db()
    assert first.status == S.CANCELLED and first.offer_expires_at is None
    assert second.status == S.OFFERED


def test_a_dead_enrolment_cannot_be_cancelled_again(manager):
    outing = an_open_outing(manager)
    row = enrol(outing)
    cancellation.cancel_enrolment(row, actor=account_of(row), now=NOW)
    with pytest.raises(ValidationError):
        cancellation.cancel_enrolment(row, actor=account_of(row), now=NOW)
    assert (
        AuditEntry.objects.filter(action=enrolment.STATUS_CHANGED, target_id=str(row.pk)).count()
        == 1
    )


# --- El club cancel·la una inscripció (AC17) -----------------------------------------------------


def test_the_club_cancels_an_enrolment_with_a_reason_even_after_the_deadline(manager):
    outing = an_open_outing(manager)
    row = paid(outing)

    with pytest.raises(ValidationError, match="motiu"):
        cancellation.cancel_enrolment(row, actor=manager, reason="  ", now=AFTER_DEADLINE)
    proposal = cancellation.cancel_enrolment(row, actor=manager, reason=REASON, now=AFTER_DEADLINE)

    row.refresh_from_db()
    assert (row.status, row.cancelled_reason, row.cancelled_by) == (S.CANCELLED, REASON, manager)
    assert proposal.proposed_by == manager and proposal.amount_cents == 4500
    sent = mails(notifications.ENROLMENT_CANCELLED).get()
    assert REASON in sent.body_text


def test_an_enrolment_of_a_finished_activity_cannot_be_cancelled(manager):
    outing = an_open_outing(manager)
    row = paid(outing)
    Activity.objects.filter(pk=outing.pk).update(status=Activity.Status.DONE)
    with pytest.raises(ValidationError):
        cancellation.cancel_enrolment(row, actor=manager, reason=REASON, now=NOW)


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        ("courses_manager", True),
        ("treasurer", True),
        ("president", True),
        ("administrator", True),
        ("secretary", False),
        ("instructor", False),
        ("board", False),
        ("equipment_manager", False),
    ],
)
def test_ac17_only_some_roles_cancel_someone_elses_enrolment(
    make_admin,  # noqa: F811
    manager,
    role,
    allowed,
):
    outing = an_open_outing(manager)
    row = enrol(outing)
    by = make_admin(role)

    if allowed:
        cancellation.cancel_enrolment(row, actor=by, reason=REASON, now=NOW)
        row.refresh_from_db()
        assert row.status == S.CANCELLED
    else:
        with pytest.raises(Http404):
            cancellation.cancel_enrolment(row, actor=by, reason=REASON, now=NOW)
        row.refresh_from_db()
        assert row.status == S.PENDING_PAYMENT


def test_another_participant_or_nobody_cannot_cancel_it(manager):
    outing = an_open_outing(manager)
    row = enrol(outing)
    for actor in (a_member(), a_personal_account(), None):
        with pytest.raises(Http404):
            cancellation.cancel_enrolment(row, actor=actor, reason=REASON, now=NOW)
    row.refresh_from_db()
    assert row.status == S.PENDING_PAYMENT


# --- CA-M02-15: el club cancel·la l'activitat ----------------------------------------------------


def test_ca_m02_15_cancelling_the_activity_cancels_everything_and_proposes_full_refunds(manager):
    """10 inscrits pagats i 2 pendents: 10 propostes del 100 % (45.000 cèntims), 2 càrrecs
    anul·lats, i els 12 i la llista d'espera reben l'avís (RN-M02-13)."""
    outing = an_open_outing(manager, max_places=12, title="Sortida inventada cancel·lada")
    paid_rows = [paid(outing) for _ in range(10)]
    pending = [enrol(outing) for _ in range(2)]
    waiting = enrol(outing)
    assert waiting.status == S.WAITLISTED
    OutgoingEmail.objects.all().delete()

    states.cancel(outing, by=manager, reason=WEATHER, now=NOW)

    outing.refresh_from_db()
    assert outing.status == Activity.Status.CANCELLED
    rows = Enrolment.objects.filter(activity=outing)
    assert rows.count() == 13 and set(rows.values_list("status", flat=True)) == {S.CANCELLED}
    assert all(WEATHER in row.cancelled_reason for row in rows)
    proposals = RefundProposal.objects.filter(enrolment__activity=outing)
    assert proposals.count() == 10
    assert sum(p.amount_cents for p in proposals) == 45_000
    assert {p.status for p in proposals} == {P.PROPOSED}
    assert {p.enrolment_id for p in proposals} == {row.pk for row in paid_rows}
    for row in pending:
        row.refresh_from_db()
        assert row.charge.status == Charge.Status.CANCELLED
    assert Charge.objects.filter(activity=outing, status=Charge.Status.PAID).count() == 10
    sent = mails(notifications.ACTIVITY_CANCELLED)
    assert sent.count() == 13
    assert all(WEATHER in mail.body_text for mail in sent)
    assert sum("devolució" in mail.body_text for mail in sent) == 10
    waiting.refresh_from_db()
    assert waiting.waitlist_position is None
    assert not enrolment.waitlist(outing).exists()


def test_cancelling_an_activity_without_enrolments_still_works(manager):
    outing = an_open_outing(manager)
    states.cancel(outing, by=manager, reason=WEATHER, now=NOW)
    outing.refresh_from_db()
    assert outing.status == Activity.Status.CANCELLED and not RefundProposal.objects.exists()


# --- Propostes de devolució (AC18) ---------------------------------------------------------------


def a_proposal(manager):
    outing = an_open_outing(manager)
    row = paid(outing)
    return cancellation.cancel_enrolment(row, actor=manager, reason=REASON, now=NOW)


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        ("treasurer", True),
        ("courses_manager", False),
        ("president", False),
        ("secretary", False),
        ("board", False),
    ],
)
def test_ac18_only_the_treasurer_rejects_a_refund_proposal(
    make_admin,  # noqa: F811
    manager,
    role,
    allowed,
):
    proposal = a_proposal(manager)
    by = make_admin(role)

    if not allowed:
        with pytest.raises(Http404):
            cancellation.reject_proposal(proposal, by=by, reason=REASON)
        proposal.refresh_from_db()
        assert proposal.status == P.PROPOSED
        return
    with pytest.raises(ValidationError, match="motiu"):
        cancellation.reject_proposal(proposal, by=by, reason="")
    done = cancellation.reject_proposal(proposal, by=by, reason=REASON)
    assert (done.status, done.decided_by, done.decision_reason) == (P.REJECTED, by, REASON)
    assert done.decided_at is not None
    entry = AuditEntry.objects.get(action=cancellation.REJECTED)
    assert entry.actor_account == by and entry.reason == REASON
    with pytest.raises(ValidationError, match="resolta"):
        cancellation.reject_proposal(proposal, by=by, reason=REASON)
    assert proposal.charge.status == Charge.Status.PAID  # rebutjar no toca cap diner


def test_who_sees_the_refund_proposals(make_admin, manager):  # noqa: F811
    assert cancellation.can_see_proposals(manager)  # AC17: les ha originat
    assert cancellation.can_see_proposals(make_admin("treasurer"))
    assert not cancellation.can_see_proposals(make_admin("secretary"))
    assert not cancellation.can_see_proposals(make_admin("instructor"))
    assert not cancellation.can_see_proposals(a_personal_account())


def test_the_database_keeps_one_open_proposal_per_charge_and_a_positive_amount(manager):
    proposal = a_proposal(manager)
    fields = {
        "enrolment": proposal.enrolment,
        "charge": proposal.charge,
        "reason": REASON,
        "status": P.PROPOSED,
    }
    with pytest.raises(IntegrityError), transaction.atomic():
        RefundProposal.objects.create(amount_cents=100, **fields)
    with pytest.raises(IntegrityError), transaction.atomic():
        RefundProposal.objects.filter(pk=proposal.pk).update(amount_cents=0)
    with pytest.raises(IntegrityError), transaction.atomic():
        RefundProposal.objects.filter(pk=proposal.pk).update(status=P.REJECTED)  # sense motiu


# --- RGPD de les inscripcions (L-M02-07) ---------------------------------------------------------


def _anonymise(person):
    Person.objects.filter(pk=person.pk).update(
        status="anonymised", anonymous_ref=f"anon-prova-{person.pk}"
    )
    person.refresh_from_db()
    return person


def test_the_export_has_the_own_enrolments_and_nobody_elses(manager):
    outing = an_open_outing(manager, title="Sortida inventada exportada")
    row = paid(outing)
    enrol(outing)

    data = privacy.export_personal_data(row.person)

    assert [item["activitat"] for item in data["inscripcions"]] == ["Sortida inventada exportada"]
    item = data["inscripcions"][0]
    assert item["estat"] == "Confirmada" and item["preu_centims"] == 4500


def test_l_m02_07_erasing_a_participant_keeps_the_counts_and_frees_live_places(manager):
    past = an_open_outing(manager, max_places=5)
    done_row = paid(past)
    Activity.objects.filter(pk=past.pk).update(status=Activity.Status.DONE)
    future = an_open_outing(manager, max_places=1)
    account = account_of(done_row)
    live = enrol(future, account)
    Enrolment.objects.filter(pk=live.pk).update(requirements_warning="Llicència vigent.")
    waiting = enrol(future)
    person = account.person
    assert any("inscripci" in line for line in privacy.describe(person))
    assert "activities.enrolment" in privacy.audit_targets(person)

    privacy.anonymise(_anonymise(person), by=manager)

    done_row.refresh_from_db()
    live.refresh_from_db()
    waiting.refresh_from_db()
    # La inscripció d'una activitat feta es conserva: el recompte de places no canvia.
    assert done_row.status == S.CONFIRMED and enrolment.occupied(past) == 1
    # La viva es cancel·la i la plaça passa a qui esperava; el càrrec pendent s'anul·la.
    assert live.status == S.CANCELLED and live.requirements_warning == ""
    assert live.charge.status == Charge.Status.CANCELLED
    assert waiting.status == S.OFFERED
    # Els càrrecs i pagaments de la persona no s'esborren (028).
    assert Charge.objects.filter(person=person).count() == 2


# --- Pantalles -----------------------------------------------------------------------------------


def open_now(manager, **fields):
    """Oberta de debò avui: les vistes miren l'hora real."""
    return an_open_outing(
        manager,
        starts_on=datetime.date(2099, 2, 1),
        ends_on=datetime.date(2099, 2, 1),
        registration_closes_at=at(2099, 1, 1, 9),
        **fields,
    )


def page(response):
    return main_of(response.content.decode())


def test_the_participant_cancels_from_the_own_page(manager):
    outing = open_now(manager)
    row = paid(outing)
    account = account_of(row)
    client = client_for(account)
    detail = reverse("activities:my_detail", args=[row.pk])
    url = reverse("activities:my_cancel", args=[row.pk])

    assert url in page(client.get(detail))
    confirm = page(client.get(url))
    assert "proposta de devolució" in confirm and "textarea" not in confirm  # cap motiu escrit
    row.refresh_from_db()
    assert row.status == S.CONFIRMED  # obrir la pàgina no cancel·la res

    response = client.post(url, follow=True)

    row.refresh_from_db()
    assert row.status == S.CANCELLED and RefundProposal.objects.count() == 1
    shown = response.content.decode()
    assert "Inscripció cancel·lada" in shown and "proposta de devolució" in shown
    assert url not in page(client.get(detail))
    # Tornar-hi: ja no es pot, i no passa res més.
    assert client.post(url).status_code == 303
    assert RefundProposal.objects.count() == 1


def test_the_own_cancel_page_is_only_for_the_own_enrolment_before_the_deadline(manager):
    late = an_open_outing(manager)
    row = enrol(late)
    Activity.objects.filter(pk=late.pk).update(registration_closes_at=at(2020, 1, 1, 9))
    client = client_for(account_of(row))

    response = client.post(reverse("activities:my_cancel", args=[row.pk]), follow=True)
    assert "ja no es pot cancel·lar des d&#x27;aquí" in response.content.decode()
    row.refresh_from_db()
    assert row.status == S.PENDING_PAYMENT
    assert "parla amb el club" in page(client.get(reverse("activities:my_detail", args=[row.pk])))

    other = client_for(a_member())
    assert other.get(reverse("activities:my_cancel", args=[row.pk])).status_code == 404
    assert other.post(reverse("activities:my_cancel", args=[row.pk])).status_code == 404


def test_the_club_cancels_an_enrolment_from_the_participants_screen(manager):
    outing = open_now(manager)
    row = paid(outing)
    client = client_for(manager)
    url = reverse("administration:enrolment_cancel", args=[outing.pk, row.pk])

    listing = page(client.get(reverse("administration:activity_participants", args=[outing.pk])))
    assert url in listing
    assert "proposta de devolució" in page(client.get(url))
    response = client.post(url, {"reason": ""})
    assert response.status_code == 200
    response = client.post(url, {"reason": REASON})
    assert response.status_code == 303
    row.refresh_from_db()
    assert (row.status, row.cancelled_reason) == (S.CANCELLED, REASON)
    # Una inscripció que ja no és viva, o d'una altra activitat: «no trobat».
    assert client.get(url).status_code == 404
    other = open_now(manager)
    live = enrol(outing)
    wrong = reverse("administration:enrolment_cancel", args=[other.pk, live.pk])
    assert client.get(wrong).status_code == 404


def test_refund_proposals_are_seen_with_ac17_and_rejected_only_by_the_treasurer(
    make_admin,  # noqa: F811
    manager,
):
    proposal = a_proposal(manager)
    treasurer = make_admin("treasurer")
    listing = reverse("administration:refund_proposals")
    detail = reverse("administration:refund_proposal", args=[proposal.pk])

    for viewer in (manager, treasurer):
        shown = page(client_for(viewer).get(listing))
        assert detail in shown and "45,00" in shown and "Per resoldre" in shown
    assert "Rebutja la proposta" not in page(client_for(manager).get(detail))
    assert client_for(manager).post(detail, {"reason": REASON}).status_code == 404
    for role in ("secretary", "instructor", "board"):
        client = client_for(make_admin(role))
        assert client.get(listing).status_code == 404
        assert client.get(detail).status_code == 404
        assert client.post(detail, {"reason": REASON}).status_code == 404
    proposal.refresh_from_db()
    assert proposal.status == P.PROPOSED

    client = client_for(treasurer)
    shown = page(client.get(detail))
    assert "Rebutja la proposta" in shown and "encara no es pot fer" in shown
    assert client.post(detail, {"reason": ""}).status_code == 200
    assert client.post(detail, {"reason": REASON}).status_code == 303
    proposal.refresh_from_db()
    assert (proposal.status, proposal.decided_by) == (P.REJECTED, treasurer)
    assert "Rebutja la proposta" not in page(client.get(detail))
    assert detail not in page(client.get(listing))  # per defecte, les que queden per resoldre
    assert detail in page(client.get(listing + "?estat=rejected"))


def test_the_cancel_page_of_an_activity_says_what_happens_to_the_enrolments(manager):
    outing = open_now(manager)
    url = reverse("administration:activity_cancel", args=[outing.pk])
    assert "inscripcions vives també es cancel·len" in page(client_for(manager).get(url))
