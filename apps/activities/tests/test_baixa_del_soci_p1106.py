"""El soci es dona de baixa d'una activitat (R18-10; P-1106; RN-M02-67; VC-73; AC4): cancel·la
sense pagament o fins a `activities.member_cancel_deadline_days` dies abans de l'inici; amb
pagament, només una proposta de devolució per al tresorer; fora de termini, una sol·licitud. Cap
diner es mou. Només dades inventades."""

import datetime
import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import member_cancellation, notifications
from apps.activities.models import Enrolment, RefundProposal
from apps.core import business_settings
from apps.core.models import AuditEntry, Charge, OutgoingEmail, Payment, Role, Setting
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments.models import RefundRequest
from apps.treasury.models import Movement

from .helpers import AFTER_DEADLINE, BEFORE_DEADLINE, a_member, an_open_outing, moment
from .test_cancellation import enrol, fresh, pay, provider  # noqa: F401 (provider: autouse)

pytestmark = pytest.mark.django_db
S = Enrolment.Status
NOW = BEFORE_DEADLINE  # 01/06/2027: 13 dies abans de l'inici (14/06/2027)
REASON = "No puc venir aquell dia (motiu inventat)."
CANCEL, REQUEST = member_cancellation.CANCEL, member_cancellation.REQUEST


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def set_days(admin, days):
    business_settings.change(member_cancellation.DEADLINE_KEY, days, admin, "Prova inventada.")


def money_snapshot():
    return (Payment.objects.count(), Movement.objects.count(), RefundRequest.objects.count())


# --- L'ajust i el permís (VC-73; AJ02-28) -------------------------------------------------------


def test_vc_73_the_setting_starts_at_zero_ranges_from_0_to_90_and_the_administrator_edits_it(
    admin, manager
):
    setting = Setting.objects.get(key=member_cancellation.DEADLINE_KEY)
    assert (setting.module, setting.value_type, setting.min_value, setting.max_value) == (
        "activities", "integer", 0, 90,
    )  # fmt: skip
    assert business_settings.get(member_cancellation.DEADLINE_KEY) == 0
    perm = CATALOG[business_settings.permission_code(member_cancellation.DEADLINE_KEY)]
    assert perm.ref == "AJ02-28" and perm.initial == {Role.Code.ADMINISTRATOR: "all"}
    set_days(admin, 7)
    assert business_settings.get(member_cancellation.DEADLINE_KEY) == 7
    for wrong in (-1, 91):
        with pytest.raises(ValidationError):
            set_days(admin, wrong)
    with pytest.raises(Http404):  # el responsable de cursos hi té «Cons.» a l'apartat, no AJ02-28
        set_days(manager, 5)


# --- Quina via té el soci (RN-M02-67) -----------------------------------------------------------


def test_route_without_payment_any_time_before_the_start(manager):
    row, _ = enrol(an_open_outing(manager), None)
    assert member_cancellation.route(row, NOW) == CANCEL
    assert member_cancellation.route(row, AFTER_DEADLINE) == CANCEL  # 11/06: encara no ha començat
    assert member_cancellation.route(row, moment(2027, 6, 14, 9)) == REQUEST  # ja ha començat
    assert member_cancellation.route(row, moment(2027, 6, 20, 9)) is None  # ja ha acabat


