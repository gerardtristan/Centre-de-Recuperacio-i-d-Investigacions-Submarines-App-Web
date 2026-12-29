"""ENC-142 (a) (decisió 134; RN-M02-70): un tipus d'activitat diu què demana amb les seves
característiques, i tot el que ja hi havia desat o enllaçat amb `outing` continua valent. Només
dades inventades."""

import datetime
import json
import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import (
    catalogue,
    duplicate,
    enrolment,
    guests,
    ics,
    notifications,
    public,
    reports,
    requirements,
    services,
    states,
    stats,
    traits,
)
from apps.activities.apps import CANCELLATION_TEXT
from apps.activities.models import Activity, CertificationLevel, Enrolment, OutingType, Place
from apps.core import business_settings
from apps.core.models import AuditEntry, Charge, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, typical
from apps.equipment.costs import standard_material_cost
from apps.equipment.models import EquipmentType
from apps.website import blocks, editor_forms
from conftest import CommittedDataTestCase, run_together

from .helpers import (
    BEFORE_DEADLINE,
    ENDS,
    STARTS,
    TODAY,
    a_member,
    a_place,
    an_open_course,
    an_open_outing,
    an_outing,
    general,
    opened,
    outing_data,
    outing_type,
)
from .test_enrolment import _committed_manager

pytestmark = pytest.mark.django_db
NOTHING = dict.fromkeys(("is_diving", "has_enrolment", "has_price", "on_web"), False)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


def a_type(by, name="Reunió (inventada)", **values):
    return catalogue.create_outing_type(by=by, name=name, default_department=general(), **values)


def a_meeting(by, **fields):
    """Una activitat d'un tipus sense cap característica; `fields` hi pot tornar les que calgui."""
    names = {name: fields.pop(name) for name in list(fields) if name in NOTHING}
    kind = a_type(by, f"Tipus inventat {OutingType.objects.count()}", **NOTHING | names)
    data = {"place": None, "place_text": "Local del club", "max_places": 0, **fields}
    return an_outing(by, outing_type=kind, **data)


def enrol(activity, account):
    return enrolment.enrol(
        activity, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
    )


# --- Els tipus d'ara i els cursos fan el mateix que feien ----------------------------------------


def test_the_types_there_were_keep_doing_the_same(manager):
    rows = OutingType.objects.values_list("name", *NOTHING, "is_environmental")
    assert {name: set(new) for name, *new, _env in rows} == {
        name: {True} for name in ("Immersió", "Medi ambient", "Sèniors", "Jornada oberta")
    }
    assert [name for name, *_new, env in rows if env] == ["Medi ambient"]
    course, outing = an_open_course(manager), an_outing(manager)
    for activity, environmental in ((course, False), (outing, False)):
        assert {name: traits.has(activity, name) for name in traits.NAMES} == (
            dict.fromkeys(traits.NAMES, True) | {"is_environmental": environmental}
        )


def test_a_query_and_an_activity_give_the_same_answer(manager):
    a_meeting(manager)
    a_meeting(manager, has_enrolment=True, max_places=5)
    an_open_course(manager)
    an_outing(manager)
    for name in traits.NAMES:
        one_by_one = {a.pk for a in Activity.objects.all() if traits.has(a, name)}
        found = Activity.objects.filter(traits.having(name)).values_list("pk", flat=True)
        assert sorted(found) == sorted(one_by_one), name


# --- Criteri 2: una reunió no demana lloc de busseig, nivell ni material -------------------------


def test_a_meeting_needs_only_a_written_place(manager):
    meeting = a_meeting(manager)
    assert (meeting.place, meeting.place_name) == (None, "Local del club")
    assert (meeting.max_places, meeting.price_member_cents) == (0, 0)
    assert meeting.standard_price_member_cents is None
    assert states.publish(meeting, by=manager, now=BEFORE_DEADLINE).status == Activity.Status.OPEN
    assert "LOCATION:Local del club" in ics.build(meeting)


