# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""Nivells i requisits de la fitxa del catàleg (R18-07; P-1103; RN-M02-64; decisió 126): el nivell
és de la llista de nivells (no text lliure), els requisits (edat mínima, titulació prèvia i
llicència) són camps de la fitxa que l'activitat copia en crear-se, i el text d'abans es conserva
com a nota.
Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities import catalogue
from apps.activities.models import Activity, CertificationLevel, TrainingCatalogueEntry
from apps.core.models import AuditEntry, Department, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import CommittedDataTestCase

from .helpers import a_course, an_entry, general

pytestmark = pytest.mark.django_db

R = Role.Code
LIST = reverse("administration:catalogue")
ADD_COURSE = reverse("administration:activity_course_add")


def detail(entry):
    return reverse("administration:catalogue_entry", args=[entry.pk])


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def client_of(login_as):
    return lambda account: login_as(account, AREA_ADMIN)


@pytest.fixture
def levels(manager):
    return [
        catalogue.create_level(by=manager, name=f"Nivell inventat {n}", rank=n * 10)
        for n in (1, 2, 3)
    ]


# --- El nivell de la fitxa és de la llista ----------------------------------------------------


def test_an_entry_takes_its_level_from_the_list_and_never_free_text(manager, levels):
    entry = an_entry(manager, level=levels[0], level_note="Nota meva")
    assert (entry.level, entry.level_note) == (levels[0], "Nota meva")
    for wrong in ("Bussejador 1 estrella", 7):
        with pytest.raises(ValidationError, match="llista de nivells"):
            an_entry(manager, level=wrong)
        with pytest.raises(ValidationError, match="llista de nivells"):
            an_entry(manager, min_level=wrong)
        with pytest.raises(ValidationError, match="llista de nivells"):
            catalogue.update_entry(entry, by=manager, level=wrong)


def test_a_deactivated_level_cannot_be_chosen_but_the_entry_keeps_it(manager, levels):
    entry = an_entry(manager, level=levels[0], min_level=levels[1])
    catalogue.set_active(levels[0], False, by=manager)
    catalogue.set_active(levels[1], False, by=manager)
    with pytest.raises(ValidationError, match="desactivat"):
        an_entry(manager, level=levels[0])
    with pytest.raises(ValidationError, match="desactivat"):
        an_entry(manager, min_level=levels[1])
    # La fitxa ho conserva i es pot desar sense canviar-ho (només es canvia la descripció).
    entry.refresh_from_db()
    catalogue.update_entry(entry, by=manager, level=levels[0], description="Nova descripció.")
    entry.refresh_from_db()
    assert (entry.level, entry.min_level) == (levels[0], levels[1])


def test_changing_the_level_and_the_requirements_is_logged_with_the_old_value(manager, levels):
    entry = an_entry(manager, level=levels[0], min_age=14)
    changed = catalogue.update_entry(
        entry, by=manager, level=levels[1], min_level=levels[0], licence_required=True,
        min_age=16,
    )  # fmt: skip
    assert changed == ["level", "licence_required", "min_age", "min_level"]
    row = AuditEntry.objects.get(action=catalogue.ENTRY_UPDATED, field="level")
    assert (row.old_value, row.new_value) == (levels[0].pk, levels[1].pk)


# --- Els requisits de la fitxa són els que l'activitat ja valida --------------------------------


def test_an_entry_stores_the_three_requirements_and_the_old_text_as_a_note(manager, levels):
    entry = an_entry(
        manager, min_age=14, min_level=levels[0], licence_required=True,
        requirements="Certificat d'aptitud presentat (text antic inventat).",
    )  # fmt: skip
    entry.refresh_from_db()
    assert (entry.min_age, entry.min_level, entry.licence_required) == (14, levels[0], True)
    assert entry.requirements.startswith("Certificat d'aptitud")
    plain = an_entry(manager)
    assert (plain.min_age, plain.min_level, plain.licence_required) == (None, None, False)


