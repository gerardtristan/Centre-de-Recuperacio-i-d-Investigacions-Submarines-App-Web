"""Llocs amb ubicació opcional i centre de busseig nou al moment (R18-05; P-1102, decisió 126;
RN-M02-63). Latitud i longitud, tots dos o cap; si hi són, un enllaç «Obre al mapa» a una pàgina
pública, mai un mapa incrustat. El centre nou es crea amb el servei i el permís del 03 (MT8).
Només dades inventades."""

import html
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue, extensions
from apps.activities.models import Place
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.equipment import places as centre_places
from apps.equipment.models import DiveCentre, PlaceUsualCentre
from conftest import CommittedDataTestCase

from .helpers import a_place, an_outing

R = Role.Code
ADD = reverse("administration:place_add")
MAP = "https://www.openstreetmap.org/?mlat=41.385064&mlon=2.173404#map=14/41.385064/2.173404"
NEW_CENTRE = "equipment_usual_centre__new_centre"
USUAL_CENTRE = "equipment_usual_centre__usual_centre"


def detail(place):
    return reverse("administration:place_detail", args=[place.pk])


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)  # AC22, però només consulta els centres (MT8 «Cons.»)


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)  # AC22 i MT8


# --- El servei: rang, tots dos o cap -------------------------------------------------------------


def make(manager, **fields):
    return catalogue.create_place(by=manager, name="Cala inventada", **fields)


@pytest.mark.django_db
def test_a_place_without_location_keeps_working(manager):
    place = make(manager)
    assert (place.latitude, place.longitude, place.map_url) == (None, None, "")


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("lat", "lon"),
    [("41.385064", "2.173404"), ("-90", "-180"), ("90", "180"), ("0", "0"), ("41,385", "2,17")],
)
def test_valid_coordinates_are_saved_with_six_decimals(manager, lat, lon):
    place = make(manager, latitude=lat, longitude=lon)
    place.refresh_from_db()
    assert place.latitude == Decimal(lat.replace(",", ".")).quantize(Decimal("0.000001"))
    assert place.longitude == Decimal(lon.replace(",", ".")).quantize(Decimal("0.000001"))


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("lat", "lon"),
    [
        ("90.000001", "2"),
        ("-91", "2"),
        ("41", "180.5"),
        ("41", "-181"),
        ("abc", "2"),
        ("NaN", "2"),
        ("41", None),  # un sol camp
        (None, "2"),
    ],
)
def test_out_of_range_or_half_a_location_is_refused(manager, lat, lon):
    with pytest.raises(ValidationError):
        make(manager, latitude=lat, longitude=lon)
    assert not Place.objects.exists()


