"""ENC-164 (decisió 134; RN-M02-71): definir les dades pròpies del club, al catàleg (AC6). Només
dades inventades."""

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.http import Http404
from django.urls import reverse

from apps.activities import catalogue, custom_fields
from apps.activities.models import CustomField, CustomFieldValue
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from conftest import CommittedDataTestCase

from .helpers import an_outing, cleaning, outing_type
from .test_environment import manager  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
PAGE = reverse("administration:catalogue", kwargs={"vista": "dades"})
SURFACE = {"name": "Superfície netejada", "kind": "number", "unit": "m²", "shown_in": "results"}
WATER = {
    "name": "Transparència de l'aigua", "kind": "choice", "options": "Bona\n Regular \n\nBona",
    "shown_in": "results",
}  # fmt: skip


def a_field(by, **data):
    return custom_fields.create(by=by, **SURFACE | data)


def change(field, by, **data):
    kept = {name: getattr(field, name) for name in custom_fields.FIELDS}
    kept |= {name: list(getattr(field, name).all()) for name in ("outing_types", "subtypes")}
    changed = custom_fields.update(field, by=by, **kept | data)
    field.refresh_from_db()
    return changed


def a_value(field, by, **column):
    return CustomFieldValue.objects.create(field=field, activity=an_outing(by), **column)


def log(field, action=catalogue.ENTRY_UPDATED):
    rows = AuditEntry.objects.filter(
        target_type="activities.customfield", target_id=str(field.pk), action=action
    )
    return {row.field: (row.old_value, row.new_value) for row in rows}


def test_the_catalogue_page_creates_changes_and_deactivates(manager):  # noqa: F811
    client = admin_client(manager)
    page = main_of(client.get(PAGE).content.decode())
    assert "Encara no hi ha cap camp" in page
    assert "Cap dada de salut ni de persones concretes" in page  # criteri dels límits
    kind = outing_type("Sortida de medi ambient")
    data = {**SURFACE, "order": "2", "required": "on", "help_text": "Mesurada amb la corda.",
            "outing_types": [kind.pk], "subtypes": [cleaning().pk]}  # fmt: skip
    assert client.post(PAGE, data)["Location"] == PAGE
    field = CustomField.objects.get()
    assert (field.name, field.unit, field.required, field.order) == (data["name"], "m²", True, 2)
    assert list(field.outing_types.all()) == [kind] and list(field.subtypes.all()) == [cleaning()]
    assert "" in log(field, catalogue.TYPE_CREATED)

    edit = f"{PAGE}?camp={field.pk}"
    assert f"Canvia «{field.name}»" in client.get(edit).content.decode()
    data |= {"name": "Fons netejat", "required": "", "outing_types": []}
    assert client.post(edit, data).status_code == 303
    assert log(field) == {
        "name": ("Superfície netejada", "Fons netejat"), "required": (True, False),
        "outing_types": ([kind.pk], []),
    }  # fmt: skip
    assert client.post(PAGE, {"id": field.pk, "actiu": "0"}).status_code == 303
    field.refresh_from_db()
    assert not field.active and log(field, catalogue.ACTIVE_CHANGED) == {"active": (True, False)}


def test_a_rule_is_said_on_the_form_and_saves_nothing(manager):  # noqa: F811
    client = admin_client(manager)
    page = client.post(PAGE, {**SURFACE, "kind": "text", "order": "0"}).content.decode()
    assert "Només un nombre porta unitat." in page and 'value="m²"' in page
    assert client.post(PAGE, {"name": ""}).status_code == 200
    assert client.get(f"{PAGE}?camp=99999").status_code == 404
    assert not CustomField.objects.exists()


@pytest.mark.parametrize("role", [Role.Code.INSTRUCTOR, Role.Code.SECRETARY, Role.Code.BOARD])
def test_without_ac6_there_is_no_page_nor_service(make_admin, manager, role):  # noqa: F811
    field, other = a_field(manager), make_admin(role)
    client = admin_client(other)
    assert client.get(PAGE).status_code == 404
    assert client.post(PAGE, {"id": field.pk, "actiu": "0"}).status_code == 404
    for call in (
        lambda: a_field(other, name="Un altre"),
        lambda: change(field, other, name="Un altre"),
        lambda: catalogue.set_active(field, False, by=other),
    ):
        with pytest.raises(Http404):
            call()
    field.refresh_from_db()
    assert field.active and field.name == SURFACE["name"]