def test_a_course_copies_the_requirements_of_its_entry(manager, levels):
    entry = an_entry(manager, min_age=14, min_level=levels[1], licence_required=True)
    course = a_course(manager, entry)
    assert (course.min_age, course.min_level, course.licence_required) == (14, levels[1], True)
    # El que es dona expressament guanya; la còpia no torna al catàleg.
    other = a_course(manager, entry, min_age=18, min_level=levels[2], licence_required=False)
    assert (other.min_age, other.min_level, other.licence_required) == (18, levels[2], False)
    catalogue.update_entry(entry, by=manager, min_age=None, min_level=None, licence_required=False)
    course.refresh_from_db()
    assert (course.min_age, course.min_level, course.licence_required) == (14, levels[1], True)
    entry.refresh_from_db()
    bare = a_course(manager, entry)
    assert (bare.min_age, bare.min_level, bare.licence_required) == (None, None, False)


def test_a_course_from_an_entry_whose_level_was_deactivated_says_why(manager, levels):
    entry = an_entry(manager, min_level=levels[0])
    catalogue.set_active(levels[0], False, by=manager)
    with pytest.raises(ValidationError, match="fitxa del catàleg"):
        a_course(manager, entry)
    assert not Activity.objects.exists()


def test_the_course_form_left_blank_copies_the_entry(client_of, manager, levels):
    entry = an_entry(manager, min_age=14, min_level=levels[1], licence_required=True)
    data = {
        "catalogue_entry": entry.pk, "title": "Curs inventat de pantalla",
        "starts_on": "2027-06-14", "ends_on": "2027-06-15",
        "registration_closes_at": "2027-06-10T20:00", "responsible": manager.person_id,
    }  # fmt: skip
    assert client_of(manager).post(ADD_COURSE, data).status_code == 303
    course = Activity.objects.get()
    assert (course.min_age, course.min_level, course.licence_required) == (14, levels[1], True)
    page = client_of(manager).get(ADD_COURSE).content.decode()
    assert page.count("es copia de la fitxa del catàleg") >= 3  # edat, nivell i llicència


# --- Les pantalles ---------------------------------------------------------------------------


def test_the_entry_screen_offers_the_list_of_levels_and_saves_the_requirements(
    client_of, manager, levels
):
    catalogue.set_active(levels[2], False, by=manager)
    entry = an_entry(manager)
    client = client_of(manager)
    form = client.get(detail(entry)).context["entry_form"]
    for name in ("level", "min_level", "instructor_level"):
        assert list(form.fields[name].queryset) == levels[:2]  # actius, per ordre
    data = {
        "desa_fitxa": "1", "name": entry.name, "level": levels[0].pk, "level_note": "",
        "description": "", "default_places": "8", "department": general().pk,
        "default_requirements_mode": "", "min_age": "16", "min_level": levels[0].pk,
        "licence_required": "on", "requirements": "Una nota inventada.",
        "instructor_level": levels[1].pk,
    }  # fmt: skip
    assert client.post(detail(entry), data).status_code == 303
    entry.refresh_from_db()
    assert entry.instructor_level == levels[1]  # P-1384 (decisió 142)
    assert (entry.level, entry.min_age, entry.min_level, entry.licence_required) == (
        levels[0], 16, levels[0], True,
    )  # fmt: skip
    assert entry.requirements == "Una nota inventada."
    # Un nivell desactivat que no és el de la fitxa no s'accepta ni forçant el formulari.
    response = client.post(detail(entry), {**data, "level": levels[2].pk})
    assert response.status_code == 200


