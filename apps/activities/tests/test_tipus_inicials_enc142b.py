"""ENC-142 (b1) (decisió 134; RN-M02-70): els tipus inicials, el que no té data límit i canviar les
característiques d'un tipus des del catàleg. Només dades inventades."""

import datetime
import html
from importlib import import_module

import pytest
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import connection
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue, services, states, traits
from apps.activities.models import Activity, OutingType
from apps.core.models import AuditEntry, OutgoingEmail, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import an_open_outing, an_outing, general, outing_type
from .test_attendance import enrolled

pytestmark = pytest.mark.django_db
CATALOGUE = reverse("administration:catalogue")
MIGRATION = import_module("apps.activities.migrations.0051_initial_activity_types")
NEW = tuple(MIGRATION.NEW)


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def desk(manager, login_as):
    return login_as(manager, AREA_ADMIN)


# --- Els tipus inicials: la migració 0051 --------------------------------------------------------


def migrate(step):
    with connection.schema_editor(atomic=False) as editor:
        getattr(MIGRATION, step)(apps, editor)


def test_the_initial_types_have_the_traits_of_the_specification():
    rows = {
        kind.name: {name for name in traits.NAMES if getattr(kind, name)}
        for kind in OutingType.objects.all()
    }
    every = set(traits.NAMES)
    assert rows == {
        "Sortida de busseig": every - {"is_environmental"},
        "Sortida de medi ambient": every,
        "Sèniors": every - {"is_environmental"},
        "Jornada oberta": every - {"is_environmental"},
        "Conferència": {"has_enrolment", "on_web"},
        "Reunió": set(),
        "Assemblea": {"has_enrolment"},
        "Fira": {"on_web"},
    }


def test_the_migration_never_touches_what_the_club_has_changed():
    OutingType.objects.filter(name__in=NEW).delete()
    OutingType.objects.filter(name="Sortida de busseig").update(name="Immersions del club")
    OutingType.objects.filter(name="Sortida de medi ambient").update(name="Medi ambient")
    own = OutingType.objects.create(name="REUNIÓ", default_department=general())
    migrate("forwards")
    names = set(OutingType.objects.values_list("name", flat=True))
    assert names == {
        "Immersions del club", "Sortida de medi ambient", "Sèniors", "Jornada oberta", "REUNIÓ",
        "Conferència", "Assemblea", "Fira",
    }  # fmt: skip
    own.refresh_from_db()
    assert own.is_diving
    rows = list(OutingType.objects.order_by("pk").values())
    migrate("forwards")  # un altre cop: res
    assert list(OutingType.objects.order_by("pk").values()) == rows


def test_the_migration_goes_back_only_if_nobody_uses_the_new_types(manager):
    OutingType.objects.filter(name="Fira").update(has_enrolment=True)  # el club l'ha canviat
    fields = {"place": None, "place_text": "Local del club", "max_places": 0}
    talk = an_outing(manager, outing_type=outing_type("Reunió"), **fields)
    before = list(OutingType.objects.order_by("pk").values())
    with pytest.raises(RuntimeError, match=rf"«Reunió» \(activitat {talk.pk}\)"):
        migrate("backwards")
    assert list(OutingType.objects.order_by("pk").values()) == before
    Activity.objects.all().delete()
    migrate("backwards")
    assert set(OutingType.objects.values_list("name", flat=True)) == {
        "Immersió", "Medi ambient", "Sèniors", "Jornada oberta", "Fira",
    }  # fmt: skip


# --- Sense inscripció no hi ha data límit --------------------------------------------------------


def test_the_clock_never_closes_what_has_no_enrolment(manager):
    fields = {"place": None, "place_text": "Local del club", "max_places": 0}
    fair = an_outing(manager, outing_type=outing_type("Fira"), **fields)
    noon = states.start_of(fair.starts_on) + datetime.timedelta(hours=12)
    assert fair.registration_closes_at == states.start_of(fair.starts_on)
    with pytest.raises(ValidationError, match="ja ha passat"):
        states.publish(fair, by=manager, now=noon + datetime.timedelta(days=9))
    states.publish(fair, by=manager, now=noon)  # el mateix dia encara es pot
    assert states.advance_by_clock(noon) == []
    with pytest.raises(ValidationError, match="no té inscripcions"):
        states.close_registration(fair, by=manager)
    day = fair.starts_on + datetime.timedelta(days=30)
    services.update_activity(fair, by=manager, starts_on=day, ends_on=day)
    assert fair.registration_closes_at == states.start_of(day)
    end = states.start_of(day) + datetime.timedelta(hours=20)
    assert states.mark_done(fair, by=manager, now=end).status == Activity.Status.DONE


def test_no_button_to_close_enrolments_that_do_not_exist(desk, manager):
    fields = {"place": None, "place_text": "Local del club", "max_places": 0}
    fair = an_outing(manager, outing_type=outing_type("Fira"), **fields)
    dive = an_open_outing(manager)
    states.publish(fair, by=manager, now=states.start_of(fair.starts_on))
    for activity, there in ((fair, False), (dive, True)):
        url = reverse("administration:activity_detail", args=[activity.pk])
        assert ("Tanca les inscripcions" in desk.get(url).content.decode()) is there


# --- Canviar un tipus al catàleg (criteris 3 i 4) ------------------------------------------------


def edit_type(kind):
    return f"{CATALOGUE}?tipus={kind.pk}"