@pytest.mark.parametrize(
    ("days", "now", "expected"),
    [
        (0, NOW, REQUEST),  # per defecte: només sense pagament
        (7, NOW, CANCEL),  # 13 dies abans: dins el termini de 7
        (13, NOW, CANCEL),  # el mateix dia del límit compta
        (14, NOW, REQUEST),  # 13 dies abans: ja fora del termini de 14
        (7, moment(2027, 6, 7, 9), CANCEL),  # 7 dies abans: l'últim dia
        (7, moment(2027, 6, 8, 9), REQUEST),  # 6 dies abans: fora
        (90, moment(2027, 3, 16, 9), CANCEL),  # 90 dies abans: l'últim dia (el màxim de l'ajust)
        (90, moment(2027, 3, 17, 9), REQUEST),  # 89 dies abans: fora
        (90, moment(2027, 6, 14, 9), REQUEST),  # el dia que comença, sempre una sol·licitud
    ],
)
def test_route_with_payment_depends_on_the_deadline_setting(manager, admin, days, now, expected):
    row, account = enrol(an_open_outing(manager), None)
    pay(row, account)
    set_days(admin, days)
    (row,) = fresh(row)
    assert member_cancellation.route(row, now) == expected


def test_route_of_an_ended_enrolment_is_none(manager):
    row, account = enrol(an_open_outing(manager), None)
    member_cancellation.cancel(row, by=account, now=NOW)
    (row,) = fresh(row)
    assert member_cancellation.route(row, NOW) is None


def test_route_of_a_finished_activity_is_none_even_if_the_enrolment_is_still_live(manager):
    """Revisió del lot b: una inscripció viva d'una activitat ja acabada no ofereix cap baixa."""
    row, account = enrol(an_open_outing(manager), None)
    after_the_end = moment(2027, 6, 14, 9) + datetime.timedelta(days=30)
    assert row.status in Enrolment.LIVE and row.activity.ends_on < after_the_end.date()
    assert member_cancellation.route(row, after_the_end) is None
    with pytest.raises(ValidationError):
        member_cancellation.request_leave(row, by=account, reason=REASON, now=after_the_end)
    assert not AuditEntry.objects.filter(action=member_cancellation.REQUESTED).exists()


# --- Cancel·lar ---------------------------------------------------------------------------------


def test_without_payment_it_cancels_frees_the_place_and_the_waitlist_advances(manager):
    outing = an_open_outing(manager, max_places=1)
    row, account = enrol(outing, None)
    waiting, _ = enrol(outing, None)
    assert waiting.status == S.WAITLISTED
    before = money_snapshot()

    assert member_cancellation.cancel(row, by=account, reason=REASON, now=NOW) is None

    row, waiting = fresh(row, waiting)
    assert (row.status, row.cancelled_reason, row.cancelled_by) == (S.CANCELLED, REASON, account)
    assert row.charge.status == Charge.Status.CANCELLED  # el càrrec pendent s'anul·la
    assert waiting.status == S.OFFERED  # la plaça s'ha alliberat i entra la llista d'espera
    assert not RefundProposal.objects.exists() and money_snapshot() == before
    entry = AuditEntry.objects.get(
        action="activities.enrolment.status_changed", new_value="cancelled"
    )
    assert (entry.actor_account_id, entry.reason, entry.target_id) == (
        account.pk,
        REASON,
        str(row.pk),
    )


def test_without_a_reason_a_neutral_one_is_kept(manager):
    row, account = enrol(an_open_outing(manager), None)
    member_cancellation.cancel(row, by=account, now=NOW)
    (row,) = fresh(row)
    assert row.status == S.CANCELLED and row.cancelled_reason == "Cancel·lada pel participant."


def test_with_payment_inside_the_deadline_only_a_proposal_for_the_treasurer_is_created(
    manager, admin
):
    outing = an_open_outing(manager)
    row, account = enrol(outing, None)
    pay(row, account)
    set_days(admin, 7)
    (row,) = fresh(row)
    before = money_snapshot()

    proposal = member_cancellation.cancel(row, by=account, reason=REASON, now=NOW)

    (row,) = fresh(row)
    assert row.status == S.CANCELLED
    assert proposal.status == RefundProposal.Status.PROPOSED and proposal.amount_cents == 4500
    assert proposal.enrolment == row and proposal.refund_id is None  # cap devolució feta
    assert row.charge.status == Charge.Status.PAID  # el càrrec segueix pagat: cap diner no es mou
    assert money_snapshot() == before and RefundProposal.objects.count() == 1


