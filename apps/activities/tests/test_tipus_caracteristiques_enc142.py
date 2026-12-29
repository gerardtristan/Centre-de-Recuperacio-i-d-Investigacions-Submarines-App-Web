"""ENC-142 (a) (decisió 134; RN-M02-70): un tipus d'activitat diu què demana amb les seves
característiques, i tot el que ja hi havia desat o enllaçat amb `outing` continua valent. Només
dades inventades."""

import datetime
import json
import threading
import time

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import (
    catalogue,
    duplicate,
    enrolment,
    environment,
    guests,
    ics,
    notifications,
    public,
    reports,
    requirements,
    research_documents,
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
from apps.equipment import assignments, lists, typical
from apps.equipment.costs import forecast_material_cost
from apps.equipment.models import (
    ActivityTypicalEquipment,
    EquipmentList,
    EquipmentType,
    UsageRate,
)
from apps.website import blocks, editor_forms
from conftest import CommittedDataTestCase, run_together

from .helpers import (
    BEFORE_DEADLINE,
    ENDS,
    STARTS,
    TODAY,
    a_member,
    a_place,
    a_project,
    an_open_course,
    an_open_outing,
    an_outing,
    cleaning,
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
    names = ("Sortida de busseig", "Sortida de medi ambient", "Sèniors", "Jornada oberta")
    rows = OutingType.objects.filter(name__in=names)
    rows = rows.values_list("name", *NOTHING, "is_environmental")
    assert {name: set(new) for name, *new, _env in rows} == {name: {True} for name in names}
    assert [name for name, *_new, env in rows if env] == ["Sortida de medi ambient"]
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
        lambda: lists.set_default(
            EquipmentList.objects.get(name="Busseig"), by=admin, outing_type=meeting.outing_type
        ),
        lambda: typical.set_activity_lines(meeting, {kind: 1}, by=admin),
    ):
        with pytest.raises(ValidationError, match="no és de busseig"):
            change()
    assert typical.lines_for(meeting) == [] and forecast_material_cost(meeting).total_cents == 0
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
    Activity.objects.filter(pk=meeting.pk).update(max_places=50)  # places d'abans
    assert not stats.with_free_places(today).exists()
    assert not stats.low_occupancy(100, today).exists()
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


@pytest.mark.parametrize(
    ("name", "value"),
    [("has_price", False), ("is_diving", False), ("has_enrolment", True),
     ("is_environmental", True)],
)  # fmt: skip
def test_a_published_activity_has_to_fit_the_change(manager, name, value):
    if name == "has_enrolment":  # publicada amb 0 places
        activity = a_meeting(manager, title="Reunió inventada")
    else:  # amb 45 €, un lloc del catàleg i sense subtipus
        activity = an_outing(manager, outing_type=a_type(manager), title="Sortida inventada")
    kind = activity.outing_type
    opened(manager, activity)
    with pytest.raises(ValidationError, match=activity.title):
        catalogue.set_outing_type_traits(kind, by=manager, **{name: value})
    kind.refresh_from_db()
    assert getattr(kind, name) is not value
    # Un esborrany o una de feta no ho aturen.
    for status in ("draft", "done"):
        Activity.objects.filter(pk=activity.pk).update(status=status)
        assert catalogue.set_outing_type_traits(kind, by=manager, **{name: value}) == [name]
        catalogue.set_outing_type_traits(kind, by=manager, **{name: not value})


def test_a_draft_that_no_longer_fits_its_type_is_not_published(manager):
    meeting = a_meeting(manager)  # sense places
    catalogue.set_outing_type_traits(meeting.outing_type, by=manager, has_enrolment=True)
    with pytest.raises(ValidationError, match="Les places"):
        states.publish(meeting, by=manager, now=BEFORE_DEADLINE)


def test_the_forecast_material_goes_away_with_diving(manager):
    draft = an_outing(manager, outing_type=a_type(manager))
    kind = EquipmentType.objects.get(name="Jaquet")
    UsageRate.objects.create(
        equipment_type=kind, cost_per_day_cents=100, valid_from=datetime.date(2020, 1, 1)
    )
    ActivityTypicalEquipment.objects.create(
        activity=draft, equipment_type=kind, quantity_per_participant=1
    )
    assert forecast_material_cost(draft).total_cents == 100 * 2 * draft.max_places  # dos dies
    catalogue.set_outing_type_traits(draft.outing_type, by=manager, is_diving=False)
    draft = type(draft).objects.get(pk=draft.pk)
    assert forecast_material_cost(draft).total_cents == 0


@pytest.mark.parametrize("data", ["subtype", "project", "results", "document"])
def test_environmental_data_is_never_hidden(manager, data):
    kind = a_type(manager, "Neteges (inventat)", is_environmental=True)
    outing = an_outing(manager, outing_type=kind, subtype=cleaning())
    fields = {"status": "done", "subtype": cleaning() if data == "subtype" else None}
    fields["project"] = a_project() if data == "project" else None
    Activity.objects.filter(pk=outing.pk).update(**fields)
    if data == "results":
        environment.record_results(outing, by=manager, waste_grams=24750)
    if data == "document":
        pdf = SimpleUploadedFile("permis.pdf", b"%PDF-1.7\ninventat")
        research_documents.upload(pdf, title="Permís", by=manager, activity=outing)
    with pytest.raises(ValidationError, match="medi ambient"):
        catalogue.set_outing_type_traits(kind, by=manager, is_environmental=False)
    kind.refresh_from_db()
    assert kind.is_environmental
    # Sense cap d'aquestes dades, sí que es pot.
    empty = a_type(manager, "Buit (inventat)", is_environmental=True)
    catalogue.set_outing_type_traits(empty, by=manager, is_environmental=False)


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
    assert '<option value="activity" selected>Activitat</option>' in listing
    admin_list = reverse("administration:activities") + "?classe=outing"
    listing = login_as(manager, AREA_ADMIN).get(admin_list).content.decode()
    assert outing.title in listing and "Curs inventat" not in listing  # ENC-143: un llistat propi
    assert [a.pk for a in public.public_list(kind="outing")] == [outing.pk]
    assert [a.pk for a in public.public_list(kind="course")] == [course.pk]
    for odd in ("altra", None, 3, ["outing"], {}):
        assert Activity.Kind.read(odd) == ""

    block = {"kind": "upcoming_activities", "title": "Properes", "count": 3,
             "filters": {"type": "outing"}, "layout": "cards"}  # fmt: skip
    blocks.validate([block], publishing=True)
    form = editor_forms.BlockForm("upcoming_activities", block=block)
    assert form["filters_type"].value() == "activity"  # el selector ensenya «Activitat», triat
    assert len(form.fields["filters_type"].choices) == 3
    data = {name: form[name].value() or "" for name in form.fields}
    form = editor_forms.BlockForm("upcoming_activities", data, block=block)
    assert form.is_valid() and form.to_block(block) == block  # sense tocar-lo, ni una lletra

    key = f"{CANCELLATION_TEXT}.outing"
    assert business_settings.setting_label(key).endswith("Activitat")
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
        "SELECT to_jsonb(t)::text FROM {0} t ORDER BY id",  # les columnes, en qualsevol ordre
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
    AFTER = [("activities", "0050_activity_kind_and_traits")]  # la 0051 té les seves proves

    def test_both_ways_leave_the_tables_as_they_were(self):
        place = Place.objects.create(name="Lloc inventat de la migració")
        outing = Activity.objects.create(**outing_data(place))
        draft = Activity.objects.create(**outing_data(None))
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:
            MigrationExecutor(connection).migrate(self.AFTER)
            new = _tables()
            MigrationExecutor(connection).migrate(self.BEFORE)
            old = _tables()
            rows = {row["id"]: row for row in (json.loads(text) for (text,) in old[0])}
            assert {pk: row["kind"] for pk, row in rows.items()} == {
                outing.pk: "outing", draft.pk: "outing",
            }  # fmt: skip
            assert "place_text" not in rows[outing.pk]
            MigrationExecutor(connection).migrate(self.AFTER)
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
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:
            MigrationExecutor(connection).migrate(self.AFTER)
            new = _tables()
            message = f"«Reunió .inventada.».*activitat {activity.pk}"
            with pytest.raises(RuntimeError, match=message):
                MigrationExecutor(connection).migrate(self.BEFORE)
            assert _tables() == new
            assert OutingType.objects.get(pk=kind.pk).is_diving is False
        finally:
            MigrationExecutor(connection).migrate(leaves)


class TestATypeAndAnActivityAtOnce(CommittedDataTestCase):
    def setUp(self):
        super().setUp()
        self.manager = _committed_manager()
        self.kind = a_type(self.manager, "Tipus alhora (inventat)")

    def _refused(self, first, second) -> str:
        """`second` comença amb `first` fet i sense confirmar. Torna per què s'ha rebutjat."""
        inside, refused = threading.Event(), []

        def one():
            with transaction.atomic():
                first()
                inside.set()
                time.sleep(0.5)  # l'altre s'ha d'esperar

        def other():
            inside.wait(20)
            try:
                second()
            except ValidationError as error:
                refused.extend(error.messages)

        run_together([one, other])
        return " ".join(refused)

    def _change(self, **values):
        catalogue.set_outing_type_traits(self.kind, by=self.manager, **values)

    def test_the_type_waits_for_whoever_is_enrolling(self):
        outing, account = an_open_outing(self.manager, outing_type=self.kind), a_member("Primera")
        why = self._refused(lambda: enrol(outing, account), lambda: self._change(on_web=False))
        assert "inscripcions" in why and OutingType.objects.get(pk=self.kind.pk).on_web

    def test_the_type_waits_for_whoever_is_publishing(self):
        self._change(on_web=False)
        talk = an_outing(self.manager, outing_type=self.kind)
        why = self._refused(
            lambda: states.publish(talk, by=self.manager, now=BEFORE_DEADLINE),
            lambda: self._change(on_web=True),
        )
        assert "hi ha 1 activitat" in why and not OutingType.objects.get(pk=self.kind.pk).on_web

    def test_whoever_edits_sees_the_type_as_it_is_now(self):
        outing = an_open_outing(self.manager)  # 45 €, i d'un altre tipus
        stale = OutingType.objects.get(pk=self.kind.pk)
        why = self._refused(
            lambda: self._change(has_price=False),
            lambda: services.update_activity(outing, by=self.manager, outing_type=stale),
        )
        assert "no té preu" in why

    def test_whoever_creates_sees_the_type_as_it_is_now(self):
        place, stale = a_place(self.manager), OutingType.objects.get(pk=self.kind.pk)
        why = self._refused(
            lambda: self._change(is_diving=False),
            lambda: an_outing(self.manager, place=place, outing_type=stale),
        )
        assert "no és de busseig" in why

    def test_the_type_waits_for_whoever_puts_it_on_an_activity(self):
        outing = an_open_outing(self.manager)
        why = self._refused(
            lambda: services.update_activity(outing, by=self.manager, outing_type=self.kind),
            lambda: self._change(on_web=False),
        )
        assert "torna-ho a provar" in why
