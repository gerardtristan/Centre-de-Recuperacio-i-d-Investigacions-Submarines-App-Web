"""T-M01-55 (108, D.3): les claus d'accés (WebAuthn) dels comptes personals i l'interruptor
`accounts.passkeys_enabled`, apagat (D2: autenticació), i el màxim de claus per compte
`accounts.passkeys_max` (10). A l'apartat «Socis» dels ajustos; el
permís per editar-lo és a la migració 0092 de `core`."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

KEY = "accounts.passkeys_enabled"
MAX_KEY = "accounts.passkeys_max"


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key=KEY, defaults={"module": "members", "value_type": "boolean", "initial_value": False}
    )
    Setting.objects.get_or_create(
        key=MAX_KEY,
        defaults={
            "module": "members",
            "value_type": "integer",
            "initial_value": 10,
            "min_value": 1,
            "max_value": 50,
        },  # fmt: skip
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0015_google_identity"),
        ("core", "0013_business_settings"),
    ]

    operations = [
        migrations.CreateModel(
            name="Passkey",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("name", models.CharField(max_length=60, verbose_name="nom")),
                (
                    "credential_id",
                    models.BinaryField(unique=True, verbose_name="identificador de la credencial"),
                ),
                ("public_key", models.BinaryField(verbose_name="clau pública")),
                ("sign_count", models.PositiveBigIntegerField(default=0, verbose_name="comptador")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "last_used_at",
                    models.DateTimeField(blank=True, null=True, verbose_name="última entrada"),
                ),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="passkeys",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "clau d'accés",
                "verbose_name_plural": "claus d'accés",
                "ordering": ["created_at"],
            },
        ),
        migrations.RunPython(load, unload),
    ]
