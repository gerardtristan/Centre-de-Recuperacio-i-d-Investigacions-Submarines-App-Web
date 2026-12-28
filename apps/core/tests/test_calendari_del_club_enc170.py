"""ENC-170, part (a1) (decisió 134; VC-81; AJ00-C): el calendari del club, el seu apartat
d'«Ajustos» i el servei que diu si un dia és festiu o tancat. Dates i noms d'exemple."""

import datetime
import importlib

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.core import club_calendar
from apps.core.models import AuditEntry, ClubDay, PermissionMatrixVersion, Role, RolePermission
from apps.core.tests.test_guest_links import admin_client

pytestmark = pytest.mark.django_db
R, K = Role.Code, ClubDay.Kind
D = datetime.date


def url():
    return reverse("administration:settings_section", args=["calendar"])


@pytest.fixture
def secretary(make_admin):
    return make_admin(R.SECRETARY)


def names(start, end):
    return {day: row.name for day, row in club_calendar.between(start, end).items()}


# --- El servei ----------------------------------------------------------------------------------


def test_the_calendar_starts_empty_and_says_why_a_day_is_marked(secretary):
    assert not ClubDay.objects.exists()  # cap festiu escrit al codi
    club_calendar.add([(D(2027, 3, 26), "Divendres Sant")], kind=K.HOLIDAY, by=secretary)
    club_calendar.add([(D(2027, 8, 2), "Vacances")], kind=K.CLOSED, by=secretary)
    assert club_calendar.on(D(2027, 3, 26)).reason == "Festiu: Divendres Sant"
    assert club_calendar.on(D(2027, 8, 2)).reason == "El club tanca: Vacances"
    assert club_calendar.on(D(2027, 3, 27)) is None
    assert club_calendar.on(D(2028, 3, 26)) is None  # no es repeteix


def test_a_yearly_day_repeats_and_29_february_only_in_leap_years(secretary):
    add = club_calendar.add
    add([(D(2027, 12, 25), "Nadal"), (D(2028, 2, 29), "Dia estrany")], kind=K.HOLIDAY,
        yearly=True, by=secretary)  # fmt: skip
    assert names(D(2026, 12, 1), D(2029, 1, 1)) == {
        D(2026, 12, 25): "Nadal", D(2027, 12, 25): "Nadal", D(2028, 2, 29): "Dia estrany",
        D(2028, 12, 25): "Nadal",
    }  # fmt: skip
    # Els dos extrems hi compten.
    assert names(D(2027, 12, 25), D(2027, 12, 25)) == {D(2027, 12, 25): "Nadal"}


def test_the_day_of_that_year_wins_over_the_yearly_one(secretary):
    club_calendar.add([(D(2027, 12, 25), "Nadal d'enguany")], kind=K.CLOSED, by=secretary)
    club_calendar.add([(D(2020, 12, 25), "Nadal")], kind=K.HOLIDAY, yearly=True, by=secretary)
    assert names(D(2026, 12, 25), D(2027, 12, 25)) == {
        D(2026, 12, 25): "Nadal", D(2027, 12, 25): "Nadal d'enguany",
    }  # fmt: skip


def test_an_interval_is_one_query_whatever_its_length(secretary, django_assert_num_queries):
    rows = [(D(2027, month, 1), f"Dia {month}") for month in range(1, 13)]
    club_calendar.add(rows, kind=K.HOLIDAY, by=secretary)
    with django_assert_num_queries(1):
        assert len(club_calendar.between(D(2027, 1, 1), D(2030, 12, 31))) == 12
    with django_assert_num_queries(1):
        club_calendar.on(D(2027, 1, 1))


def test_every_change_is_in_the_activity_log(secretary):
    (day,) = club_calendar.add([(D(2027, 9, 11), "Diada")], kind=K.HOLIDAY, yearly=True,
                               by=secretary)  # fmt: skip
    values = {"date": "2027-09-11", "name": "Diada", "kind": "holiday", "yearly": True}
    pk = day.pk
    club_calendar.remove(pk, by=secretary)
    added, removed = AuditEntry.objects.filter(action__startswith="core.club_day.").order_by("pk")
    assert (added.action, added.new_value, added.actor_account) == (
        "core.club_day.added", values, secretary,
    )  # fmt: skip
    assert (removed.action, removed.old_value, removed.target_id) == (
        "core.club_day.removed", values, str(pk),
    )  # fmt: skip


