"""ENC-148 (decisió 134; RN-M03-17): les plantilles de material típic passen a ser llistes.

Endavant: cada plantilla és una llista amb totes les línies obligatòries, per defecte de la mateixa
fitxa o del mateix tipus; cada activitat de busseig que la seguia, en qualsevol estat, en rep una
còpia, i cap no perd cap línia; i es crea la llista «Busseig», sense lligar-la a res.

Enrere: cada llista per defecte torna a ser una plantilla, amb les línies que rep de les altres. Es
perd el que abans no existia: els noms, les llistes que ningú no té per defecte i què és opcional.
Una activitat sense cap línia torna a seguir la plantilla."""

import unicodedata

import django.db.models.deletion
from django.db import migrations, models

BUSSEIG = "Busseig"
# «El material del club»: els tipus de la migració 0001. El que ja no hi sigui o estigui desactivat
# no hi surt.
REQUIRED = (
    "Aletes", "Màscara", "Tub", "Neoprè", "Escarpins", "Ploms", "Jaquet", "Regulador", "Ordinador",
    "Brúixola", "Boia", "Ampolla",
)  # fmt: skip
OPTIONAL = ("Llanterna", "Ganivet de seguretat")
OWNERS = ("catalogue_entry_id", "outing_type_id")
KINDS = {"course": "curs", "speciality": "especialitat"}


def _fold(text) -> str:
    """Com `apps.core.listing.fold`, amb què `lists` compara els noms: si aquí en quedessin dos
    d'iguals, cap de les dues llistes no es podria tornar a desar."""
    straight = text.replace("’", "'").replace("‘", "'")
    decomposed = unicodedata.normalize("NFKD", " ".join(straight.split()))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def _name(name, kind, taken) -> str:
    """El nom de la fitxa o del tipus; si ja hi és, amb el que és i, si cal, amb un número."""
    options = [name, f"{name} ({kind})", *(f"{name} ({kind} {n})" for n in range(2, 1000))]
    chosen = next(option for option in options if _fold(option) not in taken)
    taken.add(_fold(chosen))
    return chosen


def templates_to_lists(apps, schema_editor):
    def model(name, app="equipment"):
        return apps.get_model(app, name).objects

    busseig = model("EquipmentList").create(name=BUSSEIG)
    model("EquipmentListLine").bulk_create(
        apps.get_model("equipment", "EquipmentListLine")(
            equipment_list=busseig, equipment_type=kind, is_required=kind.name not in OPTIONAL,
            quantity_per_participant=1,
        )
        for kind in model("EquipmentType").filter(name__in=REQUIRED + OPTIONAL, active=True)
    )  # fmt: skip

    templates = {}  # {(camp, id): {tipus: quantitat}}: d'un tipus repetit, la quantitat més gran
    for row in model("TypicalEquipmentTemplate").order_by("pk"):
        owner = next((field, getattr(row, field)) for field in OWNERS if getattr(row, field))
        lines = templates.setdefault(owner, {})
        lines[row.equipment_type_id] = max(
            lines.get(row.equipment_type_id, 0), row.quantity_per_participant
        )
    taken = {_fold(BUSSEIG)}
    for (field, pk), lines in templates.items():
        if field == "outing_type_id":
            name = _name(model("OutingType", "activities").get(pk=pk).name, "tipus", taken)
        else:
            entry = model("TrainingCatalogueEntry", "activities").get(pk=pk)
            name = _name(entry.name, KINDS[entry.kind], taken)
        created = model("EquipmentList").create(name=name)
        model("EquipmentListDefault").create(equipment_list=created, **{field: pk})
        for equipment_type_id, quantity in lines.items():
            model("EquipmentListLine").create(
                equipment_list=created,
                equipment_type_id=equipment_type_id,
                quantity_per_participant=quantity,
            )

    # Les activitats que seguien la plantilla. Les que no són de busseig no porten material
    # (RN-M02-70), i les que ja tenien línies pròpies es queden igual.
    own = model("ActivityTypicalEquipment")
    followers = model("Activity", "activities").exclude(pk__in=own.values("activity"))
    followers = followers.filter(
        models.Q(kind="course") | models.Q(kind="activity", outing_type__is_diving=True)
    )
    for activity in followers.only("pk", *OWNERS).iterator():
        field = OWNERS[0] if activity.catalogue_entry_id else OWNERS[1]
        own.bulk_create(
            apps.get_model("equipment", "ActivityTypicalEquipment")(
                activity_id=activity.pk,
                equipment_type_id=equipment_type_id,
                quantity_per_participant=quantity,
            )
            for equipment_type_id, quantity in templates.get(
                (field, getattr(activity, field)), {}
            ).items()
        )
    schema_editor.connection.check_constraints()  # si no, no es podria tocar la taula després


