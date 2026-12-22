"""Els quatre avisos que esperaven la safata (ENC-004b): la renovació de la quota (T-M01-43c), el
darrer recordatori de la campanya de mandats (T-M05a-13e), els avisos de les activitats (T-M02-21)
i les revisions del material (T-M03-14). Cada un arriba només al compte que toca, i el correu
continua com ara. Només dades inventades."""

import datetime
from datetime import date

import pytest

from apps.accounts.models import Account
from apps.activities import cancellation, enrolment, extensions
from apps.activities import notifications as activity_notices
from apps.activities.models import Enrolment
from apps.activities.tests.helpers import BEFORE_DEADLINE, a_member, an_open_outing
from apps.core import notices
from apps.core.models import Notice, OutgoingEmail, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import reviews
from apps.equipment.tests.test_review_notices import TODAY, regulator
from apps.members import fees
from apps.members.tests.test_cards import account_for
from apps.members.tests.test_renewal_073 import full_member
from apps.payments import campaigns
from apps.payments.tests.test_campaign_final_reminder import DAY

# `ready` (autouse): la signatura de mandats encesa i el text legal de la invitació.
from apps.payments.tests.test_campaigns import (  # noqa: F401 (fixtures)
    anna,
    campaign,
    jordi,
    ready,
    treasurer,
)

pytestmark = pytest.mark.django_db


def titles(account):
    return list(notices.for_account(account).values_list("title", flat=True))


# --- T-M01-43c: la renovació de la quota ----------------------------------------------------


def test_renewal_notice_reaches_the_members_personal_account_once():
    member = full_member()
    account = account_for(member)
    assert fees.send_renewal_notices(date(2026, 2, 10)) == 1
    assert fees.send_renewal_notices(date(2026, 2, 11)) == 0  # un sol cop, com el correu
    (notice,) = notices.for_account(account)
    assert notice.title == "La teva quota es renova aviat" and "10/03/2026" in notice.text
    assert notice.url == "/socis/quotes/"
    assert OutgoingEmail.objects.filter(template=fees.RENEWAL_NOTICE_TEMPLATE).count() == 1


def test_renewal_without_a_personal_account_still_sends_the_email():
    full_member()
    assert fees.send_renewal_notices(date(2026, 2, 10)) == 1
    assert not Notice.objects.exists()


def test_a_disabled_account_gets_no_renewal_notice():
    member = full_member()
    account = account_for(member)
    Account.objects.filter(pk=account.pk).update(status=Account.Status.DISABLED)
    assert fees.send_renewal_notices(date(2026, 2, 10)) == 1  # el correu, com ara
    assert not Notice.objects.exists()


# --- T-M05a-13e: el darrer recordatori de la campanya, en fixar la remesa ---------------------


def test_final_campaign_reminder_only_to_who_has_not_chosen(campaign, treasurer, anna, jordi):  # noqa: F811
    campaigns.send_invitations(campaign, by=treasurer)
    from apps.payments import preferences

    preferences.set_preference(jordi, "pay_each_time", by=treasurer)
    anna_account = account_for(anna, "anna.compte@example.org")
    jordi_account = account_for(jordi, "jordi.compte@example.org")
    assert campaigns.send_final_reminders(DAY, by=treasurer) == 1
    (notice,) = notices.for_account(anna_account)
    assert DAY.strftime("%d/%m/%Y") in notice.text and notice.url == "/socis/pagaments/metode/"
    assert titles(jordi_account) == []
    assert campaigns.send_final_reminders(DAY, by=treasurer) == 0  # ja era el darrer
    assert Notice.objects.count() == 1


# --- T-M02-21: els avisos de les activitats ------------------------------------------------


def a_participant(address):
    account = a_member()
    Person.objects.filter(pk=account.person_id).update(contact_email=address)
    account.person.refresh_from_db()
    return account


def test_activity_notices_follow_the_emails_to_the_participants_account(make_admin):  # noqa: F811
    manager = make_admin(Role.Code.COURSES_MANAGER)
    outing = an_open_outing(manager, max_places=12)
    account = a_participant("soci@example.org")
    other = a_participant("altre@example.org")
    row = enrolment.enrol(
        outing, account.person, channel=Enrolment.Channel.ACCOUNT, actor=account,
        now=BEFORE_DEADLINE,
    )  # fmt: skip
    extensions.enrolment_confirmed.send(sender=Enrolment, enrolment=row)
    extensions.enrolment_confirmed.send(sender=Enrolment, enrolment=row)  # repetit: res
    cancellation.cancel_activity(outing, by=manager, reason="Mal temps.", now=BEFORE_DEADLINE)
    assert titles(account) == [
        f"Inscripció cancel·lada: {outing.title}",
        f"Inscripció confirmada: {outing.title}",
        f"Termini per pagar: {outing.title}",
    ]
    assert all(n.url == "/socis/activitats/" for n in notices.for_account(account))
    assert "Mal temps" not in "".join(n.text for n in notices.for_account(account))
    assert titles(other) == []
    assert OutgoingEmail.objects.filter(template=activity_notices.CONFIRMED).count() == 1


# --- T-M03-14: les revisions del material ----------------------------------------------------


def test_review_notice_reaches_every_keeper_once_while_unread(make_admin):  # noqa: F811
    keeper = make_admin(Role.Code.EQUIPMENT_MANAGER)
    keeper.notification_email = "material@example.org"
    keeper.save()
    silent = make_admin(Role.Code.EQUIPMENT_MANAGER)  # sense correu: l'avís a l'app, sí
    board = make_admin(Role.Code.BOARD)  # sense MT11: res
    regulator(keeper, TODAY - datetime.timedelta(days=1))
    assert reviews.send_due_notices(TODAY) == 1  # els correus, com ara
    assert reviews.send_due_notices(TODAY + datetime.timedelta(days=1)) == 1
    assert titles(keeper) == titles(silent) == ["Hi ha material per revisar"]  # un de sol
    assert titles(board) == []
    notices.mark_read(keeper, notices.for_account(keeper).get().pk)
    reviews.send_due_notices(TODAY + datetime.timedelta(days=2))
    assert len(titles(keeper)) == 2 and notices.unread_count(keeper) == 1


def test_no_pieces_to_review_no_notice(make_admin):  # noqa: F811
    keeper = make_admin(Role.Code.EQUIPMENT_MANAGER)
    regulator(keeper, TODAY + datetime.timedelta(days=90))
    reviews.send_due_notices(TODAY)
    assert not Notice.objects.exists()


def test_a_long_title_is_cut_and_never_breaks_the_email(make_admin):  # noqa: F811
    notice = notices.create(make_admin(Role.Code.BOARD), "x" * 300)
    assert len(notice.title) == 200