def test_with_payment_and_the_default_zero_it_refuses_and_changes_nothing(manager):
    row, account = enrol(an_open_outing(manager), None)
    pay(row, account)
    before = money_snapshot()
    with pytest.raises(ValidationError, match="sol·licitud de baixa"):
        member_cancellation.cancel(row, by=account, reason=REASON, now=NOW)
    (row,) = fresh(row)
    assert row.status == S.CONFIRMED and not RefundProposal.objects.exists()
    assert money_snapshot() == before


def test_an_activity_that_has_started_cannot_be_cancelled_by_the_member(manager):
    row, account = enrol(an_open_outing(manager), None)
    with pytest.raises(ValidationError):
        member_cancellation.cancel(row, by=account, now=moment(2027, 6, 14, 9))
    (row,) = fresh(row)
    assert row.status == S.PENDING_PAYMENT


def test_with_the_registration_closed_the_place_is_freed_but_nobody_is_offered_it(manager):
    """Decisió 103: amb les inscripcions tancades no s'ofereix cap plaça; la llista espera."""
    outing = an_open_outing(manager, max_places=1)
    row, account = enrol(outing, None)
    waiting, _ = enrol(outing, None)
    member_cancellation.cancel(row, by=account, now=AFTER_DEADLINE)
    row, waiting = fresh(row, waiting)
    assert row.status == S.CANCELLED and waiting.status == S.WAITLISTED


def test_only_the_holder_with_a_personal_account_and_never_a_guest(manager, make_admin):  # noqa: F811
    row, account = enrol(an_open_outing(manager), None)
    for other in (a_member("Una altra"), make_admin(Role.Code.COURSES_MANAGER), manager):
        with pytest.raises(Http404):
            member_cancellation.cancel(row, by=other, now=NOW)
        with pytest.raises(Http404):
            member_cancellation.request_leave(row, by=other, reason=REASON, now=NOW)
    Enrolment.objects.filter(pk=row.pk).update(channel=Enrolment.Channel.GUEST)
    (row,) = fresh(row)
    with pytest.raises(Http404):
        member_cancellation.cancel(row, by=account, now=NOW)
    (row,) = fresh(row)
    assert row.status == S.PENDING_PAYMENT


# --- Demanar la baixa ---------------------------------------------------------------------------


def test_a_request_is_logged_and_mailed_to_who_can_answer_it(manager, admin):
    manager.notification_email = "responsable@example.org"
    manager.save()
    row, account = enrol(an_open_outing(manager), None)
    pay(row, account)  # amb pagament i el 0 per defecte: toca sol·licitud
    (row,) = fresh(row)
    before = money_snapshot()

    member_cancellation.request_leave(row, by=account, reason=f" {REASON} ", now=NOW)

    (entry,) = AuditEntry.objects.filter(action=member_cancellation.REQUESTED)
    assert entry.reason == REASON and entry.actor_account_id == account.pk
    assert entry.target_id == str(row.leave_requests.get().pk) and entry.details["paid"] is True
    (mail,) = OutgoingEmail.objects.filter(template=notifications.LEAVE_REQUEST)
    assert mail.to_address == "responsable@example.org"
    assert row.activity.title in mail.body_text and REASON not in mail.body_text  # ENC-076
    assert "proposta de devolució" in mail.body_text
    assert Enrolment.objects.get(pk=row.pk).status == S.CONFIRMED  # res no canvia
    assert not RefundProposal.objects.exists() and money_snapshot() == before