def test_the_traits_of_a_type_are_changed_from_the_catalogue(desk):
    kind = outing_type("Assemblea")
    page = html.unescape(main_of(desk.get(edit_type(kind)).content.decode()))
    assert "Què té «Assemblea»" in page and "En publicar-la, surt a la web del club." in page
    data = {"desa_tipus": "1", "canvia-has_enrolment": "on", "canvia-on_web": "on"}
    response = desk.post(edit_type(kind), data)
    assert response.status_code == 303 and response["Location"] == CATALOGUE
    kind.refresh_from_db()
    assert [name for name in traits.NAMES if getattr(kind, name)] == ["has_enrolment", "on_web"]
    entry = AuditEntry.objects.get(target_type="activities.outingtype", field="on_web")
    assert (entry.target_id, entry.old_value, entry.new_value) == (str(kind.pk), False, True)


def test_ca3_the_page_says_why_a_used_type_does_not_change(desk, manager):
    outing = an_open_outing(manager)
    enrolled(outing)
    response = desk.post(edit_type(outing.outing_type), {"desa_tipus": "1"})
    assert response.status_code == 200
    assert "ja tenen inscripcions o càrrecs" in html.unescape(response.content.decode())
    assert OutingType.objects.get(pk=outing.outing_type_id).is_diving


def test_ca4_without_ac6_the_type_is_not_found(make_admin, login_as):  # noqa: F811
    kind = outing_type("Reunió")
    client = login_as(make_admin(Role.Code.EQUIPMENT_MANAGER), AREA_ADMIN)
    assert client.get(edit_type(kind)).status_code == 404
    data = {"desa_tipus": "1", "canvia-on_web": "on"}
    assert client.post(edit_type(kind), data).status_code == 404
    kind.refresh_from_db()
    assert not kind.on_web


def test_an_unknown_type_is_not_found(desk):
    for odd in ("999999", "x"):
        assert desk.get(f"{CATALOGUE}?tipus={odd}").status_code == 404


# --- El que un canvi de tipus no pot deixar a mitges (revisió) -----------------------------------


def a_talk(manager, status, **fields):
    """Una conferència inventada, sense ningú inscrit, en l'estat que es digui."""
    data = {
        "place": None,
        "place_text": "Local del club",
        "outing_type": outing_type("Conferència"),
    }
    talk = an_open_outing(manager, **(data | fields))
    Activity.objects.filter(pk=talk.pk).update(status=status)
    talk.refresh_from_db()
    return talk


@pytest.mark.parametrize("status", ["open", "registration_closed", "done", "closed"])
def test_a_type_is_not_put_on_the_web_with_published_activities(desk, manager, status):
    """P-1283 A: marcar «Surt a la web» no publica de cop una assemblea interna."""
    assembly = outing_type("Assemblea")
    talk = a_talk(manager, status, outing_type=assembly)
    a_talk(manager, "draft", outing_type=assembly)
    with pytest.raises(ValidationError, match="hi ha 1 activitat"):
        catalogue.set_outing_type_traits(assembly, by=manager, on_web=True)
    data = {"desa_tipus": "1", "canvia-has_enrolment": "on", "canvia-on_web": "on"}
    response = desk.post(edit_type(assembly), data)
    assert response.status_code == 200
    assert "hi ha 1 activitat" in html.unescape(response.content.decode())
    assembly.refresh_from_db()
    assert not assembly.on_web
    a_talk(manager, status, outing_type=assembly)
    with pytest.raises(ValidationError, match="hi ha 2 activitats"):
        catalogue.set_outing_type_traits(assembly, by=manager, on_web=True)
    # Treure-la es pot sempre, i un esborrany o una de cancel·lada no ho aturen.
    talks = talk.outing_type.activities
    talks.update(status="cancelled", cancellation_reason="Motiu inventat.")
    assert catalogue.set_outing_type_traits(assembly, by=manager, on_web=True) == ["on_web"]
    talks.update(status=status)
    assert catalogue.set_outing_type_traits(assembly, by=manager, on_web=False) == ["on_web"]


def by_the_type(talk, manager):
    catalogue.set_outing_type_traits(talk.outing_type, by=manager, has_enrolment=False)


def by_the_activity(talk, manager):
    services.update_activity(talk, by=manager, outing_type=outing_type("Fira"), max_places=0)
    assert talk.status == "open"  # també l'objecte que té qui crida


@pytest.mark.parametrize("change", [by_the_type, by_the_activity])
def test_without_enrolment_a_closed_activity_opens_again(manager, change):
    talk = a_talk(manager, "registration_closed")
    OutgoingEmail.objects.all().delete()
    change(talk, manager)
    talk.refresh_from_db()
    assert talk.status == "open"
    entry = AuditEntry.objects.filter(action=states.STATUS_CHANGED, target_id=talk.pk).latest("pk")
    assert (entry.actor_account, entry.field) == (manager, "status")
    assert (entry.old_value, entry.new_value) == ("registration_closed", "open")
    assert not OutgoingEmail.objects.exists()


def test_with_enrolment_a_closed_activity_stays_closed(manager):
    talk = a_talk(manager, "registration_closed")
    catalogue.set_outing_type_traits(talk.outing_type, by=manager, on_web=False)
    services.update_activity(talk, by=manager, outing_type=outing_type("Assemblea"))
    talk.refresh_from_db()
    assert talk.status == "registration_closed"