def test_the_list_of_levels_is_edited_on_the_catalogue_page_with_ac6(
    client_of, make_admin, manager
):
    client = client_of(manager)
    response = client.post(LIST, {"nivell-name": "Bussejador inventat 1", "nivell-rank": "15",
                                  "nou_nivell": "1"})  # fmt: skip
    assert response.status_code == 303
    level = CertificationLevel.objects.get(name="Bussejador inventat 1")
    assert level.rank == 15 and level.active
    assert AuditEntry.objects.filter(action=catalogue.LEVEL_CREATED).count() == 1
    assert "Bussejador inventat 1" in client.get(LIST).content.decode()
    # Una regla que no es compleix surt al formulari: el mateix ordre no es repeteix.
    repeated = client.post(
        LIST, {"nivell-name": "Un altre", "nivell-rank": "15", "nou_nivell": "1"}
    )
    assert (
        repeated.status_code == 200
        and "Ja hi ha un nivell amb aquest ordre" in repeated.content.decode()
    )
    assert not CertificationLevel.objects.filter(name="Un altre").exists()
    client.post(LIST, {"classe": "nivell", "id": level.pk, "actiu": "0"})
    level.refresh_from_db()
    assert not level.active
    # Sense AC6, res no canvia.
    other = client_of(make_admin(R.EQUIPMENT_MANAGER))
    assert other.post(LIST, {"nivell-name": "Intrús", "nivell-rank": "99", "nou_nivell": "1"}
                      ).status_code == 404  # fmt: skip
    assert other.post(LIST, {"classe": "nivell", "id": level.pk, "actiu": "1"}).status_code == 404
    level.refresh_from_db()
    assert not level.active and not CertificationLevel.objects.filter(name="Intrús").exists()


# --- El text d'abans es conserva (migració 0032) -----------------------------------------------


class TestFreeTextBecomesANote(CommittedDataTestCase):
    """La migració deixa el text de `level` a `level_note` (i lliga la fitxa al nivell que es diu
    igual) i torna enrere sense perdre'l."""

    BEFORE = [("activities", "0031_cancellation_texts")]

    def test_no_value_is_lost_forwards_or_backwards(self):
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        general_id = Department.objects.get(name=Department.GENERAL).pk
        try:
            executor = MigrationExecutor(connection)
            executor.migrate(self.BEFORE)
            old = executor.loader.project_state(self.BEFORE).apps
            Level, Entry = (old.get_model("activities", n) for n in (
                "CertificationLevel", "TrainingCatalogueEntry"))  # fmt: skip
            Level.objects.create(name="Bussejador Inventat 1", rank=10, active=True)
            rows = {}
            for key, text in (("match", " bussejador inventat 1 "), ("free", "Només per a majors"),
                              ("empty", "")):  # fmt: skip
                rows[key] = Entry.objects.create(
                    kind="course", name=f"Curs {key}", level=text,
                    requirements="Requisits antics inventats", default_places=6,
                    price_member_cents=100, price_non_member_cents=200, department_id=general_id,
                ).pk  # fmt: skip
        finally:
            MigrationExecutor(connection).migrate(leaves)
        match, free, empty = (TrainingCatalogueEntry.objects.get(pk=rows[k]) for k in rows)
        assert match.level.name == "Bussejador Inventat 1" and match.level_note.strip()
        assert (free.level, free.level_note) == (None, "Només per a majors")
        assert (empty.level, empty.level_note) == (None, "")
        assert all(e.requirements == "Requisits antics inventats" for e in (match, free, empty))
        assert not any(e.licence_required or e.min_level or e.min_age for e in (match, free, empty))
        # Un nivell triat després i sense nota torna al text en desfer la migració.
        TrainingCatalogueEntry.objects.filter(pk=empty.pk).update(level=match.level)
        try:
            MigrationExecutor(connection).migrate(self.BEFORE)
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT name, level, requirements FROM activities_trainingcatalogueentry "
                    "WHERE id = ANY(%s) ORDER BY id", [list(rows.values())],
                )  # fmt: skip
                saved = cursor.fetchall()
        finally:
            MigrationExecutor(connection).migrate(leaves)
        assert saved == [
            ("Curs match", " bussejador inventat 1 ", "Requisits antics inventats"),
            ("Curs free", "Només per a majors", "Requisits antics inventats"),
            ("Curs empty", "Bussejador Inventat 1", "Requisits antics inventats"),
        ]
