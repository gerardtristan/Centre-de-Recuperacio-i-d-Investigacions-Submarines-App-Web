"""ENC-148: la migració de les plantilles de material típic a llistes, endavant i enrere, amb dades
(criteri 5: cap activitat no perd cap línia). Només dades inventades."""

import datetime

from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.activities.tests.helpers import general
from apps.core.models import Person
from conftest import CommittedDataTestCase

BEFORE = [("equipment", "0015_item_import_batch")]
AFTER = [("equipment", "0016_equipment_lists")]
MONEY = {"price_member_cents": 0, "price_non_member_cents": 0}


ACTIVITIES = ("activities", "0054_remove_material_cost")  # els models del 02, tal com són aleshores


def _migrate(target):
    MigrationExecutor(connection).migrate(target)
    return MigrationExecutor(connection).loader.project_state([*target, ACTIVITIES]).apps


class TestTemplatesToLists(CommittedDataTestCase):
    def setUp(self):
        super().setUp()
        self.department = general().pk
        self.manager = Person.objects.create(first_name="Marta (inventada)", origin="in_person").pk
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(leaves))
        self.apps = _migrate(BEFORE)
        self.kinds = dict(self.model("EquipmentType").values_list("name", "pk"))

    def model(self, name, app="equipment"):
        return self.apps.get_model(app, name).objects

    def outing_type(self, name, **values):
        return self.model("OutingType", "activities").create(
            name=name, default_department_id=self.department, **values
        )

    def entry(self, name, kind="course", **values):
        return self.model("TrainingCatalogueEntry", "activities").create(
            name=name, kind=kind, default_places=4, department_id=self.department, **MONEY, **values
        )

    def activity(self, title, status="open", **owner):
        day = datetime.date(2027, 3, 6)
        return self.model("Activity", "activities").create(
            title=title, status=status, starts_on=day, ends_on=day, max_places=4,
            department_id=self.department, responsible_id=self.manager, payment_window_hours=48,
            place_text="Cala inventada", cancellation_reason="Mala mar (inventada)",
            registration_closes_at=datetime.datetime(2027, 3, 1, 12, tzinfo=datetime.UTC),
            kind="course" if "catalogue_entry" in owner else "activity", **MONEY, **owner,
        ).pk  # fmt: skip

    def template(self, *lines, **owner):
        for name, quantity in lines:
            self.model("TypicalEquipmentTemplate").create(
                equipment_type_id=self.kinds[name], quantity_per_participant=quantity, **owner
            )

    def rows(self, name, *fields, **where):
        return sorted(self.model(name).filter(**where).values_list(*fields))

    def own(self, activity):
        fields = ("equipment_type__name", "quantity_per_participant")
        return self.rows("ActivityTypicalEquipment", *fields, activity_id=activity)

    def test_no_activity_loses_a_line_and_it_can_be_undone(self):
        """Criteri 5: noms repetits, una fitxa inactiva, un tipus repetit a la plantilla, i
        activitats obertes, fetes, cancel·lades, amb línies pròpies i que no són de busseig."""
        diving, empty = self.outing_type("Busseig"), self.outing_type("Sense plantilla (inventat)")
        talk = self.outing_type("Xerrada (inventada)", is_diving=False)
        course = self.entry("Nocturna", active=False)
        speciality = self.entry("nocturna", kind="speciality")
        self.template(("Jaquet", 1), ("Ploms", 1), ("Ploms", 2), outing_type=diving)
        self.template(("Neoprè", 1), catalogue_entry=course)
        self.template(("Llanterna", 2), catalogue_entry=speciality)
        self.template(("Boia", 1), outing_type=talk)  # abans era de busseig
        template = [("Jaquet", 1), ("Ploms", 2)]
        followers = [
            self.activity(f"Sortida {status}", status, outing_type=diving)
            for status in ("draft", "open", "done", "closed", "cancelled")
        ]
        with_own = self.activity("Amb llista pròpia", outing_type=diving)
        self.model("ActivityTypicalEquipment").create(
            activity_id=with_own, equipment_type_id=self.kinds["Tub"], quantity_per_participant=3
        )
        in_course = self.activity("Curs", catalogue_entry=course)
        no_template = self.activity("Sense plantilla", outing_type=empty)
        no_diving = self.activity("Xerrada", outing_type=talk)

        self.apps = _migrate(AFTER)

        assert [self.own(pk) for pk in followers] == [template] * 5
        assert self.own(with_own) == [("Tub", 3)]
        assert self.own(in_course) == [("Neoprè", 1)]
        assert self.own(no_template) == self.own(no_diving) == []
        assert not self.rows("ActivityTypicalEquipment", "pk", is_required=False)
        line = ("name", "lines__equipment_type__name", "lines__quantity_per_participant")
        named = self.rows("EquipmentList", *line, defaults__isnull=False)
        assert named == [
            ("Busseig (tipus)", "Jaquet", 1), ("Busseig (tipus)", "Ploms", 2),
            ("Nocturna", "Neoprè", 1), ("Xerrada (inventada)", "Boia", 1),
            ("nocturna (especialitat)", "Llanterna", 2),
        ]  # fmt: skip
        assert not self.rows("EquipmentListLine", "pk", is_required=False,
                             equipment_list__defaults__isnull=False)  # fmt: skip
        assert self.rows("EquipmentListDefault", "equipment_list__name", "outing_type_id",
                         outing_type_id=diving.pk) == [("Busseig (tipus)", diving.pk)]  # fmt: skip

        lists = self.model("EquipmentList")
        base = lists.create(name="Base (inventada)")
        self.model("EquipmentListLine").create(
            equipment_list=base, equipment_type_id=self.kinds["Aletes"], is_required=False,
            quantity_per_participant=1,
        )  # fmt: skip
        lists.filter(name="Nocturna").update(based_on=base)

        self.apps = _migrate(BEFORE)

        fields = ("equipment_type__name", "quantity_per_participant")
        templates = "TypicalEquipmentTemplate"
        assert self.rows(templates, *fields, outing_type_id=diving.pk) == template
        with_base = [("Aletes", 1), ("Neoprè", 1)]  # el que rebia d'una altra llista no es perd
        assert self.rows(templates, *fields, catalogue_entry_id=course.pk) == with_base
        assert len(self.rows(templates, "pk")) == 6  # cinc tipus d'abans i el rebut
        assert [self.own(pk) for pk in followers] == [template] * 5

        self.apps = _migrate(AFTER)  # i es pot tornar a fer
        assert self.own(in_course) == [("Neoprè", 1)]

    def test_the_first_list_is_busseig_and_nobody_has_it_by_default(self):
        kinds = self.model("EquipmentType")
        kinds.filter(name="Boia").update(active=False)
        kinds.filter(name="Tub").update(name="Tub respirador (inventat)")
        # Els noms es comparen com ho fa `lists`: sense accents ni majúscules.
        self.template(("Ploms", 1), outing_type=self.outing_type("BÚSSEIG"))
        try:
            self.apps = _migrate(AFTER)
            fields = ("equipment_type__name", "is_required", "quantity_per_participant")
            lines = self.rows("EquipmentListLine", *fields, equipment_list__name="Busseig")
            optional = {name for name, required, _quantity in lines if not required}
            assert optional == {"Llanterna", "Ganivet de seguretat"}
            assert len(lines) == 12 and {quantity for *_rest, quantity in lines} == {1}
            defaults = self.rows("EquipmentListDefault", "equipment_list__name")
            assert defaults == [("BÚSSEIG (tipus)",)]
        finally:
            kinds.filter(name="Boia").update(active=True)
            kinds.filter(name="Tub respirador (inventat)").update(name="Tub")
