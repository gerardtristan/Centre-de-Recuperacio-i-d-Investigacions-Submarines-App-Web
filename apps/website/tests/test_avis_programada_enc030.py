"""ENC-030 (d) (MAN-34; RN-M07-17): si una publicació o una retirada programada no es pot fer, qui
la va programar en rep un avís a la safata, amb el motiu. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN
from apps.core import club_calendar, notices
from apps.core.models import Notice, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import pages, schedule
from apps.website.models import ScheduledAction
from apps.website.tests.test_versions_22 import H1, H2

pytestmark = pytest.mark.django_db
S = ScheduledAction.Status
A = ScheduledAction.Action
SOON = datetime.timedelta(minutes=10)


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def page(admin):
    return pages.save_page(None, actor=admin, slug="avis-inventat", title="Agenda inventada")[0]


def a_stale_publication(page, by):
    """Programada, i amb l'esborrany canviat després: no es pot publicar."""
    pages.save_draft(page, [H1], by)
    item = schedule.schedule(page, A.PUBLISH, timezone.now() + SOON, by)
    pages.save_draft(page, [H1, H2], by)
    return item


def run():
    return schedule.run_due(timezone.now() + 2 * SOON)


def test_who_scheduled_it_is_told_why_and_only_once(page, admin, make_admin):  # noqa: F811
    other = make_admin(Role.Code.ADMINISTRATOR)
    item = a_stale_publication(page, admin)
    run()
    run()
    notice = Notice.objects.get()
    assert notice.account == admin and not notices.for_account(other).exists()
    assert notice.title == "No s'ha pogut publicar «Agenda inventada»"
    item.refresh_from_db()
    when = timezone.localtime(item.run_at)
    assert f"{when:%d/%m/%Y %H:%M}" in notice.text
    assert "L'esborrany ha canviat després de programar-ho" in notice.text
    assert notice.url == reverse("administration:website_page_versions", args=[page.pk])


def test_a_retirement_that_fails_says_retire(page, admin):
    schedule.schedule(page, A.RETIRE, timezone.now() + SOON, admin)  # no és publicada
    run()
    notice = Notice.objects.get()
    assert notice.title == "No s'ha pogut retirar «Agenda inventada»"
    assert "Només es pot retirar una pàgina publicada." in notice.text


def test_one_that_works_or_is_cancelled_gives_no_notice(page, admin):
    pages.save_draft(page, [H1], admin)
    schedule.schedule(page, A.PUBLISH, timezone.now() + SOON, admin)
    cancelled = schedule.schedule(page, A.RETIRE, timezone.now() + SOON, admin)
    schedule.cancel(cancelled, admin)
    assert run() == 1 and not Notice.objects.exists()


def test_without_the_permission_any_more_the_notice_has_no_link(page, admin, monkeypatch):
    pages.save_draft(page, [H1], admin)
    item = schedule.schedule(page, A.PUBLISH, timezone.now() + SOON, admin)
    monkeypatch.setattr(pages, "allowed", lambda *args: False)
    run()
    item.refresh_from_db()
    notice = Notice.objects.get()
    assert item.status == S.FAILED and "Ja no té permís." in notice.text and notice.url == ""


def test_a_disabled_account_gets_nothing_and_the_queue_goes_on(page, admin):
    item = a_stale_publication(page, admin)
    Account.objects.filter(pk=admin.pk).update(status=Account.Status.DISABLED)
    run()
    item.refresh_from_db()
    assert item.status == S.FAILED and not Notice.objects.exists()


def test_a_notice_that_breaks_does_not_lose_the_result(page, admin, monkeypatch, caplog):
    item = a_stale_publication(page, admin)

    def boom(*args, **kwargs):
        raise RuntimeError("safata trencada")

    monkeypatch.setattr(notices, "create", boom)
    run()
    item.refresh_from_db()
    assert item.status == S.FAILED and item.error and "safata trencada" in caplog.text


def test_scheduling_shows_the_club_calendar_and_warns(page, admin, login_as):  # ENC-170
    pages.save_draft(page, [H1], admin)
    client, url = (
        login_as(admin, AREA_ADMIN),
        reverse("administration:website_page_versions", args=[page.pk]),
    )
    day = timezone.localdate() + datetime.timedelta(days=5)
    club_calendar.add([(day, "Festa inventada")], kind="holiday", by=admin)
    assert 'data-calendari="id_run_at"' in client.get(url).content.decode()
    data = {"action": A.PUBLISH, "run_at": f"{day}T00:00", "run_at_sense_hora": "1"}
    client.post(reverse("administration:website_page_schedule", args=[page.pk]), data)
    told = client.get(url).content.decode()
    assert ScheduledAction.objects.get().status == S.PENDING
    assert "Festa inventada" in told and "queda a les 00:00" in told