# --- La llista enganxada ------------------------------------------------------------------------


def test_a_pasted_list_accepts_the_usual_separators(secretary):
    text = "26/03/2027 Divendres Sant\n\n 29-3-2027\tDilluns de  Pasqua \n01/05/2027; 1 de maig\n"
    club_calendar.add_list(text, kind=K.HOLIDAY, by=secretary)
    assert names(D(2027, 1, 1), D(2027, 12, 31)) == {
        D(2027, 3, 26): "Divendres Sant", D(2027, 3, 29): "Dilluns de Pasqua",
        D(2027, 5, 1): "1 de maig",
    }  # fmt: skip


def test_wrong_lines_are_told_one_by_one_and_nothing_is_saved(secretary):
    club_calendar.add([(D(2020, 12, 25), "Nadal")], kind=K.HOLIDAY, yearly=True, by=secretary)
    text = "\n".join([
        "26/03/2027 Divendres Sant",
        "demà festa",
        "31/02/2027 No existeix",
        "25/12/2027 Nadal repetit",
        "26/03/2027 Una altra vegada",
        "24/06/2027",
        f"25/06/2027 {'x' * 81}",
    ])  # fmt: skip
    with pytest.raises(ValidationError) as error:
        club_calendar.add_list(text, kind=K.HOLIDAY, by=secretary)
    messages = error.value.messages
    assert [m.split(":")[0] for m in messages] == [f"Línia {n}" for n in range(2, 8)]
    assert "«demà festa» no s'entén" in messages[0]
    assert "El 25/12/2027 ja hi és: Nadal." in messages[2]
    assert "El 26/03/2027 ja hi és: Divendres Sant." in messages[3]
    assert ClubDay.objects.count() == 1
    with pytest.raises(ValidationError):
        club_calendar.add_list(" \n ", kind=K.HOLIDAY, by=secretary)


@pytest.mark.parametrize("line", [
    "26/03/2027-28/03/2027 Setmana Santa", "26/03/2027 - 28/03 Setmana Santa",
    "26/03/2027 al 28/03/2027 Setmana Santa", "26/03/2027 al 28/03 Setmana Santa",
])  # fmt: skip
def test_a_range_is_not_understood(secretary, line):
    with pytest.raises(ValidationError, match="no s'entén"):
        club_calendar.add_list(line, kind=K.HOLIDAY, by=secretary)
    assert not ClubDay.objects.exists()


def test_a_name_with_a_number_is_not_a_range(secretary):
    club_calendar.add_list("24/06/2027 Final del curs 2026-27", kind=K.CLOSED, by=secretary)
    assert ClubDay.objects.get().name == "Final del curs 2026-27"


@pytest.mark.parametrize("year", ["0207", "2207"])
def test_a_mistyped_year_is_told_in_the_list_and_in_the_form(secretary, year):
    with pytest.raises(ValidationError, match="L'any"):
        club_calendar.add_list(f"26/03/{year} Divendres", kind=K.HOLIDAY, by=secretary)
    data = {"accio": "afegeix", "dia-date": f"{year}-03-26", "dia-name": "Divendres",
            "dia-kind": "holiday"}  # fmt: skip
    response = admin_client(secretary).post(url(), data)
    assert response.status_code == 200 and "L&#x27;any" in response.content.decode()
    assert not ClubDay.objects.exists()


@pytest.mark.parametrize("line", ["26/03/2027" + " " * 20_000 + "x", "26/03/2027 " + "1" * 20_000])
def test_a_huge_line_is_refused_at_once(secretary, line, monkeypatch):
    monkeypatch.setattr(club_calendar, "LINE", None)  # no arriba a l'expressió regular
    with pytest.raises(ValidationError, match="com a màxim 80 caràcters"):
        club_calendar.add_list(line, kind=K.HOLIDAY, by=secretary)