@pytest.mark.parametrize("wrong", ["place", "min_level", "text", "price", "places"])
def test_what_a_type_does_not_have_is_refused(manager, wrong):
    level = CertificationLevel.objects.create(name="Nivell inventat", rank=77)
    place = a_place(manager)
    fields = {
        "place": {"place": place},
        "min_level": {"min_level": level},
        "text": {"place_text": "  "},
        "price": {"price_member_cents": 100},
        "places": {"has_enrolment": True, "max_places": 0},
    }[wrong]
    with pytest.raises(ValidationError):
        a_meeting(manager, **fields)
    with pytest.raises(ValidationError):  # i al revés: de busseig, cal un lloc del catàleg
        an_outing(manager, place=None, place_text="Una platja")
    with pytest.raises(ValidationError):
        an_outing(manager, max_places=0)
    # En editar, les mateixes regles.
    meeting = a_meeting(manager)
    changes = {k: v for k, v in fields.items() if k != "has_enrolment"}
    if wrong != "places":
        with pytest.raises(ValidationError):
            services.update_activity(meeting, by=manager, **changes)


def test_a_draft_can_change_to_a_type_that_asks_for_other_things(manager):
    meeting, place = a_meeting(manager), a_place(manager)
    with pytest.raises(ValidationError):  # falta el lloc del catàleg
        services.update_activity(meeting, by=manager, outing_type=outing_type(), max_places=5)
    services.update_activity(
        meeting, by=manager, outing_type=outing_type(), max_places=5, place=place, place_text="",
        price_member_cents=4500, price_non_member_cents=6000, today=TODAY,
    )  # fmt: skip
    meeting.refresh_from_db()
    assert (meeting.place, meeting.standard_price_member_cents) == (place, 4500)
    services.update_activity(
        meeting, by=manager, outing_type=a_type(manager, **NOTHING), place=None,
        place_text="Sala gran", price_member_cents=0, price_non_member_cents=0,
    )  # fmt: skip
    meeting.refresh_from_db()
    assert (meeting.place_name, meeting.standard_price_member_cents) == ("Sala gran", None)


def test_the_database_asks_for_some_place_once_published(manager):
    meeting = a_meeting(manager)
    states.publish(meeting, by=manager, now=BEFORE_DEADLINE)
    with pytest.raises(IntegrityError), transaction.atomic():
        Activity.objects.filter(pk=meeting.pk).update(place_text="")


def test_without_diving_there_is_no_material_nor_level(manager, admin):
    kind = EquipmentType.objects.get(name="Jaquet")
    meeting = a_meeting(manager, has_enrolment=True, max_places=5)
    for change in (
        lambda: typical.set_template_line(kind, 1, by=admin, outing_type=meeting.outing_type),
        lambda: typical.set_activity_lines(meeting, {kind: 1}, by=admin),
    ):
        with pytest.raises(ValidationError, match="no és de busseig"):
            change()
    assert typical.lines_for(meeting) == [] and standard_material_cost(meeting) == 0
    row = enrol(opened(manager, meeting), a_member())
    with pytest.raises(ValidationError, match="no és de busseig"):
        assignments._confirmed(row, admin, None)
    # El nivell que li va quedar d'abans de canviar el tipus tampoc no es demana.
    level = CertificationLevel.objects.create(name="Nivell inventat", rank=77)
    Activity.objects.filter(pk=meeting.pk).update(min_level=level)
    meeting.refresh_from_db()
    assert requirements.check(meeting, row.person).checks == ()


# --- Sense inscripció, sense preu i sense web ----------------------------------------------------


def test_nobody_enrols_in_a_type_without_enrolment(manager, admin, login_as):
    meeting = opened(manager, a_meeting(manager, on_web=True, open_to_non_members=True))
    with pytest.raises(enrolment.ActivityNotOpen):
        enrol(meeting, a_member())
    with pytest.raises(enrolment.ActivityNotOpen):
        guests.enrol_existing(meeting, a_member().person.pk, by=admin)
    assert not Enrolment.objects.exists()
    today = STARTS - datetime.timedelta(days=10)
    shown = public.get_activity(meeting.pk, today=today)
    assert (shown.registration_open, shown.free_places, shown.place) == (False, 0, "Local del club")
    # Ni als informes ni a les xifres d'ocupació.
    assert reports.occupancy(viewer=manager) == []
    assert not stats.with_free_places(today).exists()
    assert not stats.low_occupancy(100, today).exists()
    Activity.objects.filter(pk=meeting.pk).update(max_places=50)
    assert stats.stats(STARTS, ENDS).places == 0
    page = login_as(manager, AREA_ADMIN).get(reverse("administration:attendance_sessions"))
    assert meeting.title not in page.content.decode()


def test_without_a_price_it_is_free(manager):
    talk = opened(manager, a_meeting(manager, has_enrolment=True, max_places=5))
    Activity.objects.filter(pk=talk.pk).update(price_member_cents=900)  # un preu d'abans
    row = enrol(talk, a_member())
    assert (row.status, row.price_cents, row.charge) == (Enrolment.Status.CONFIRMED, 0, None)
    assert not Charge.objects.exists()