@pytest.mark.django_db
def test_the_database_also_refuses_a_wrong_location(manager):
    for fields in (
        {"latitude": Decimal("91"), "longitude": Decimal("2")},
        {"latitude": Decimal("41"), "longitude": Decimal("181")},
        {"latitude": Decimal("41")},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            Place.objects.create(name=f"Lloc {fields}", **fields)


@pytest.mark.django_db
def test_changing_the_location_logs_the_previous_value(manager):
    place = make(manager, latitude="41.385064", longitude="2.173404")
    changed = catalogue.update_place(
        place, by=manager, name=place.name, latitude="41.4", longitude="2.2"
    )
    assert changed == ["latitude", "longitude"]
    entries = AuditEntry.objects.filter(action=catalogue.PLACE_UPDATED, field="latitude")
    assert [(e.old_value, e.new_value) for e in entries] == [("41.385064", "41.400000")]


@pytest.mark.django_db
def test_removing_the_location_and_leaving_it_untouched(manager):
    place = make(manager, latitude="41.385064", longitude="2.173404")
    assert catalogue.update_place(place, by=manager, name=place.name, notes="Nota.") == ["notes"]
    place.refresh_from_db()
    assert place.latitude == Decimal("41.385064")  # sense latitud ni longitud: no es toca
    catalogue.update_place(place, by=manager, name=place.name, latitude=None, longitude=None)
    place.refresh_from_db()
    assert (place.latitude, place.longitude) == (None, None)
    last = AuditEntry.objects.filter(action=catalogue.PLACE_UPDATED, field="latitude").last()
    assert (last.old_value, last.new_value) == ("41.385064", None)


@pytest.mark.django_db
def test_half_a_change_of_location_is_refused(manager):
    place = make(manager, latitude="41.385064", longitude="2.173404")
    with pytest.raises(ValidationError):
        catalogue.update_place(place, by=manager, name=place.name, longitude=None)
    place.refresh_from_db()
    assert place.longitude == Decimal("2.173404")


# --- L'enllaç «Obre al mapa» ---------------------------------------------------------------------


@pytest.mark.django_db
def test_the_map_url_is_an_openstreetmap_link(manager):
    assert make(manager, latitude="41.385064", longitude="2.173404").map_url == MAP


@pytest.mark.django_db
def test_the_place_page_has_the_link_and_no_embedded_map(login_as, manager):
    place = make(manager, latitude="41.385064", longitude="2.173404")
    text = html.unescape(login_as(manager, AREA_ADMIN).get(detail(place)).content.decode())
    assert f'href="{MAP}"' in text and 'target="_blank"' in text
    assert 'rel="noopener noreferrer"' in text and "Obre al mapa" in text
    assert "<iframe" not in text and "openstreetmap.org/export" not in text
    assert 'src="https://' not in text and 'src="http://' not in text  # cap script de tercers


@pytest.mark.django_db
def test_the_place_page_has_no_link_without_location(login_as, manager):
    text = login_as(manager, AREA_ADMIN).get(detail(make(manager))).content.decode()
    assert "Obre al mapa" not in text and "Sense ubicació" in text


@pytest.mark.django_db
def test_the_activity_page_links_to_the_map_of_its_place(login_as, manager):
    place = a_place(manager)  # amb preu estàndard: la sortida no necessita cap motiu de preu
    catalogue.update_place(
        place, by=manager, name=place.name, latitude="41.385064", longitude="2.173404"
    )
    outing = an_outing(manager, place=place)
    page = login_as(manager, AREA_ADMIN).get(
        reverse("administration:activity_detail", args=[outing.pk])
    )
    assert f'href="{MAP}"' in html.unescape(page.content.decode())


# --- El formulari ---------------------------------------------------------------------------------


@pytest.mark.django_db
def test_the_form_saves_the_location_with_a_decimal_comma(login_as, manager):
    client = login_as(manager, AREA_ADMIN)
    response = client.post(
        ADD, {"name": "Cala del formulari", "latitude": "41,385064", "longitude": "2.173404"}
    )
    assert response.status_code == 303
    place = Place.objects.get(name="Cala del formulari")
    assert (place.latitude, place.longitude) == (Decimal("41.385064"), Decimal("2.173404"))


@pytest.mark.django_db
@pytest.mark.parametrize(
    "data",
    [
        {"latitude": "91", "longitude": "2"},
        {"latitude": "41", "longitude": "-181"},
        {"latitude": "ben fet", "longitude": "2"},
        {"latitude": "41", "longitude": ""},
    ],
)
def test_the_form_refuses_a_wrong_location_and_saves_nothing(login_as, manager, data):
    response = login_as(manager, AREA_ADMIN).post(ADD, {"name": "Cala rebutjada", **data})
    assert response.status_code == 200 and not Place.objects.exists()


@pytest.mark.django_db
def test_editing_a_place_shows_and_keeps_its_location(login_as, manager):
    place = make(manager, latitude="41.385064", longitude="2.173404")
    client = login_as(manager, AREA_ADMIN)
    page = html.unescape(client.get(detail(place)).content.decode())
    assert 'name="latitude"' in page and "41,385064" in page
    client.post(
        detail(place),
        {"desa_lloc": "1", "name": "Cala nova", "notes": "", "latitude": "41,385064",
         "longitude": "2,173404"},
    )  # fmt: skip
    place.refresh_from_db()
    assert (place.name, place.latitude) == ("Cala nova", Decimal("41.385064"))
    assert not AuditEntry.objects.filter(action=catalogue.PLACE_UPDATED, field="latitude")


# --- Un centre de busseig nou, al moment --------------------------------------------------------


@pytest.mark.django_db
def test_with_the_centres_permission_a_new_centre_is_created_and_made_usual(login_as, admin):
    client = login_as(admin, AREA_ADMIN)
    assert NEW_CENTRE in client.get(ADD).content.decode()
    response = client.post(ADD, {"name": "Cala amb centre", NEW_CENTRE: "  Centre inventat  "})
    assert response.status_code == 303
    centre = DiveCentre.objects.get()
    assert centre.name == "Centre inventat"
    assert centre_places.usual_centre(Place.objects.get()) == centre
    assert AuditEntry.objects.filter(action="equipment.centre_created").count() == 1


@pytest.mark.django_db
def test_without_the_centres_permission_the_field_is_missing_and_the_server_ignores_it(
    login_as, manager
):
    client = login_as(manager, AREA_ADMIN)
    page = client.get(ADD).content.decode()
    assert USUAL_CENTRE in page and NEW_CENTRE not in page
    assert (
        client.post(ADD, {"name": "Cala sense permís", NEW_CENTRE: "Centre colat"}).status_code
        == 303
    )
    assert not DiveCentre.objects.exists()
    assert not PlaceUsualCentre.objects.exists()


@pytest.mark.django_db
def test_the_centre_service_itself_refuses_without_the_permission(manager):
    place = a_place(manager)
    with pytest.raises(Http404):
        centre_places.section_save(place, {"new_centre": "Centre colat"}, manager)
    assert not DiveCentre.objects.exists()


@pytest.mark.django_db
def test_a_centre_and_a_new_one_together_is_refused_and_nothing_is_saved(login_as, admin):
    existing = DiveCentre.objects.create(name="Centre existent")
    response = login_as(admin, AREA_ADMIN).post(
        ADD, {"name": "Cala doble", NEW_CENTRE: "Centre nou", USUAL_CENTRE: existing.pk}
    )
    assert response.status_code == 200 and not Place.objects.exists()
    assert DiveCentre.objects.count() == 1


@pytest.mark.django_db
def test_a_new_centre_with_a_repeated_name_is_refused_and_the_place_is_not_saved(login_as, admin):
    DiveCentre.objects.create(name="Centre repetit")
    response = login_as(admin, AREA_ADMIN).post(
        ADD, {"name": "Cala repetida", NEW_CENTRE: "Centre repetit"}
    )
    assert response.status_code == 200
    assert not Place.objects.exists() and DiveCentre.objects.count() == 1


@pytest.mark.django_db
def test_the_new_centre_field_is_registered_by_the_03_not_the_02(admin, manager):
    section = next(s for s in extensions.place_sections() if s.key == "equipment.usual_centre")
    assert set(section.fields(None, admin)) == {"usual_centre", "new_centre"}
    assert set(section.fields(None, manager)) == {"usual_centre"}


# --- La migració ---------------------------------------------------------------------------------


class TestPlaceLocationMigration(CommittedDataTestCase):
    """La 0032 només afegeix columnes opcionals i restriccions; torna enrere sense perdre llocs."""

    BEFORE = [("activities", "0031_cancellation_texts")]

    @staticmethod
    def columns():
        with connection.cursor() as cursor:
            description = connection.introspection.get_table_description(cursor, "activities_place")
        return {column.name for column in description}

    def test_reversible_and_keeps_the_places(self):
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:
            MigrationExecutor(connection).migrate(self.BEFORE)
            assert not {"latitude", "longitude"} & self.columns()
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO activities_place (name, active, notes, created_at) "
                    "VALUES ('Lloc anterior inventat', true, '', now()) RETURNING id"
                )
                place_id = cursor.fetchone()[0]
        finally:
            MigrationExecutor(connection).migrate(leaves)
        assert {"latitude", "longitude"} <= self.columns()
        place = Place.objects.get(pk=place_id)
        assert (place.name, place.latitude, place.longitude) == (
            "Lloc anterior inventat",
            None,
            None,
        )
