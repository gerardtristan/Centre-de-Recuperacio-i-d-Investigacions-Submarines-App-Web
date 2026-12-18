"""R18-07 (P-1103, RN-M02-64): els nivells de la fitxa del catàleg passen de text lliure a la
llista de nivells (`level` és ara una clau forana) i els requisits que l'activitat ja valida (edat
mínima, titulació prèvia i llicència) són camps de la fitxa que l'activitat copia en crear-se.

No es perd cap valor: el text d'abans de `level` es queda a `level_note` (i `requirements` queda
com a nota, sense cap comprovació). Si el text és el nom d'un nivell de la llista (sense mirar
majúscules), la fitxa també hi queda lligada. Torna enrere: `level_note` recupera el nom de la
llista si el text era buit."""

import django.db.models.deletion
from django.db import migrations, models


def link_levels(apps, schema_editor):
    Entry = apps.get_model("activities", "TrainingCatalogueEntry")
    Level = apps.get_model("activities", "CertificationLevel")
    by_name = {level.name.casefold(): level for level in Level.objects.all()}
    for entry in Entry.objects.exclude(level_note=""):
        level = by_name.get(entry.level_note.strip().casefold())
        if level is not None:
            Entry.objects.filter(pk=entry.pk).update(level=level)


def unlink_levels(apps, schema_editor):
    Entry = apps.get_model("activities", "TrainingCatalogueEntry")
    for entry in Entry.objects.filter(level__isnull=False, level_note="").select_related("level"):
        Entry.objects.filter(pk=entry.pk).update(level_note=entry.level.name[:60])


class Migration(migrations.Migration):
    dependencies = [("activities", "0031_cancellation_texts")]

    operations = [
        migrations.RenameField("trainingcatalogueentry", "level", "level_note"),
        migrations.AlterField(
            model_name="trainingcatalogueentry",
            name="level_note",
            field=models.CharField(blank=True, max_length=60, verbose_name="nota sobre el nivell"),
        ),
        migrations.AddField(
            model_name="trainingcatalogueentry",
            name="level",
            field=models.ForeignKey(
                blank=True,
                help_text="El que dona aquest curs, de la llista de nivells.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="activities.certificationlevel",
                verbose_name="nivell",
            ),
        ),
        migrations.AddField(
            model_name="trainingcatalogueentry",
            name="min_level",
            field=models.ForeignKey(
                blank=True,
                help_text="Compleix qui té aquest nivell o un de més alt.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="activities.certificationlevel",
                verbose_name="titulació prèvia (nivell mínim)",
            ),
        ),
        migrations.AddField(
            model_name="trainingcatalogueentry",
            name="licence_required",
            field=models.BooleanField(default=False, verbose_name="cal llicència vigent"),
        ),
        migrations.AlterField(
            model_name="trainingcatalogueentry",
            name="requirements",
            field=models.TextField(blank=True, verbose_name="altres requisits (nota)"),
        ),
        migrations.RunPython(link_levels, unlink_levels),
    ]