def test_what_is_not_for_the_web_is_never_public(manager):
    hidden = opened(manager, a_meeting(manager))
    seen = opened(manager, a_meeting(manager, on_web=True))
    before, after = STARTS - datetime.timedelta(days=1), ENDS + datetime.timedelta(days=1)
    assert [a.pk for a in public.public_list(today=before)] == [seen.pk]
    assert [a.pk for a in public.public_past_list(today=after)] == [seen.pk]
    with pytest.raises(public.NotFound):
        public.get_activity(hidden.pk, today=before)


# --- Criteri 3: les característiques d'un tipus que ja es fa servir ------------------------------


@pytest.mark.parametrize("name", traits.NAMES)
def test_ca3_a_type_with_enrolments_does_not_change(manager, name):
    outing = an_open_outing(manager)
    enrol(outing, a_member())
    kind = outing.outing_type
    with pytest.raises(ValidationError, match="inscripcions o càrrecs"):
        catalogue.set_outing_type_traits(kind, by=manager, **{name: not getattr(kind, name)})
    kind.refresh_from_db()
    assert getattr(kind, name) is (name != "is_environmental")
    same = {name: getattr(kind, name)}  # el mateix valor no és cap canvi
    assert catalogue.set_outing_type_traits(kind, by=manager, **same) == []


def test_ca3_nor_does_an_activity_with_enrolments_change_what_it_does(manager):
    outing = an_open_outing(manager)
    enrol(outing, a_member())
    other = a_type(manager, "Sense web (inventat)", on_web=False)
    with pytest.raises(ValidationError, match="inscripcions o càrrecs"):
        services.update_activity(outing, by=manager, outing_type=other)
    services.update_activity(outing, by=manager, outing_type=outing_type("Sèniors"))


# --- Criteri 4: el permís del catàleg (AC6) i el registre ----------------------------------------


def test_ca4_creating_and_changing_needs_ac6_and_is_recorded(manager, make_admin):  # noqa: F811
    kind = a_type(manager, **NOTHING)
    assert AuditEntry.objects.filter(action=catalogue.TYPE_CREATED, target_id=kind.pk).count() == 1
    other = make_admin(Role.Code.INSTRUCTOR)
    with pytest.raises(Http404):
        catalogue.set_outing_type_traits(kind, by=other, on_web=True)
    with pytest.raises(Http404):
        a_type(other, "Una altra")
    with pytest.raises(ValidationError):
        catalogue.set_outing_type_traits(kind, by=manager, name=True)
    assert catalogue.set_outing_type_traits(kind, by=manager, on_web=True) == ["on_web"]
    kind.refresh_from_db()
    assert kind.on_web is True
    entry = AuditEntry.objects.get(action=catalogue.ENTRY_UPDATED, target_id=kind.pk)
    assert (entry.actor_account, entry.field) == (manager, "on_web")
    assert (entry.old_value, entry.new_value) == (False, True)


# --- Criteri 5: duplicar -------------------------------------------------------------------------


def test_ca5_a_copy_keeps_the_type_and_the_written_place(manager):
    meeting = a_meeting(manager)
    copy = duplicate.duplicate(meeting, STARTS + datetime.timedelta(days=30), by=manager)
    copy.refresh_from_db()
    assert (copy.kind, copy.outing_type, copy.place_text) == (
        "activity", meeting.outing_type, "Local del club",
    )  # fmt: skip


# --- El que ja hi havia desat o enllaçat amb `outing` --------------------------------------------


