# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""MAN-91 (ENC-184): «Per fer ara» dels responsables de material i de comunicació i d'Història. Cada
xifra és el nombre de files de la pantalla on porta, ja filtrada, i només del que el
compte pot veure. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts import work_queue
from apps.accounts.security import AREA_ADMIN
from apps.accounts.tests.test_cua_per_perfil_man91 import at, rows_at
from apps.accounts.tests.test_work_queue import home, queue
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_member
from apps.activities.tests.test_attendance import a_session, enrolled, opened
from apps.core.models import Role, RolePermission, Setting
from apps.core.permission_catalog import SCOPE_OWN_PAGES
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments
from apps.equipment.models import EquipmentItem, EquipmentNeed
from apps.equipment.tests.test_assignments import (  # noqa: F401 (fixtures)
    jacket,
    keeper,
    kind,
    manager,
    outing,
)
from apps.equipment.tests.test_comptadors_enc029 import lend
from apps.equipment.tests.test_review_views import tank
from apps.website import news, newsletter, pages, schedule
from apps.website.models import PageEditor, ScheduledAction

pytestmark = pytest.mark.django_db
R = Role.Code
TEXT = [{"kind": "text", "title": "Benvinguts", "body": "Text inventat."}]


@pytest.fixture
def editor(make_admin):
    """El responsable de comunicació, amb el butlletí i la revisió de pàgines encesos."""
    Setting.objects.filter(key__in=(newsletter.ENABLED, pages.REVIEW_FLOW)).update(
        initial_value=True
    )
    return make_admin(R.COMMUNICATIONS_MANAGER)


# --- Un cas per font, amb el que no hi ha de comptar ----------------------------------------------


def dates(manager, keeper, _editor):
    for days in (-3, 0, 5, 300):  # una de vençuda, dues a punt i una de lluny
        tank(keeper, days)


def unreturned(manager, keeper, _editor):
    lend(outing(manager), keeper, "Ada", 30)
    lend(outing(manager), keeper, "Cir", 1)


def to_prepare(manager, keeper, _editor):
    """Compta una sola activitat, encara que hi falti material de dues persones."""

    def going(days, first="Ada", status=Enrolment.Status.CONFIRMED, activity=None, **fields):
        activity = activity or at(opened(outing(manager), Activity.Status.OPEN), days)
        row = enrolled(activity, first, status)
        need = {"equipment_type": kind("Jaquet"), "brings_own": False, **fields}
        EquipmentNeed.objects.create(enrolment=row, **need)
        return row

    going(3, "Bru", activity=going(3).activity)
    going(15)  # més enllà dels 14 dies de VC-99
    going(-5)  # ja s'ha acabat
    going(3, status=Enrolment.Status.WAITLISTED)
    going(3, brings_own=True)
    going(3, enough=True)
    assignments.assign_club(going(3), jacket(keeper), by=keeper)


def in_review(manager, keeper, _editor):
    sent, _here = jacket(keeper), jacket(keeper)
    EquipmentItem.objects.filter(pk=sent.pk).update(status="in_review")


def a_page(editor, slug, *, published=False):
    page = pages.save_page(None, actor=editor, slug=slug, title="Pàgina inventada")[0]
    pages.save_draft(page, TEXT, editor)
    if published:
        pages.request_review(page, editor)
        pages.publish_draft(page, editor)
    return page


def page_drafts(_manager, _keeper, editor):
    a_page(editor, "esborrany-inventat")
    a_page(editor, "publicada-inventada", published=True)
    changed = a_page(editor, "amb-canvis-inventada", published=True)
    pages.save_draft(changed, [*TEXT, *TEXT], editor)
    retired = a_page(editor, "retirada-inventada", published=True)
    pages.retire_page(retired, editor)
    pages.save_draft(retired, [*TEXT, *TEXT], editor)


def pages_to_review(_manager, _keeper, editor):
    a_page(editor, "sense-enviar-inventada")
    pages.request_review(a_page(editor, "enviada-inventada"), editor)


def scheduled(_manager, _keeper, editor):
    later = timezone.now() + datetime.timedelta(days=2)
    for slug in ("programada-inventada", "anullada-inventada"):
        page = a_page(editor, slug)
        pages.request_review(page, editor)
        action = schedule.schedule(page, ScheduledAction.Action.PUBLISH, later, editor)
    ScheduledAction.objects.filter(pk=action.pk).update(status="cancelled")


def news_drafts(_manager, _keeper, editor):
    day = timezone.localdate()
    for slug in ("primera-inventada", "segona-inventada"):
        item = news.save_news(
            None, actor=editor, title=slug, slug=slug, date=day, body="Text inventat."
        )
    news.publish(item, actor=editor)


def newsletter_drafts(_manager, _keeper, editor):
    for subject in ("Primer", "Segon"):
        letter = newsletter.save_draft(actor=editor, subject=subject, body="Text inventat.")
    type(letter).objects.filter(pk=letter.pk).update(status="sent", sent_at=timezone.now())


CASES = {
    "overdue": (dates, 1),
    "due_soon": (dates, 2),
    "unreturned": (unreturned, 1),
    "to_prepare": (to_prepare, 1),
    "in_review": (in_review, 1),
    "page_drafts": (page_drafts, 2),
    "pages_to_review": (pages_to_review, 1),
    "scheduled": (scheduled, 1),
    "news_drafts": (news_drafts, 1),
    "newsletter_drafts": (newsletter_drafts, 1),
}


