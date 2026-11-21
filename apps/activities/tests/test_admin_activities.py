"""Pantalles d'administració del 02, primer tall (T-M02-06 i vistes de la T-M02-40): llistat,
fitxa, crear i editar un curs o una sortida amb el lloc, el preu estàndard i el motiu (AC7, AC21;
RN-M02-40 i 41; CA-M02-01 a 03 i 43). Només dades inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue
from apps.activities.models import Activity
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import a_course, an_entry, an_outing, entries_of, outing_type

R = Role.Code
LIST = reverse("administration:activities")
ADD_OUTING = reverse("administration:activity_outing_add")
ADD_COURSE = reverse("administration:activity_course_add")


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def client_of(login_as):
    return lambda account: login_as(account, AREA_ADMIN)


def a_place(manager, prices=(4500, 6000)):
    """Un lloc amb el preu estàndard vigent avui (el formulari i el servei miren el d'avui)."""
    place = catalogue.create_place(by=manager, name=f"Lloc de pantalla {manager.pk}-{prices}")
    if prices:
        catalogue.change_place_price(
            place, by=manager, price_member_cents=prices[0], price_non_member_cents=prices[1],
            valid_from=timezone.localdate(), note="Preu inicial inventat.",
        )  # fmt: skip
    return place


def outing_post(manager, place, **fields):
    data = {
        "outing_type": outing_type().pk,
        "title": "Sortida inventada a la pantalla",
        "starts_on": "2027-06-14",
        "ends_on": "2027-06-14",
        "place": place.pk,
        "registration_closes_at": "2027-06-10T20:00",
        "max_places": "12",
        "responsible": manager.person_id,
        **fields,
    }
    return {k: v for k, v in data.items() if v is not None}


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.SECRETARY, R.EQUIPMENT_MANAGER, R.BOARD])
def test_without_ac7_every_screen_is_not_found(client_of, make_admin, manager, role):  # noqa: F811
    activity = an_outing(manager)
    client = client_of(make_admin(role))
    for url in (
        LIST,
        ADD_OUTING,
        ADD_COURSE,
        reverse("administration:activity_detail", args=[activity.pk]),
        reverse("administration:activity_edit", args=[activity.pk]),
        reverse("administration:activity_detail", args=[999999]),
    ):
        assert client.get(url).status_code == 404, url
    assert client.post(ADD_OUTING, outing_post(manager, a_place(manager))).status_code == 404
    assert not Activity.objects.exclude(pk=activity.pk).exists()


def test_list_filters_by_state_and_kind(client_of, manager):
    an_outing(manager, title="Sortida en esborrany")
    a_course(manager, title="Curs en esborrany")
    client = client_of(manager)
    html = main_of(client.get(LIST).content.decode())
    assert "Sortida en esborrany" in html and "Curs en esborrany" in html
    html = main_of(client.get(LIST, {"classe": "course"}).content.decode())
    assert "Curs en esborrany" in html and "Sortida en esborrany" not in html
    html = main_of(client.get(LIST, {"estat": "open"}).content.decode())
    assert "Cap activitat coincideix" in html
    assert client.get(LIST, {"estat": "invent", "classe": "x"}).status_code == 200


def test_outing_with_blank_prices_copies_the_place_standard(client_of, manager):
    place = a_place(manager, prices=(4500, 6000))
    response = client_of(manager).post(ADD_OUTING, outing_post(manager, place))
    activity = Activity.objects.get()
    assert response.status_code == 303
    assert response["Location"] == reverse("administration:activity_detail", args=[activity.pk])
    assert (activity.price_member_cents, activity.price_non_member_cents) == (4500, 6000)
    assert activity.standard_price_member_cents == 4500 and activity.status == "draft"


def test_place_without_standard_price_asks_for_both_prices(client_of, manager):
    place = a_place(manager, prices=None)
    response = client_of(manager).post(ADD_OUTING, outing_post(manager, place))
    assert response.status_code == 200
    assert "Aquest lloc no té preu estàndard" in response.content.decode()
    assert not Activity.objects.exists()
    response = client_of(manager).post(
        ADD_OUTING,
        outing_post(manager, place, price_member_cents="40", price_non_member_cents="55,50"),
    )
    assert response.status_code == 303
    assert Activity.objects.get().price_non_member_cents == 5550