def test_a_request_needs_a_reason_and_only_once_and_only_when_it_cannot_cancel(manager):
    manager.notification_email = "responsable@example.org"
    manager.save()
    row, account = enrol(an_open_outing(manager), None)
    with pytest.raises(ValidationError, match="cancel·lar la inscripció directament"):
        member_cancellation.request_leave(row, by=account, reason=REASON, now=NOW)  # encara pot
    started = moment(2027, 6, 14, 9)
    for reason in ("", "   ", "x" * 501):
        with pytest.raises(ValidationError):
            member_cancellation.request_leave(row, by=account, reason=reason, now=started)
    member_cancellation.request_leave(row, by=account, reason=REASON, now=started)
    with pytest.raises(ValidationError, match="Ja has enviat"):
        member_cancellation.request_leave(row, by=account, reason=REASON, now=started)
    assert AuditEntry.objects.filter(action=member_cancellation.REQUESTED).count() == 1


def test_a_request_with_nobody_to_notify_still_waits_on_the_screen(manager):
    """ENC-076: la sol·licitud queda a la pantalla del club encara que ningú no tingui correu."""
    row, account = enrol(an_open_outing(manager), None)
    member_cancellation.request_leave(row, by=account, reason=REASON, now=moment(2027, 6, 14, 9))
    (entry,) = AuditEntry.objects.filter(action=member_cancellation.REQUESTED)
    assert entry.details["notified"] == 0
    assert not OutgoingEmail.objects.filter(template=notifications.LEAVE_REQUEST).exists()
    assert row.leave_requests.get().status == "pending"


# --- Les pantalles ------------------------------------------------------------------------------


def cancel_url(row):
    return reverse("activities:enrolment_cancel", args=[row.pk])