@pytest.mark.parametrize("key", CASES)
def test_the_number_is_the_rows_of_the_list_it_opens(key, login_as, manager, keeper, editor):
    build, expected = CASES[key]
    account = keeper if key in work_queue.PROFILES[R.EQUIPMENT_MANAGER] else editor
    source, client = work_queue.sources()[key], login_as(account, AREA_ADMIN)
    url, before = reverse(source.route) + source.anchor, source.count(account)
    assert before == rows_at(client, url)
    build(manager, keeper, editor)
    assert source.count(account) == rows_at(client, url) == before + expected
    shown = {address: number for number, address in queue(account).values()}
    assert shown[url] == before + expected


@pytest.mark.parametrize("key", ["unreturned", "to_prepare"])
def test_the_queries_do_not_grow_with_the_activities(key, manager, keeper):
    build, count = CASES[key][0], work_queue.sources()[key].count
    build(manager, keeper, None)
    found = []
    for _again in range(2):
        with CaptureQueriesContext(connection) as queries:
            number = count(keeper)
        found.append((number, len(queries)))
        build(manager, keeper, None)
    (few, before), (more, after) = found
    assert (more, after) == (2 * few, before)


def test_a_scheduled_page_is_only_one_line(login_as, editor):
    """Una pàgina amb la publicació programada ja no és «per publicar»: surt a «programades»."""
    sources, client = work_queue.sources(), login_as(editor, AREA_ADMIN)
    before = {key: sources[key].count(editor) for key in ("page_drafts", "scheduled")}
    scheduled(None, None, editor)  # una de programada i una amb la programació anul·lada
    for key in before:
        url = reverse(sources[key].route) + sources[key].anchor
        assert sources[key].count(editor) == rows_at(client, url) == before[key] + 1, key


def test_every_new_line_has_its_case():
    profiles = (R.EQUIPMENT_MANAGER, R.COMMUNICATIONS_MANAGER, R.HISTORY_DEPARTMENT)
    mine = {key for role in profiles for key in work_queue.PROFILES[role]}
    assert mine - set(CASES) == {"contact"}  # una font d'abans


@pytest.mark.parametrize("key", CASES)
def test_without_the_permission_the_number_is_zero(key, manager, keeper, editor, make_admin):
    CASES[key][0](manager, keeper, editor)
    for account in (a_member("Pau"), make_admin()):  # cap rol
        assert work_queue.sources()[key].count(account) == 0


def test_a_reinforcement_does_not_cover_what_the_outing_needs(manager, keeper):
    """El material d'una classe de reforç no és el de l'activitat (RN-M03-19)."""
    from apps.activities.models import ReinforcementRequest, Session

    row = enrolled(at(opened(outing(manager), Activity.Status.OPEN), 3))
    EquipmentNeed.objects.create(enrolment=row, equipment_type=kind("Jaquet"), brings_own=False)
    given = assignments.assign_club(row, jacket(keeper), by=keeper)
    assert work_queue.sources()["to_prepare"].count(keeper) == 0
    extra = a_session(manager, row.activity, row.activity.starts_on)
    request = ReinforcementRequest.objects.create(
        enrolment=row, proposed_by=manager, classes=1, status="confirmed", reason="Inventat.",
        decided_by=manager, decided_at=timezone.now(),
    )  # fmt: skip
    Session.objects.filter(pk=extra.pk).update(reinforcement_for=row, reinforcement_request=request)
    type(given).objects.filter(pk=given.pk).update(session=extra)
    assert work_queue.sources()["to_prepare"].count(keeper) == 1


def test_history_only_counts_its_pages(login_as, editor, make_admin):
    """El rol no té cap pàgina d'inici; amb WP1a «per pàgina», només les assignades."""
    history = make_admin(R.HISTORY_DEPARTMENT)
    mine, _other = a_page(editor, "historia-inventada"), a_page(editor, "altra-inventada")
    assert "Res pendent ara." in home(history)
    RolePermission.objects.create(
        role=Role.objects.get(code=R.HISTORY_DEPARTMENT),
        permission_code=pages.PERMISSION,
        scope=SCOPE_OWN_PAGES,
    )
    assert not queue(history)
    PageEditor.objects.create(page=mine, account=history)
    source = work_queue.sources()["page_drafts"]
    client, url = login_as(history, AREA_ADMIN), reverse(source.route) + source.anchor
    assert queue(history)["pàgina per publicar"][0] == 1
    assert rows_at(client, url) == 1


def test_contact_only_with_its_permission(editor, login_as):
    """Veure els missatges (WP5) no és del rol d'inici: la línia hi surt si algú l'hi dona."""
    from apps.accounts.tests.test_work_queue import a_message

    answered = a_message()
    type(answered).objects.update(status="answered")
    a_message().reason.roles.add(Role.objects.get(code=R.COMMUNICATIONS_MANAGER))
    assert "missatge de contacte nou" not in queue(editor)
    RolePermission.objects.create(
        role=Role.objects.get(code=R.COMMUNICATIONS_MANAGER),
        permission_code="website.contact",
        scope="all",
    )
    assert queue(editor)["missatge de contacte nou"][0] == 1
    source = work_queue.sources()["contact"]
    assert rows_at(login_as(editor, AREA_ADMIN), reverse(source.route) + source.anchor) == 1