def lists_to_templates(apps, schema_editor):
    def model(name):
        return apps.get_model("equipment", name).objects

    bases = dict(model("EquipmentList").values_list("pk", "based_on_id"))
    for default in model("EquipmentListDefault").order_by("pk"):
        chain, pk = [], default.equipment_list_id
        while pk is not None and pk not in chain:
            chain.append(pk)
            pk = bases[pk]
        lines = {}
        for line in model("EquipmentListLine").filter(equipment_list__in=chain):
            kind = line.equipment_type_id
            lines[kind] = max(lines.get(kind, 0), line.quantity_per_participant)
        for kind, quantity in lines.items():
            model("TypicalEquipmentTemplate").create(
                catalogue_entry_id=default.catalogue_entry_id,
                outing_type_id=default.outing_type_id,
                equipment_type_id=kind,
                quantity_per_participant=quantity,
            )
    schema_editor.connection.check_constraints()  # si no, no es podria tocar la taula després


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0053_custom_fields"),
        ("equipment", "0015_item_import_batch"),
    ]

    operations = [
        migrations.AddField(
            model_name="activitytypicalequipment",
            name="is_required",
            field=models.BooleanField(default=True, verbose_name="obligatori"),
        ),
        migrations.CreateModel(
            name="EquipmentList",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("name", models.CharField(max_length=150, unique=True, verbose_name="nom")),
                ("active", models.BooleanField(default=True, verbose_name="activa")),
                (
                    "based_on",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="children",
                        to="equipment.equipmentlist",
                        verbose_name="parteix de",
                    ),
                ),
            ],
            options={
                "verbose_name": "llista de material",
                "verbose_name_plural": "llistes de material",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="EquipmentListDefault",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "catalogue_entry",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="activities.trainingcatalogueentry",
                        verbose_name="fitxa del catàleg",
                    ),
                ),
                (
                    "equipment_list",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="defaults",
                        to="equipment.equipmentlist",
                        verbose_name="llista",
                    ),
                ),
                (
                    "outing_type",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="activities.outingtype",
                        verbose_name="tipus d'activitat",
                    ),
                ),
            ],
            options={
                "verbose_name": "llista de material per defecte",
                "verbose_name_plural": "llistes de material per defecte",
            },
        ),
        migrations.CreateModel(
            name="EquipmentListLine",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("is_required", models.BooleanField(default=True, verbose_name="obligatori")),
                (
                    "quantity_per_participant",
                    models.PositiveSmallIntegerField(verbose_name="quantitat per participant"),
                ),
                (
                    "equipment_list",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="lines",
                        to="equipment.equipmentlist",
                        verbose_name="llista",
                    ),
                ),
                (
                    "equipment_type",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="equipment.equipmenttype",
                        verbose_name="tipus",
                    ),
                ),
            ],
            options={
                "verbose_name": "línia d'una llista de material",
                "verbose_name_plural": "línies de les llistes de material",
            },
        ),
        migrations.AddConstraint(
            model_name="equipmentlist",
            constraint=models.CheckConstraint(
                condition=models.Q(("name", ""), _negated=True), name="equipment_list_name"
            ),
        ),
        migrations.AddConstraint(
            model_name="equipmentlist",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("based_on__isnull", True),
                    models.Q(("based_on", models.F("id")), _negated=True),
                    _connector="OR",
                ),
                name="equipment_list_not_own_base",
            ),
        ),
        migrations.AddConstraint(
            model_name="equipmentlistdefault",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(("catalogue_entry__isnull", False), ("outing_type__isnull", True)),
                    models.Q(("catalogue_entry__isnull", True), ("outing_type__isnull", False)),
                    _connector="OR",
                ),
                name="equipment_list_default_one_owner",
            ),
        ),
        migrations.AddConstraint(
            model_name="equipmentlistline",
            constraint=models.UniqueConstraint(
                fields=("equipment_list", "equipment_type"), name="equipment_list_line_unique"
            ),
        ),
        migrations.AddConstraint(
            model_name="equipmentlistline",
            constraint=models.CheckConstraint(
                condition=models.Q(("quantity_per_participant__gt", 0)),
                name="equipment_list_line_quantity",
            ),
        ),
        migrations.RunPython(templates_to_lists, lists_to_templates),
        migrations.DeleteModel(
            name="TypicalEquipmentTemplate",
        ),
    ]