def page(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return html.unescape(response.content.decode())


def test_my_activities_offers_cancel_or_request_and_never_to_a_guest(login_as, manager):
    row, account = enrol(an_open_outing(manager), None)
    client = login_as(account, AREA_PERSONAL)
    mine = reverse("activities:mine")
    assert "Cancel·la la inscripció" in page(client, mine) and cancel_url(row) in page(client, mine)
    Enrolment.objects.filter(pk=row.pk).update(channel=Enrolment.Channel.GUEST)
    assert cancel_url(row) not in page(client, mine)
    assert client.get(cancel_url(row)).status_code == 404


def test_the_screen_says_what_will_happen_and_cancelling_goes_back_to_the_list(login_as, manager):
    row, account = enrol(an_open_outing(manager), None)
    client = login_as(account, AREA_PERSONAL)
    text = page(client, cancel_url(row))
    assert "No has pagat res: no hi ha cap devolució." in text and "dades de salut" in text
    response = client.post(cancel_url(row), {"motiu": REASON})
    assert response.status_code == 303 and response["Location"] == reverse("activities:mine")
    (row,) = fresh(row)
    assert row.status == S.CANCELLED and row.cancelled_reason == REASON
    assert "Inscripció cancel·lada." in page(client, reverse("activities:mine"))
    assert client.get(cancel_url(row)).status_code == 303  # ja no és viva: torna a la llista


def test_a_paid_enrolment_says_the_refund_is_only_a_proposal(login_as, manager, admin):
    row, account = enrol(an_open_outing(manager), None)
    pay(row, account)
    set_days(admin, 90)
    client = login_as(account, AREA_PERSONAL)
    text = page(client, cancel_url(row))
    assert "Ja has pagat 45,00\xa0€" in text and "La devolució no és automàtica" in text
    client.post(cancel_url(row), {"motiu": REASON})
    (proposal,) = RefundProposal.objects.all()
    assert proposal.status == RefundProposal.Status.PROPOSED


def test_out_of_term_the_screen_is_a_request_that_needs_a_reason(login_as, manager):
    manager.notification_email = "responsable@example.org"
    manager.save()
    row, account = enrol(an_open_outing(manager), None)
    pay(row, account)  # pagada i amb l'ajust a 0: només una sol·licitud
    client = login_as(account, AREA_PERSONAL)
    mine = reverse("activities:mine")
    assert "Demana la baixa" in page(client, mine)
    text = page(client, cancel_url(row))
    assert "Envia la sol·licitud de baixa" in text and "No és una cancel·lació" in text
    # ENC-045: qui la respon surt de la matriu (AC31); el text no ha de dir cap rol.
    assert "Envia una sol·licitud al club" in text and "secretaria" not in text.lower()
    empty = client.post(cancel_url(row), {"motiu": ""})
    assert empty.status_code == 200
    assert "Cal explicar el motiu" in html.unescape(empty.content.decode())
    response = client.post(cancel_url(row), {"motiu": REASON})
    assert response.status_code == 303
    (row,) = fresh(row)
    assert row.status == S.CONFIRMED  # no és una cancel·lació
    assert AuditEntry.objects.filter(action=member_cancellation.REQUESTED).count() == 1
    after = page(client, mine)
    assert "Sol·licitud enviada: el club te'n respondrà." in after
    assert "Sol·licitud enviada" in after and "Sol·licitud de baixa enviada" in after
    assert cancel_url(row) not in after  # ja no es pot tornar a demanar
    again = client.post(cancel_url(row), {"motiu": REASON})
    assert again.status_code == 200 and "Ja has enviat" in html.unescape(again.content.decode())


def test_another_member_gets_not_found(login_as, manager):
    row, _account = enrol(an_open_outing(manager), None)
    client = login_as(a_member("Una altra"), AREA_PERSONAL)
    assert client.get(cancel_url(row)).status_code == 404
    assert client.post(cancel_url(row), {"motiu": REASON}).status_code == 404
    (row,) = fresh(row)
    assert row.status == S.PENDING_PAYMENT


def test_nothing_happens_if_the_paid_amount_changed_while_reading(login_as, manager):
    """ENC-169 (criteri 2): es confirma amb el que s'ha ensenyat; si ha canviat, s'avisa."""
    row, account = enrol(an_open_outing(manager, price_member_cents=4500), None)
    client = login_as(account, AREA_PERSONAL)
    assert 'name="pagat" value="0"' in page(client, cancel_url(row))
    pay(row, account)  # entra un pagament amb la finestra oberta
    data = {"motiu": "No hi puc anar (inventat)", "pagat": "0"}
    response = client.post(cancel_url(row), data)
    assert "ha canviat mentre ho miraves" in html.unescape(response.content.decode())
    assert fresh(row)[0].status != Enrolment.Status.CANCELLED and not row.leave_requests.exists()
    for odd in ("", "abc", "45,00"):  # el que no és l'import exacte, avís i cap error
        odd_response = client.post(cancel_url(row), {**data, "pagat": odd})
        assert "ha canviat mentre ho miraves" in html.unescape(odd_response.content.decode())
    assert client.post(cancel_url(row), {**data, "pagat": "4500"}).status_code == 303
    # Pagada i amb l'ajust a 0 dies: el que surt és una sol·licitud, no una cancel·lació.
    assert row.leave_requests.count() == 1 and fresh(row)[0].status == S.CONFIRMED


def test_the_service_compares_the_seen_amount_with_the_locked_charges(admin, manager):
    """ENC-169 (criteri 2): el servei no es refia del que duu carregat qui el crida."""
    row, account = enrol(an_open_outing(manager, price_member_cents=4500), None)
    set_days(admin, 90)
    stale = Enrolment.objects.select_related("charge", "activity").get(pk=row.pk)
    pay(row, account)
    assert member_cancellation.paid_cents(stale) == 0  # carregada abans del pagament
    with pytest.raises(ValidationError, match="ha canviat mentre ho miraves"):
        member_cancellation.cancel(stale, by=account, seen="0", now=NOW)
    assert fresh(row)[0].status == S.CONFIRMED and not RefundProposal.objects.exists()
    member_cancellation.cancel(stale, by=account, seen="4500", now=NOW)
    assert fresh(row)[0].status == S.CANCELLED and RefundProposal.objects.count() == 1
