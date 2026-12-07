"""T-M02-58 (P-845, decisió 111, provisional): quan l'autor d'una foto de la sortida ha donat el
permís amb el text nou (la web del club, amb el seu nom de crèdit). Les fotos que ja hi ha queden
sense: no es publiquen fins que l'autor ho torni a autoritzar."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("activities", "0026_environment_photos")]

    operations = [
        migrations.AddField(
            model_name="environmentalphoto",
            name="web_permission_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="permís per a la web"),
        ),
    ]
