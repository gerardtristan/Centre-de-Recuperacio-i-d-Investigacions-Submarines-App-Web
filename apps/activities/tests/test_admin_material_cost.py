"""Cost de material previst a la fitxa de l'activitat (RN-M09-06; C7; ENC-149): surt sol, es llegeix
i prou, i diu quin cost hi falta. I la migració que treu les columnes. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.core.models import Person, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment.models import ActivityTypicalEquipment, EquipmentType, UsageRate
from conftest import CommittedDataTestCase

from .helpers import TODAY, an_outing, general

R = Role.Code
FIELD = "Cost de material previst"


@pytest.fixture
def activity(make_admin):  # noqa: F811
    """Una sortida seva de dos dies i 12 places: un neoprè (12,50 € el dia) i una llanterna sense
    cap cost posat."""
    manager = make_admin(R.COURSES_MANAGER)
    outing = an_outing(manager, responsible=manager.person)
    suit, torch = (EquipmentType.objects.get(name=name) for name in ("Neoprè", "Llanterna"))
    for kind in (suit, torch):
        ActivityTypicalEquipment.objects.create(
            activity=outing, equipment_type=kind, quantity_per_participant=1
        )
    UsageRate.objects.create(equipment_type=suit, cost_per_day_cents=1250, valid_from=TODAY)
    outing.manager = manager
    return outing


def shown(login_as, account, activity):
    url = reverse("administration:activity_detail", args=[activity.pk])
    client = login_as(account, AREA_ADMIN)
    return client, url, main_of(client.get(url).content.decode())


@pytest.mark.django_db
def test_the_page_shows_the_forecast_and_the_missing_cost(login_as, activity):
    client, url, page = shown(login_as, activity.manager, activity)
    assert FIELD in page and "300,00\xa0€" in page and "Falta el cost de Llanterna." in page
    assert "per a les 12 places" in page
    # Ja no hi ha res per desar ni per recalcular.
    assert "Recalcula" not in page and "Desa el cost previst" not in page
    for data in ({"cost": "18", "note": "x"}, {"recalcula": "700"}):
        assert client.post(url, data).status_code == 404


@pytest.mark.django_db
def test_c7_decides_who_sees_it(login_as, make_admin, activity):  # noqa: F811
    assert FIELD in shown(login_as, make_admin(R.PRESIDENT), activity)[2]
    other = make_admin(R.COURSES_MANAGER)  # C7 només de les seves activitats
    assert FIELD not in shown(login_as, other, activity)[2]


@pytest.mark.django_db
@pytest.mark.parametrize(("status", "seen"), [("done", True), ("closed", False)])
def test_a_closed_activity_has_nothing_to_forecast(login_as, activity, status, seen):
    Activity.objects.filter(pk=activity.pk).update(status=status)
    assert (FIELD in shown(login_as, activity.manager, activity)[2]) is seen


class TestRemoveMaterialCost(CommittedDataTestCase):
    """`activities/0054`: el que es va escriure a mà passa al registre i, enrere, torna."""

    COLUMNS = (
        "material_cost_cents", "standard_material_cost_cents", "material_cost_note",
        "material_cost_outdated", "material_cost_moved",
    )  # fmt: skip

    def migrate(self, name):
        MigrationExecutor(connection).migrate([("activities", name)])
        state = MigrationExecutor(connection).loader.project_state(("activities", name))
        return state.apps.get_model("activities", "Activity").objects

    def test_there_and_back(self):
        department = general().pk
        person = Person.objects.create(first_name="Marta (inventada)", origin="in_person")
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(leaves))
        activities, day = self.migrate("0053_custom_fields"), datetime.date(2027, 3, 6)
        kind = activities.model._meta.get_field("outing_type").related_model.objects.first()

        def create(title, *values):
            return activities.create(
                title=title, kind="activity", starts_on=day, ends_on=day, max_places=4,
                department_id=department, responsible_id=person.pk, payment_window_hours=48,
                place_text="Cala inventada", outing_type=kind, price_member_cents=0,
                price_non_member_cents=0,
                registration_closes_at=datetime.datetime(2027, 3, 1, 12, tzinfo=datetime.UTC),
                **dict(zip(self.COLUMNS, values, strict=False)),
            ).pk  # fmt: skip

        by_hand = {
            create("A mà", 1800, 2500, "Pactat (inventat)", True): (
                1800,
                2500,
                "Pactat (inventat)",
            ),
            create("Zero a mà", 0, 2500): (0, 2500, ""),
            create("Sense estàndard", 900): (900, None, ""),
            create("Igual, amb motiu", 700, 700, "Mirat"): (700, 700, "Mirat"),
        }
        same = create("La còpia de l'estàndard", 2500, 2500, "", True, True)
        empty = create("Sense cost")

        after = self.migrate("0054_remove_material_cost")
        assert not {f.name for f in after.model._meta.fields} & set(self.COLUMNS)
        entries = after.model._meta.apps.get_model("core", "AuditEntry").objects.filter(
            action="activities.activity.material_cost_changed"
        )
        logged = {
            int(e.target_id): (
                e.old_value, e.details["standard_material_cost_cents"], e.reason,
            )
            for e in entries
        }  # fmt: skip
        assert logged == by_hand and entries.count() == 4
        assert {(e.new_value, e.actor_kind, e.target_type) for e in entries} == {
            (None, "system", "activities.activity")
        }

        before = self.migrate("0053_custom_fields")
        found = {pk: tuple(rest) for pk, *rest in before.values_list("pk", *self.COLUMNS)}
        # Es perden els avisos de recalcular i les còpies de l'estàndard que ningú no va canviar.
        assert found == {
            **{pk: (*values, False, False) for pk, values in by_hand.items()},
            same: (None, None, "", False, False),
            empty: (None, None, "", False, False),
        }