def test_the_old_name_still_works_in_links_blocks_and_settings(client, manager, login_as):
    outing, course = an_open_outing(manager), an_open_course(manager, title="Curs inventat")
    listing = client.get(reverse("activities:public_list") + "?classe=outing").content.decode()
    assert outing.title in listing and "Curs inventat" not in listing
    assert '<option value="activity" selected>Sortida</option>' in listing
    admin_list = reverse("administration:activities") + "?classe=outing"
    listing = login_as(manager, AREA_ADMIN).get(admin_list).content.decode()
    assert outing.title in listing and "Curs inventat" not in listing
    assert '<option value="activity" selected>Sortida</option>' in listing
    assert [a.pk for a in public.public_list(kind="outing")] == [outing.pk]
    assert [a.pk for a in public.public_list(kind="course")] == [course.pk]
    for odd in ("altra", None, 3, ["outing"], {}):
        assert Activity.Kind.read(odd) == ""

    block = {"kind": "upcoming_activities", "title": "Properes", "count": 3,
             "filters": {"type": "outing"}, "layout": "cards"}  # fmt: skip
    blocks.validate([block], publishing=True)
    form = editor_forms.BlockForm("upcoming_activities", block=block)
    assert form["filters_type"].value() == "activity"  # el selector ensenya «Sortida», triat
    assert len(form.fields["filters_type"].choices) == 3
    data = {name: form[name].value() or "" for name in form.fields}
    form = editor_forms.BlockForm("upcoming_activities", data, block=block)
    assert form.is_valid() and form.to_block(block) == block  # sense tocar-lo, ni una lletra

    key = f"{CANCELLATION_TEXT}.outing"
    assert business_settings.setting_label(key).endswith("Sortida")
    Setting.objects.filter(key=key).update(initial_value="Text inventat")
    assert public.get_activity(outing.pk).cancellation_text == "Text inventat"


def test_a_change_of_the_written_place_is_told(manager, monkeypatch):
    told = []
    monkeypatch.setattr(notifications, "notify_activity_change", told.append)
    services.update_activity(a_meeting(manager), by=manager, place_text="Una altra sala")
    assert len(told) == 1


# --- La migració, endavant i enrere --------------------------------------------------------------


def _tables():
    """Files (amb les columnes), restriccions i índexs de les dues taules."""
    queries = (
        "SELECT row_to_json(t)::text FROM {0} t ORDER BY id",
        "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint "
        "WHERE conrelid = '{0}'::regclass ORDER BY conname",
        "SELECT indexname, indexdef FROM pg_indexes WHERE tablename = '{0}' ORDER BY indexname",
    )
    out = []
    with connection.cursor() as cursor:
        for table in ("activities_activity", "activities_outingtype"):
            for query in queries:
                cursor.execute(query.format(table))
                out.append(cursor.fetchall())
    return out


class TestTheMigrationCanBeUndone(CommittedDataTestCase):
    BEFORE = [("activities", "0049_filing_identity_copy")]

    def test_both_ways_leave_the_tables_as_they_were(self):
        place = Place.objects.create(name="Lloc inventat de la migració")
        outing = Activity.objects.create(**outing_data(place))
        draft = Activity.objects.create(**outing_data(None))
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        new = _tables()
        try:
            MigrationExecutor(connection).migrate(self.BEFORE)
            old = _tables()
            rows = {row["id"]: row for row in (json.loads(text) for (text,) in old[0])}
            assert {pk: row["kind"] for pk, row in rows.items()} == {
                outing.pk: "outing", draft.pk: "outing",
            }  # fmt: skip
            assert "place_text" not in rows[outing.pk]
            MigrationExecutor(connection).migrate(leaves)
            assert _tables() == new
            MigrationExecutor(connection).migrate(self.BEFORE)
            assert _tables() == old
        finally:
            MigrationExecutor(connection).migrate(leaves)

    def test_it_stops_if_something_would_not_fit(self):
        activity = Activity.objects.create(**outing_data(None, place_text="Local del club"))
        kind = OutingType.objects.create(
            name="Reunió (inventada)", default_department=general(), is_diving=False
        )
        new = _tables()
        with pytest.raises(RuntimeError, match=f"«Reunió .inventada.».*activitat {activity.pk}"):
            MigrationExecutor(connection).migrate(self.BEFORE)
        assert _tables() == new
        assert OutingType.objects.get(pk=kind.pk).is_diving is False


class TestATypeAndAnEnrolmentAtOnce(CommittedDataTestCase):
    def test_the_type_waits_for_whoever_is_enrolling(self):
        manager = _committed_manager()
        kind = a_type(manager, "Tipus alhora (inventat)")
        outing, account = an_open_outing(manager, outing_type=kind), a_member("Primera")
        inside, refused = threading.Event(), []

        def enrols():
            with transaction.atomic():
                enrol(outing, account)
                inside.set()
                time.sleep(0.5)  # encara sense confirmar: qui canvia el tipus s'ha d'esperar

        def changes():
            inside.wait(20)
            try:
                catalogue.set_outing_type_traits(kind, by=manager, has_enrolment=False)
            except ValidationError:
                refused.append(True)

        run_together([enrols, changes])
        assert refused and OutingType.objects.get(pk=kind.pk).has_enrolment