# --- Permisos i pantalla ------------------------------------------------------------------------


def test_only_the_secretary_and_the_administrator_edit(make_admin):
    for role in R.values:
        if role in ("member", "visitor", "guest"):
            continue
        account = make_admin(role)
        allowed = role in (R.SECRETARY, R.ADMINISTRATOR)
        assert club_calendar.can_edit(account) is allowed, role
        assert admin_client(account).get(url()).status_code == (200 if allowed else 404), role


def test_who_only_sees_it_has_no_forms_and_an_attempt_is_logged(make_admin, secretary):
    club_calendar.add([(D(2027, 3, 26), "Divendres Sant")], kind=K.HOLIDAY, by=secretary)
    treasurer = make_admin(R.TREASURER)
    RolePermission.objects.create(
        role=Role.objects.get(code=R.TREASURER), permission_code=club_calendar.PERMISSION,
        scope="read",
    )  # fmt: skip
    client = admin_client(treasurer)
    html = client.get(url()).content.decode()
    assert "Divendres Sant" in html and 'name="accio"' not in html
    for data in ({"accio": "afegeix"}, {"accio": "treu", "dia": ClubDay.objects.get().pk}):
        assert client.post(url(), data).status_code == 404
    assert AuditEntry.objects.filter(action="core.club_day.edit_denied").count() == 2
    with pytest.raises(Http404):
        club_calendar.add_list("01/01/2027 Any Nou", kind=K.HOLIDAY, by=treasurer)
    assert ClubDay.objects.count() == 1


def test_the_screen_adds_pastes_and_removes(secretary):
    client = admin_client(secretary)
    index = client.get(reverse("administration:settings")).content.decode()
    assert f'<a href="{url()}">Calendari del club</a>' in index
    page = client.get(url()).content.decode()
    assert "Encara no hi ha cap dia." in page
    settings = reverse("administration:settings")
    assert f'<a href="{settings}" aria-current="page">' in page  # el menú marca «Ajustos»

    one = {"accio": "afegeix", "dia-date": "24/06/2027", "dia-name": "Sant Joan",
           "dia-kind": "holiday", "dia-yearly": "on"}  # fmt: skip
    assert client.post(url(), one).status_code == 303
    many = {"accio": "llista", "llista-text": "26/03/2027 Divendres Sant", "llista-kind": "closed"}
    assert client.post(url(), many).status_code == 303
    page = client.get(url()).content.decode()
    assert "24/06, cada any" in page and "26/03/2027" in page and "El club tanca" in page

    wrong = client.post(url(), many | {"llista-text": "26/03/2027 Repetit\nres"})
    html = wrong.content.decode()
    assert wrong.status_code == 200 and "Línia 1:" in html and "Línia 2:" in html
    assert "26/03/2027 Repetit" in html  # el que s'ha enganxat no es perd

    day = ClubDay.objects.get(name="Sant Joan")
    assert client.post(url(), {"accio": "treu", "dia": day.pk}).status_code == 303
    assert client.post(url(), {"accio": "treu", "dia": day.pk}).status_code == 404
    assert [d.name for d in ClubDay.objects.all()] == ["Divendres Sant"]


def test_the_migration_reverse_removes_only_its_cells_and_load_is_idempotent():
    migration = importlib.import_module("apps.core.migrations.0136_club_calendar")
    cells = RolePermission.objects.filter(permission_code=migration.CODE)
    total, versions = RolePermission.objects.count(), PermissionMatrixVersion.objects.count()
    assert set(cells.values_list("role__code", "scope")) == {
        ("secretary", "all"), ("administrator", "all"),
    }  # fmt: skip
    migration.unload(django_apps, None)
    assert not cells.exists() and RolePermission.objects.count() == total - 2
    migration.load(django_apps, None)
    migration.load(django_apps, None)
    assert cells.count() == 2 and PermissionMatrixVersion.objects.count() == versions
