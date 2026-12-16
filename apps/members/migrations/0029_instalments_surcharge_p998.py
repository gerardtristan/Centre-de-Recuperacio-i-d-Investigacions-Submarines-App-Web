"""P-998, opció A (provisional, 15/12/2026): el recàrrec dels terminis (`members.instalments.
surcharge_cents`) passa de 0 a 600 cèntims, perquè la quota de ple dret (9000) més el recàrrec
faci els 96 € de la 072 (3 × 32 €). Només si ningú no l'ha editat (sense cap versió i amb el valor
inicial de `members/0024`). Els terminis continuen apagats fins que el tresorer i la junta ho
confirmin per escrit."""

from django.db import migrations

KEY = "members.instalments.surcharge_cents"
OLD, NEW = 0, 600


def _replace(apps, old, new):
    apps.get_model("core", "Setting").objects.filter(
        key=KEY, initial_value=old, versions__isnull=True
    ).update(initial_value=new)


def load(apps, schema_editor):
    _replace(apps, OLD, NEW)


def unload(apps, schema_editor):
    _replace(apps, NEW, OLD)


class Migration(migrations.Migration):
    dependencies = [("members", "0028_card_back_domain_116")]

    operations = [migrations.RunPython(load, unload)]
