"""T-M06-21 (addenda de la 058; decisió 123, P-1201): dades inicials del 06.

- Els sis tipus inicials (Aficionat i Tècnic, cadascun d'un dia, d'any natural i de 365 dies),
  com a dades: es creen, s'activen i es desactiven des de «Tipus i preus de llicència» (VC-38).
  Els d'un dia queden **desactivats**, perquè `licences.day_enabled` es queda apagat (123): qui
  tingui el permís l'encén a «Ajustos» i després els activa.
- El camp `card_format` (físic o digital) a la llicència, buit [A validar: secretaria].
- Sense preus: els imports de la federació són [A verificar: FECDAS]; el recàrrec de 2000 cèntims
  entra amb la primera versió de preu de cada tipus (P-1042).
- `licences.day_enabled` (apagat) i `licences.next_year_opens_on` (1/12) ja són a la 0002.

Desfer treu els sis tipus que encara no tenen cap preu ni cap llicència.
"""

from django.db import migrations, models

TYPES = [
    ("Aficionat (any natural)", "amateur", "calendar_year", True),
    ("Aficionat (365 dies)", "amateur", "days_365", True),
    ("Aficionat (un dia)", "amateur", "single_day", False),
    ("Tècnic (any natural)", "technical", "calendar_year", True),
    ("Tècnic (365 dies)", "technical", "days_365", True),
    ("Tècnic (un dia)", "technical", "single_day", False),
]


def load(apps, schema_editor):
    LicenceType = apps.get_model("licences", "LicenceType")
    for name, category, rule, active in TYPES:
        LicenceType.objects.get_or_create(
            name=name, defaults={"category": category, "validity_rule": rule, "active": active}
        )


def unload(apps, schema_editor):
    apps.get_model("licences", "LicenceType").objects.filter(
        name__in=[t[0] for t in TYPES], prices__isnull=True, licences__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("licences", "0009_first_licence_type_setting")]

    operations = [
        migrations.AddField(
            model_name="licence",
            name="card_format",
            field=models.CharField(
                choices=[("physical", "Físic"), ("digital", "Digital")],
                max_length=8,
                null=True,
                blank=True,
                verbose_name="format del carnet",
            ),
        ),
        migrations.AddConstraint(
            model_name="licence",
            constraint=models.CheckConstraint(
                condition=models.Q(card_format__isnull=True)
                | models.Q(card_format__in=["physical", "digital"]),
                name="licences_licence_card_format_valid",
            ),
        ),
        migrations.RunPython(load, unload),
    ]