@pytest.mark.parametrize(
    "wrong",
    [
        {"name": " "},
        {"kind": "text"},  # amb unitat
        {"kind": "euros"},  # la seva unitat és sempre l'euro
        {"kind": "json", "unit": ""},
        {"shown_in": "web"},
        {"options": "Bona"},  # un nombre no té opcions
        {"kind": "choices", "unit": ""},  # una llista sense opcions
        {"shown_in": "activity", "required": True},  # P-1344
    ],
)
def test_a_definition_that_makes_no_sense_is_refused(manager, wrong):  # noqa: F811
    with pytest.raises(ValidationError):
        a_field(manager, **wrong)
    field = a_field(manager)
    with pytest.raises(ValidationError):
        change(field, manager, **wrong)
    assert CustomField.objects.count() == 1


@pytest.mark.parametrize("order", [32768, -1])
def test_an_order_that_does_not_fit_is_refused(manager, order):  # noqa: F811
    field, client = a_field(manager), admin_client(manager)
    with pytest.raises(ValidationError, match="32767"):
        a_field(manager, name="Un altre", order=order)
    with pytest.raises(ValidationError, match="32767"):
        change(field, manager, order=order)
    data = {**SURFACE, "name": "Un altre", "order": "32768"}
    for url in (PAGE, f"{PAGE}?camp={field.pk}"):
        response = client.post(url, data)
        assert response.status_code == 200 and "32767" in response.content.decode()
    assert change(field, manager, order=32767) == ["order"]


def test_two_fields_cannot_have_the_same_name(manager):  # noqa: F811
    a_field(manager)
    other = a_field(manager, name="Hores")
    with pytest.raises(ValidationError, match="aquest nom"):
        a_field(manager)
    with pytest.raises(ValidationError, match="aquest nom"):
        change(other, manager, name=SURFACE["name"])


def test_criteria_2_and_4_with_values_only_what_it_means_is_fixed(manager):  # noqa: F811
    """El nom canvia sense perdre res; el tipus, la unitat i on surt, no (P-1343)."""
    field = a_field(manager)
    assert change(field, manager, unit="ha") == ["unit"]  # encara sense valors
    value = a_value(field, manager, number=12)
    wrongs = ({"kind": "text", "unit": ""}, {"unit": "m²"}, {"shown_in": "activity"})
    for wrong in wrongs:
        with pytest.raises(ValidationError, match="ja té valors"):
            change(field, manager, **wrong)
    assert change(field, manager, name="Fons net", required=True) == ["name", "required"]
    value.refresh_from_db()
    assert value.number == 12 and value.field.name == "Fons net"
    client = admin_client(manager)
    url = f"{PAGE}?camp={field.pk}"
    assert client.get(url).content.decode().count("Ja té valors: no es pot canviar.") == 3
    data = {"name": "Fons", "kind": "text", "unit": "", "shown_in": "activity", "order": "0"}
    assert client.post(url, data).status_code == 303  # el que està bloquejat no es llegeix
    field.refresh_from_db()
    assert (field.name, field.kind, field.unit, field.shown_in) == (
        "Fons", "number", "ha", "results",
    )  # fmt: skip


def test_an_option_that_was_chosen_cannot_be_taken_out(manager):  # noqa: F811
    field = a_field(manager, unit="", **WATER)
    assert field.options == "Bona\nRegular"
    a_value(field, manager, text="Bona")
    with pytest.raises(ValidationError, match="Bona"):
        change(field, manager, options="Dolenta")
    assert change(field, manager, options="Dolenta\nBona") == ["options"]


def test_a_value_is_in_one_column_and_once(manager):  # noqa: F811
    field = a_field(manager)
    first = a_value(field, manager, number=0)
    for wrong in ({}, {"number": 1, "text": "x"}, {"cents": 1, "number": 1}):
        with pytest.raises(IntegrityError), transaction.atomic():
            a_value(field, manager, **wrong)
    with pytest.raises(IntegrityError), transaction.atomic():
        CustomFieldValue.objects.create(field=field, activity=first.activity, number=2)


class TestTheMigrationGoesBack(CommittedDataTestCase):
    def test_there_and_back(self):
        def tables():
            return {t for t in connection.introspection.table_names() if "customfield" in t}

        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        before = tables()
        try:
            MigrationExecutor(connection).migrate([("activities", "0052_activity_comments")])
            assert len(before) == 4 and not tables()
        finally:
            MigrationExecutor(connection).migrate(leaves)
        assert tables() == before
