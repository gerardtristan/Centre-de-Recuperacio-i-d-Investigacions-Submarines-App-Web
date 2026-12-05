"""T-M01-54 (108, D.2): el compte de Google enllaçat a un compte personal i l'interruptor
`accounts.google_login_enabled`, apagat (D2: autenticació). A l'apartat «Socis» dels ajustos; el
permís per editar-lo és a la migració 0085 de `core`."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

KEY = "accounts.google_login_enabled"


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    Setting.objects.get_or_create(
        key=KEY, defaults={"module": "members", "value_type": "boolean", "initial_value": False}
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0014_email_login_purpose"),
        ("core", "0013_business_settings"),
    ]

    operations = [
        migrations.CreateModel(
            name="GoogleIdentity",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "subject",
                    models.CharField(
                        max_length=255, unique=True, verbose_name="identificador de Google"
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "account",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="google_identity",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "compte de Google enllaçat",
                "verbose_name_plural": "comptes de Google enllaçats",
            },
        ),
        migrations.RunPython(load, unload),
    ]
