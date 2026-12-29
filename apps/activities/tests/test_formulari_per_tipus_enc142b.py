"""ENC-142 (b2) (decisió 134; RN-M02-70): el formulari ensenya els camps del tipus triat, i canviar
de tipus no perd el que s'ha escrit. Només dades inventades."""

import html
import itertools
import re

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue, services, traits
from apps.activities.forms import ActivityForm
from apps.activities.models import Activity
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_place, an_outing, cleaning, general, new_form, outing_type

pytestmark = pytest.mark.django_db
ADD = reverse("administration:activity_outing_add")
HTMX = {"HTTP_HX_REQUEST": "true"}
ALWAYS = {
    "outing_type", "title", "description", "starts_on", "ends_on", "meeting_point", "responsible",
    "department",
}  # fmt: skip
DIVING_ONLY = {
    "place", "min_level", "required_level", "required_specialities", "specialities_rule",
    "licence_required", "forecast_url",
}  # fmt: skip
ENROLMENT = {
    "registration_closes_at", "max_places", "min_age", "open_to_non_members", "requirements_mode",
}  # fmt: skip
PRICE = {"price_member_cents", "price_non_member_cents", "payment_window_hours"}


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def desk(manager, login_as):
    return login_as(manager, AREA_ADMIN)


def names_in(page) -> set[str]:
    """Els camps que surten a la pantalla, pel seu nom."""
    return set(re.findall(r'<(?:input|select|textarea)[^>]* name="(\w+)"', main_of(page)))


def meeting_data(manager, name="Reunió", **fields):
    kind = outing_type(name).pk
    data = {
        "camps_de": kind, "outing_type": kind, "title": "Reunió inventada",
        "starts_on": "2027-06-14", "ends_on": "2027-06-14", "place_text": "Local del club",
        "responsible": manager.person_id, **fields,
    }  # fmt: skip
    return {name: value for name, value in data.items() if value is not None}


# --- El formulari: els camps de cada tipus (criteri 2) -------------------------------------------


def test_a_new_activity_asks_for_the_type_first(desk):
    page = desk.get(ADD).content.decode()
    assert names_in(page) - {"csrfmiddlewaretoken"} == {"camps_de", "outing_type"}
    assert "Continua" in page and "Desa l'activitat" not in html.unescape(page)
    response = desk.post(ADD, {"camps_de": "", "outing_type": ""})
    assert response.status_code == 200 and "obligatori" in response.content.decode()


@pytest.mark.parametrize(
    ("name", "fields"),
    [
        ("Sortida de busseig", DIVING_ONLY | ENROLMENT | PRICE | {"price_override_note"}),
        ("Sortida de medi ambient",
         DIVING_ONLY | ENROLMENT | PRICE | {"price_override_note", "subtype", "project"}),
        ("Conferència", ENROLMENT | {"place_text"}),
        ("Reunió", {"place_text"}),
        ("Assemblea", ENROLMENT | {"place_text"}),
        ("Fira", {"place_text"}),
    ],
)  # fmt: skip
def test_ca2_each_type_asks_only_its_own_fields(name, fields):
    form = ActivityForm({"outing_type": outing_type(name).pk}, kind=Activity.Kind.ACTIVITY)
    assert set(form.fields) == ALWAYS | fields


def test_a_type_with_a_price_and_no_diving_asks_for_both_prices(manager):
    kind = catalogue.create_outing_type(
        by=manager, name="Taller inventat", default_department=general(), is_diving=False
    )
    data = meeting_data(manager, "Reunió", outing_type=kind.pk, max_places="8")
    data["registration_closes_at"] = "2027-06-10T20:00"
    form = ActivityForm(data, kind=Activity.Kind.ACTIVITY)
    assert set(form.errors) == {"price_member_cents", "price_non_member_cents"}
    prices = {"price_member_cents": "10", "price_non_member_cents": "12,50"}
    form = ActivityForm(data | prices, kind=Activity.Kind.ACTIVITY)
    assert form.is_valid(), form.errors
    activity = services.create_outing(by=manager, **form.service_data())
    assert (activity.price_member_cents, activity.price_non_member_cents) == (1000, 1250)


COMBINATIONS = list(itertools.product((False, True), repeat=len(traits.NAMES)))


@pytest.mark.parametrize("values", COMBINATIONS)
def test_every_type_the_catalogue_allows_can_be_used(desk, manager, values):
    """Les 32 combinacions, en un lloc sense preu estàndard: ni un error del servidor."""
    has = dict(zip(traits.NAMES, values, strict=True))
    kind = catalogue.create_outing_type(
        by=manager, name="Tipus inventat", default_department=general(), **has
    )
    assert desk.post(ADD, {"camps_de": kind.pk, "outing_type": kind.pk}).status_code == 200
    data = meeting_data(
        manager, outing_type=kind.pk, camps_de=kind.pk, place=a_place(manager, prices=None).pk,
        max_places="8", registration_closes_at="2027-06-10T20:00", subtype=cleaning().pk,
    )  # fmt: skip
    if has["has_price"]:
        response = desk.post(ADD, data)
        assert (
            response.status_code == 200 and "price_member_cents" in response.context["form"].errors
        )
        data |= {"price_member_cents": "10", "price_non_member_cents": "12"}
    response = desk.post(ADD, data)
    assert response.status_code == 303, response.context["form"].errors
    activity = Activity.objects.get()
    assert (activity.price_member_cents, activity.max_places) == (
        1000 if has["has_price"] else 0, 8 if has["has_enrolment"] else 0,
    )  # fmt: skip
    edit = reverse("administration:activity_edit", args=[activity.pk])
    data |= {"payment_window_hours": "72", "requirements_mode": "warn"}
    response = desk.post(edit, data | {"title": "Títol nou", "department": general().pk})
    assert response.status_code == 303, response.context["form"].errors