def test_price_different_from_the_standard_needs_a_note(client_of, manager):
    place = a_place(manager, prices=(4500, 6000))
    client = client_of(manager)
    different = outing_post(manager, place, price_member_cents="50", price_non_member_cents="60")
    response = client.post(ADD_OUTING, different)
    assert response.status_code == 200
    assert "cal escriure&#x27;n el motiu" in response.content.decode()
    assert not Activity.objects.exists()
    response = client.post(ADD_OUTING, {**different, "price_override_note": "Barca més cara."})
    activity = Activity.objects.get()
    assert response.status_code == 303 and activity.price_override_note == "Barca més cara."
    html = main_of(client.get(response["Location"]).content.decode())
    assert "Preu diferent de l" in html and "Barca més cara." in html


def test_place_prices_in_the_selector_only_with_ac21(client_of, make_admin, manager):  # noqa: F811
    a_place(manager, prices=(4500, 6000))
    assert "estàndard: 45,00" in client_of(manager).get(ADD_OUTING).content.decode()
    RolePermission.objects.filter(
        role__code=R.COURSES_MANAGER, permission_code="activities.places.view"
    ).delete()
    other = make_admin(R.COURSES_MANAGER)
    assert "estàndard: 45,00" not in client_of(other).get(ADD_OUTING).content.decode()


def test_course_copies_the_catalogue_entry(client_of, manager):
    entry = an_entry(manager, default_places=6)
    response = client_of(manager).post(
        ADD_COURSE,
        {
            "catalogue_entry": entry.pk,
            "title": "Curs inventat a la pantalla",
            "starts_on": "2027-06-14",
            "ends_on": "2027-06-15",
            "registration_closes_at": "2027-06-10T20:00",
            "responsible": manager.person_id,
        },
    )
    activity = Activity.objects.get()
    assert response.status_code == 303
    assert (activity.kind, activity.max_places, activity.place) == ("course", 6, None)
    assert activity.price_member_cents == 4500


def test_detail_shows_activity_data_and_no_participant(client_of, manager):
    activity = an_outing(manager, title="Sortida de la fitxa")
    html = main_of(client_of(manager).get(
        reverse("administration:activity_detail", args=[activity.pk])
    ).content.decode())  # fmt: skip
    assert "Sortida de la fitxa" in html and activity.place.name in html
    assert reverse("administration:activity_edit", args=[activity.pk]) in html
    assert "45,00" in html


def test_edit_saves_changes_with_the_previous_value_in_the_audit(client_of, manager):
    activity = an_outing(manager)
    url = reverse("administration:activity_edit", args=[activity.pk])
    client = client_of(manager)
    form = client.get(url).context["form"]
    data = {
        name: value
        for name, value in ((n, form[n].value()) for n in form.fields)
        if value is not None
    }
    data.update(
        title="Títol canviat",
        registration_closes_at="2027-06-10T20:00",
        price_member_cents="45",
        price_non_member_cents="60",
        required_specialities=[],
    )
    data = {k: v for k, v in data.items() if v not in (False, [])}
    response = client.post(url, data)
    assert response.status_code == 303, response.content.decode()[:2000]
    activity.refresh_from_db()
    assert activity.title == "Títol canviat"
    assert entries_of(activity, "activities.activity.updated").filter(field="title").exists()


def test_cancelled_activity_cannot_be_edited(client_of, manager):
    from apps.activities import states

    activity = an_outing(manager)
    states.cancel(activity, by=manager, reason="Mal temps inventat.")
    client = client_of(manager)
    detail = main_of(client.get(
        reverse("administration:activity_detail", args=[activity.pk])
    ).content.decode())  # fmt: skip
    assert reverse("administration:activity_edit", args=[activity.pk]) not in detail
    assert "Mal temps inventat." in detail
