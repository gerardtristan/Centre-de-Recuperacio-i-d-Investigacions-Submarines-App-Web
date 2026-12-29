"""R18-06 (P-1100; RN-M02-61, 39, 40 i 42; RN-AJ-03 i RN-AJ-04): el preu base per sortida del centre
de busseig, tercer nivell del preu estàndard d'una sortida, i la pantalla que el canvia. Només
dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue, services
from apps.activities.models import Activity
from apps.activities.tests.helpers import TODAY, a_place, an_outing, common_data, outing_type
from apps.core.business_settings import EMAIL_TEMPLATE
from apps.core.models import AppendOnlyError, AuditEntry, OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import centre_prices, places
from apps.equipment.models import CentrePrice, DiveCentre

pytestmark = pytest.mark.django_db
R = Role.Code
TOMORROW = TODAY + datetime.timedelta(days=1)
URL = reverse("administration:equipment_centre_prices")


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)  # AC21 i AC22


@pytest.fixture
def treasurer(make_admin):  # noqa: F811
    account = make_admin(R.TREASURER)
    account.notification_email = "tresorer@example.org"
    account.save()
    return account


@pytest.fixture
def centre():
    return DiveCentre.objects.create(name="Centre A")


def base(
    centre,
    by,
    member=4500,
    non_member=5200,
    valid_from=TODAY,
    note="Preu base inventat.",
    today=TODAY,
):
    return centre_prices.set_price(
        centre,
        by=by,
        price_member_cents=member,
        price_non_member_cents=non_member,
        valid_from=valid_from,
        note=note,
        today=today,
    )


def place_of(manager, centre, prices=None):
    place = a_place(manager, prices=prices)
    places.set_usual_centre(place, centre, by=manager)
    return place


def prices_of(activity):
    return (
        activity.price_member_cents,
        activity.price_non_member_cents,
        activity.standard_price_member_cents,
        activity.standard_price_non_member_cents,
    )


# --- RN-M02-61: els tres nivells ----------------------------------------------------------------


def test_a_place_without_price_copies_the_base_price_of_its_centre(manager, centre):
    base(centre, manager, 4500, 5200)
    activity = an_outing(manager, place=place_of(manager, centre))
    assert prices_of(activity) == (4500, 5200, 4500, 5200)


def test_the_place_price_wins_over_the_centre_base_price(manager, centre):
    base(centre, manager, 4500, 5200)
    activity = an_outing(manager, place=place_of(manager, centre, prices=(4000, 5500)))
    assert prices_of(activity) == (4000, 5500, 4000, 5500)


def test_the_activity_price_wins_over_both_and_needs_its_note(manager, centre):
    base(centre, manager)
    place = place_of(manager, centre)
    with pytest.raises(ValidationError):  # RN-M02-41: difereix de la còpia estàndard
        an_outing(manager, place=place, price_member_cents=3000, price_non_member_cents=4000)
    activity = an_outing(
        manager, place=place, price_member_cents=3000, price_non_member_cents=4000,
        price_override_note="Preu de promoció inventat.",
    )  # fmt: skip
    assert prices_of(activity) == (3000, 4000, 4500, 5200)


def test_without_any_level_the_copy_stays_empty_as_before(manager, centre):
    place = place_of(manager, centre)  # el centre no té preu base
    with pytest.raises(ValidationError):  # no hi ha res a copiar i el responsable no n'ha posat
        an_outing(manager, place=place)
    activity = an_outing(manager, place=place, price_member_cents=3500, price_non_member_cents=4500)
    assert prices_of(activity) == (3500, 4500, None, None)
    # Un lloc sense centre habitual tampoc no en té.
    assert catalogue.standard_price_on(a_place(manager, prices=None), TODAY) is None


def test_the_base_price_applies_from_its_date_and_never_before(manager, centre):
    base(centre, manager, 4500, 5200)
    base(centre, manager, 5000, 5200, valid_from=TOMORROW)
    place = place_of(manager, centre)
    assert catalogue.standard_price_on(place, TODAY).price_member_cents == 4500
    assert catalogue.standard_price_on(place, TOMORROW).price_member_cents == 5000
    assert catalogue.standard_price_on(place, TODAY - datetime.timedelta(days=1)) is None
    activity = services.create_outing(
        by=manager,
        today=TOMORROW,
        outing_type=outing_type(),
        **common_data(place=place, max_places=9),
    )
    assert prices_of(activity)[2] == 5000


def test_a_change_does_not_touch_the_activities_already_created(manager, centre):
    place = place_of(manager, centre)
    base(centre, manager, 4500, 5200)
    before = an_outing(manager, place=place)
    base(centre, manager, 5000, 5800)  # vigent des d'avui, després de crear l'activitat
    after = an_outing(manager, place=place)
    before.refresh_from_db()
    assert prices_of(before) == (4500, 5200, 4500, 5200)  # RN-M02-42, en qualsevol estat
    assert prices_of(after) == (5000, 5800, 5000, 5800)


def test_an_inactive_centre_does_not_offer_its_base_price(manager, centre):
    base(centre, manager)
    place = place_of(manager, centre)
    DiveCentre.objects.filter(pk=centre.pk).update(active=False)
    assert catalogue.standard_price_on(place, TODAY) is None


def test_a_draft_that_changes_place_takes_the_new_standard(manager, centre):
    base(centre, manager, 4500, 5200)
    activity = an_outing(manager, place=a_place(manager, prices=(4000, 5500)))
    services.update_activity(activity, by=manager, today=TODAY, place=place_of(manager, centre))
    activity.refresh_from_db()
    assert prices_of(activity) == (4500, 5200, 4500, 5200)


# --- RN-M02-39 i RN-AJ-03: versions amb data, nota, registre i avís -----------------------------


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"note": "  "}, "motiu"),
        ({"valid_from": TODAY - datetime.timedelta(days=1)}, "anterior a avui"),
        ({"member": -1}, "cèntims"),
        ({"non_member": 52.5}, "cèntims"),
        ({"member": True}, "cèntims"),
        ({"member": 4500, "non_member": 5200}, "mateix"),
    ],
)
def test_wrong_changes_are_rejected_and_save_nothing(manager, centre, fields, message):
    base(centre, manager, 4500, 5200)
    request = {"member": 5000, "non_member": 5200, "valid_from": TODAY, "note": "Nota.", **fields}
    with pytest.raises(ValidationError) as error:
        base(centre, manager, **request)
    assert message in " ".join(error.value.messages)
    assert CentrePrice.objects.count() == 1


def test_a_change_goes_to_the_log_with_the_previous_value(manager, centre):
    base(centre, manager, 4500, 5200)
    base(centre, manager, 5000, 5200, valid_from=TOMORROW, note="Puja (nota inventada).")
    changes = {
        (e.field, e.old_value, e.new_value, e.reason)
        for e in AuditEntry.objects.filter(action=centre_prices.CHANGED)
    }
    assert ("price_member_cents", None, 4500, "Preu base inventat.") in changes
    assert ("price_member_cents", 4500, 5000, "Puja (nota inventada).") in changes
    assert not any(old == new for _, old, new, _ in changes)  # el no soci no ha canviat


def test_a_change_sends_one_notice_to_the_treasurer(manager, treasurer, centre):
    base(centre, manager, 4500, 5200)
    base(centre, manager, 5000, 5200, valid_from=TOMORROW, note="Puja (nota inventada).")
    emails = OutgoingEmail.objects.filter(template=EMAIL_TEMPLATE).order_by("pk")
    assert [e.to_address for e in emails] == ["tresorer@example.org"] * 2  # un per canvi
    body = emails.last().body_text
    assert "Centre A" in body and "45,00\xa0€" in body and "50,00\xa0€" in body
    assert "Puja (nota inventada)." in body


def test_base_prices_are_append_only(manager, centre):
    price = base(centre, manager)
    price.price_member_cents = 1
    with pytest.raises(AppendOnlyError):
        price.save()
    with pytest.raises(AppendOnlyError):
        price.delete()
    with pytest.raises(AppendOnlyError):
        CentrePrice.objects.all().update(price_member_cents=1)


def test_an_inactive_centre_gets_no_new_price(manager, centre):
    DiveCentre.objects.filter(pk=centre.pk).update(active=False)
    with pytest.raises(ValidationError):
        base(centre, manager)


# --- Permisos: AC21 per veure, AC22 per canviar; sense, «no trobat» -----------------------------


@pytest.mark.parametrize("role", [R.SECRETARY, R.EQUIPMENT_MANAGER, R.BOARD, R.INSTRUCTOR, None])
def test_without_ac22_the_service_is_not_found(make_admin, centre, role):  # noqa: F811
    with pytest.raises(Http404):
        base(centre, make_admin(*([role] if role else [])))
    assert not CentrePrice.objects.exists()


@pytest.mark.parametrize("role", [R.TREASURER, R.ADMINISTRATOR, R.PRESIDENT, R.COURSES_MANAGER])
def test_ac22_holders_change_it(make_admin, centre, role):  # noqa: F811
    assert base(centre, make_admin(role)).price_member_cents == 4500


def test_only_ac21_sees_the_rows(make_admin, manager, centre):  # noqa: F811
    base(centre, manager)
    viewer = make_admin(R.EQUIPMENT_MANAGER)  # AC21, sense AC22
    [row] = centre_prices.rows(viewer=viewer, today=TODAY)
    assert (row["centre"], row["current"].price_member_cents) == (centre, 4500)
    with pytest.raises(Http404):
        centre_prices.rows(viewer=make_admin(R.INSTRUCTOR))


# --- La pantalla --------------------------------------------------------------------------------


def screen_post(**fields):
    data = {
        "price_member_cents": "45,00",
        "price_non_member_cents": "52",
        "valid_from": timezone.localdate().isoformat(),
        "note": "Preu base inventat.",
        **fields,
    }
    return {k: v for k, v in data.items() if v is not None}


def test_the_screen_lists_the_centres_with_their_price_and_history(login_as, manager, centre):
    today = timezone.localdate()
    base(centre, manager, 4500, 5200, valid_from=today, today=today)
    html = login_as(manager, AREA_ADMIN).get(URL).content.decode()
    assert "Centre A" in html and "45,00\xa0€" in html and "52,00\xa0€" in html
    assert 'name="centre"' in html  # AC22: el formulari


def test_with_ac21_and_without_ac22_there_is_no_form_and_an_attempt_is_logged(
    login_as,
    make_admin,  # noqa: F811
    centre,
):
    client = login_as(make_admin(R.EQUIPMENT_MANAGER), AREA_ADMIN)
    response = client.get(URL)
    assert response.status_code == 200 and 'name="centre"' not in response.content.decode()
    assert client.post(URL, screen_post(centre=centre.pk)).status_code == 404
    assert not CentrePrice.objects.exists()
    assert AuditEntry.objects.filter(action=centre_prices.EDIT_DENIED).count() == 1


def test_without_ac21_the_screen_is_not_found(login_as, make_admin, centre):  # noqa: F811
    client = login_as(make_admin(R.INSTRUCTOR), AREA_ADMIN)
    assert client.get(URL).status_code == 404
    assert client.post(URL, screen_post(centre=centre.pk)).status_code == 404
    assert not CentrePrice.objects.exists()


def test_the_screen_saves_a_price_with_notice_and_rejects_a_missing_note(
    login_as, manager, treasurer, centre
):
    client = login_as(manager, AREA_ADMIN)
    assert client.post(URL, screen_post(centre=centre.pk, note="")).status_code == 200
    assert not CentrePrice.objects.exists()
    response = client.post(URL, screen_post(centre=centre.pk))
    assert response.status_code == 302 and response["Location"] == URL
    price = CentrePrice.objects.get()
    assert (price.price_member_cents, price.price_non_member_cents) == (4500, 5200)
    assert OutgoingEmail.objects.filter(to_address="tresorer@example.org").count() == 1
    assert "Preu base desat" in client.get(URL).content.decode()


def test_the_activity_form_accepts_a_place_whose_price_comes_from_the_centre(
    login_as, manager, centre
):
    today = timezone.localdate()
    centre_prices.set_price(
        centre, by=manager, price_member_cents=4500, price_non_member_cents=5200,
        valid_from=today, note="Preu base inventat.", today=today,
    )  # fmt: skip
    place = place_of(manager, centre)
    data = {
        "outing_type": outing_type().pk,
        "title": "Sortida inventada",
        "starts_on": "2027-06-14",
        "ends_on": "2027-06-14",
        "place": place.pk,
        "registration_closes_at": "2027-06-10T20:00",
        "max_places": "12",
        "responsible": manager.person_id,
    }
    client = login_as(manager, AREA_ADMIN)
    add = reverse("administration:activity_outing_add")
    asked = {"camps_de": "", "outing_type": outing_type().pk}  # triar el tipus
    page = client.post(add, asked).content.decode()
    assert "estàndard: 45,00\xa0€ soci, 52,00\xa0€ no soci" in page
    response = client.post(add, data)
    assert response.status_code == 303, response.content.decode()
    assert prices_of(Activity.objects.get()) == (4500, 5200, 4500, 5200)
