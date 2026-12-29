"""Els tipus d'activitat inicials (ENC-142 (b), decisió 134; RN-M02-70): «Conferència», «Reunió»,
«Assemblea» i «Fira», amb les característiques de l'especificació, i dos noms nous: «Immersió» →
«Sortida de busseig» i «Medi ambient» → «Sortida de medi ambient».

Mai trepitja res del club: un nom que ja hi ha (també amb unes altres majúscules) no es torna a
crear ni es reanomena, i un tipus que el club ja ha canviat de nom es queda com està. Es pot tornar a
passar sense canviar res.

Enrere, treu els quatre nous només si encara són com es van crear; si alguna activitat en fa servir
un, s'atura i no canvia res."""

import django.db.models.deletion
from django.db import migrations, models

RENAMED = {"Immersió": "Sortida de busseig", "Medi ambient": "Sortida de medi ambient"}
NOTHING = dict.fromkeys(
    ("is_diving", "has_enrolment", "has_price", "is_environmental", "on_web"), False
)
NEW = {
    "Conferència": NOTHING | {"has_enrolment": True, "on_web": True},
    "Reunió": NOTHING,
    "Assemblea": NOTHING | {"has_enrolment": True},
    "Fira": NOTHING | {"on_web": True},
}


def _rename(types, names):
    for old, new in names:
        if not types.filter(name__iexact=new).exists():
            types.filter(name=old).update(name=new)


def forwards(apps, schema_editor):
    types = apps.get_model("activities", "OutingType").objects
    _rename(types, RENAMED.items())
    general, _ = apps.get_model("core", "Department").objects.get_or_create(name="General")
    for name, traits in NEW.items():
        if not types.filter(name__iexact=name).exists():
            types.create(name=name, default_department=general, **traits)
    schema_editor.connection.check_constraints()  # si no, la migració següent no pot tocar la taula


def backwards(apps, schema_editor):
    types = apps.get_model("activities", "OutingType").objects
    activities = apps.get_model("activities", "Activity").objects
    ours = [
        kind
        for name, traits in NEW.items()
        for kind in types.filter(
            name=name, default_department__name="General", active=True,
            default_requirements_mode="", **traits,
        )
    ]  # fmt: skip
    used = [
        f"«{kind.name}» (activitat {pk})"
        for kind in ours
        for pk in activities.filter(outing_type=kind).order_by("pk").values_list("pk", flat=True)
    ]
    if used:
        raise RuntimeError(
            "No es pot desfer activities/0051: hi ha activitats dels tipus nous. No s'ha canviat "
            "res. Revisa: " + ", ".join(used)
        )
    types.filter(pk__in=[kind.pk for kind in ours]).delete()
    _rename(types, [(new, old) for old, new in RENAMED.items()])
    schema_editor.connection.check_constraints()  # si no, la migració següent no pot tocar la taula


class Migration(migrations.Migration):
    dependencies = [("activities", "0050_activity_kind_and_traits")]

    operations = [
        migrations.AlterModelOptions(
            name="outingtype",
            options={
                "ordering": ["name"],
                "verbose_name": "tipus d'activitat",
                "verbose_name_plural": "tipus d'activitat",
            },
        ),
        migrations.AlterField(
            model_name="activity",
            name="outing_type",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name="activities", to="activities.outingtype",
                verbose_name="tipus d'activitat",
            ),
        ),
        migrations.AlterField(
            model_name="activity",
            name="kind",
            field=models.CharField(
                choices=[("course", "Curs"), ("activity", "Activitat")], max_length=10,
                verbose_name="classe",
            ),
        ),
        migrations.RunPython(forwards, backwards),
    ]  # fmt: skip