def test_a_meeting_is_created_with_a_title_a_day_and_a_place(desk, manager):
    for missing in ("title", "place_text"):
        response = desk.post(ADD, meeting_data(manager, **{missing: ""}))
        assert response.status_code == 200 and not Activity.objects.exists()
    assert desk.post(ADD, meeting_data(manager)).status_code == 303
    meeting = Activity.objects.get()
    assert (meeting.place, meeting.place_text, meeting.max_places) == (None, "Local del club", 0)
    assert (meeting.price_member_cents, meeting.min_level) == (0, None)


def test_a_hidden_field_is_neither_saved_nor_an_error(desk, manager):
    hidden = {
        "place": "no és cap lloc", "min_level": "999", "max_places": "zero",
        "price_member_cents": "molts", "forecast_url": "http://inventat", "subtype": "7",
        "licence_required": "on",
    }  # fmt: skip
    assert desk.post(ADD, meeting_data(manager, **hidden)).status_code == 303
    meeting = Activity.objects.get()
    assert (meeting.licence_required, meeting.forecast_url, meeting.subtype) == (False, "", None)


# --- Canviar de tipus: no es perd el que s'ha escrit ---------------------------------------------


def test_another_type_brings_its_fields_and_keeps_what_was_written(desk, manager):
    place, meeting = a_place(manager), outing_type("Reunió")
    dive = {
        "camps_de": outing_type().pk, "title": "Trobada inventada", "starts_on": "2027-06-14",
        "ends_on": "14/06", "place": place.pk, "meeting_point": "Porta del local",
        "price_member_cents": "12,5",
    }  # fmt: skip
    response = desk.post(ADD, dive | {"outing_type": meeting.pk}, **HTMX)
    page = response.content.decode()
    assert response.status_code == 200 and not Activity.objects.exists()
    form = response.context["form"]
    assert not form.is_bound and not form.errors  # ni un error encara: només s'ha canviat el tipus
    assert "place" not in form.fields and "place_text" in form.fields
    for name in ("title", "starts_on", "ends_on", "meeting_point"):
        assert form[name].value() == dive[name]
    assert f'name="camps_de" value="{meeting.pk}"' in page
    # D'un tipus que també el demana, el que hi havia: el lloc triat i el preu tal com s'ha escrit.
    form = desk.post(ADD, dive | {"outing_type": outing_type("Sèniors").pk}, **HTMX).context["form"]
    assert (form["place"].value(), form["price_member_cents"].value()) == (str(place.pk), "12,5")


def test_without_javascript_the_button_brings_the_fields_and_says_so(desk, manager):
    page = html.unescape(new_form(desk, "Reunió"))
    assert "place_text" in names_in(page) and "Encara no s'ha desat res" not in page
    data = meeting_data(manager, outing_type=outing_type("Conferència").pk)
    response = desk.post(ADD, data)
    page = html.unescape(response.content.decode())
    assert "Encara no s'ha desat res" in page and "«Conferència»" in page
    assert "max_places" in names_in(page) and not Activity.objects.exists()
    more = {"max_places": "30", "registration_closes_at": "2027-06-10T20:00"}
    data |= {"camps_de": data["outing_type"], **more}
    assert desk.post(ADD, data).status_code == 303
    assert Activity.objects.get().max_places == 30


def test_an_activity_changes_type_and_back(desk, manager):
    dive = an_outing(
        manager, licence_required=True, min_age=16, forecast_url="https://inventat.cat"
    )
    edit = reverse("administration:activity_edit", args=[dive.pk])
    form = desk.get(edit).context["form"]
    typed = {n: form[n].value() for n in form.fields if form[n].value() not in (None, False, [])}
    typed |= {"camps_de": dive.outing_type_id, "title": "Ara és una reunió", "place": dive.place_id}
    typed |= {"outing_type": outing_type("Conferència").pk}
    form = desk.post(edit, typed, **HTMX).context["form"]  # la casella de la llicència, desmarcada
    assert form["title"].value() == "Ara és una reunió" and form["min_age"].value() == "16"
    dive.refresh_from_db()
    assert dive.title != "Ara és una reunió"
    data = meeting_data(manager, title="Ara és una reunió", department=general().pk)
    response = desk.post(edit, data)
    assert response.status_code == 303, response.context["form"].errors
    dive.refresh_from_db()
    assert (dive.outing_type.name, dive.title) == ("Reunió", "Ara és una reunió")
    assert (dive.place, dive.place_text, dive.max_places) == (None, "Local del club", 0)
    assert (dive.price_member_cents, dive.licence_required, dive.min_age) == (0, False, None)
    assert dive.forecast_url == ""
    # I torna a ser de busseig: demana el lloc, les places i la data límit.
    back = data | {"outing_type": outing_type().pk, "camps_de": outing_type().pk}
    assert set(desk.post(edit, back).context["form"].errors) >= {"place", "max_places"}


def test_unchecking_a_box_and_changing_type_does_not_check_it_again(desk, manager):
    dive = an_outing(manager, licence_required=True)
    edit = reverse("administration:activity_edit", args=[dive.pk])
    data = {"camps_de": dive.outing_type_id, "outing_type": outing_type("Sèniors").pk}
    assert not desk.post(edit, data, **HTMX).context["form"]["licence_required"].value()
