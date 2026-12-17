"""P-935 A (decisió 120, provisional; T-DX-266): lligar a un càrrec o descartar una notificació
del proveïdor sense intent.

- `ProviderEventDecision`: una decisió per notificació; només s'hi afegeixen files, també amb una
  consulta SQL directa, com els tancaments d'«a revisar» (0022).
- `payments.unmatched_notification_actions_enabled`: l'interruptor, apagat (D2, irreversible:
  diners; no s'encén a producció sense la resposta del tresorer). Les cel·les, `core/0109`."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

KEY = "payments.unmatched_notification_actions_enabled"

APPEND_ONLY_SQL = """
CREATE FUNCTION payments_providereventdecision_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Les decisions sobre notificacions no es poden modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
CREATE TRIGGER payments_providereventdecision_no_update_or_delete
    BEFORE UPDATE OR DELETE ON payments_providereventdecision
    FOR EACH ROW EXECUTE FUNCTION payments_providereventdecision_immutable();
CREATE TRIGGER payments_providereventdecision_no_truncate
    BEFORE TRUNCATE ON payments_providereventdecision
    FOR EACH STATEMENT EXECUTE FUNCTION payments_providereventdecision_immutable();
"""

REVERSE_SQL = """
DROP TRIGGER payments_providereventdecision_no_truncate ON payments_providereventdecision;
DROP TRIGGER payments_providereventdecision_no_update_or_delete ON payments_providereventdecision;
DROP FUNCTION payments_providereventdecision_immutable();
"""


def load(apps, schema_editor):
    apps.get_model("core", "Setting").objects.get_or_create(
        key=KEY, defaults={"module": "payments", "value_type": "boolean", "initial_value": False}
    )


def unload(apps, schema_editor):
    """L'ajust es queda: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0109_unmatched_notification_actions_permissions"),
        ("payments", "0031_sepa_creditor_identifier_setting"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ProviderEventDecision",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "outcome",
                    models.CharField(
                        choices=[("linked", "Lligada a un càrrec"), ("discarded", "Descartada")],
                        max_length=10,
                        verbose_name="decisió",
                    ),
                ),
                ("decided_at", models.DateTimeField(auto_now_add=True, verbose_name="decidit el")),
                (
                    "decided_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="decidit per",
                    ),
                ),
                (
                    "event",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="decision",
                        to="payments.providerevent",
                        verbose_name="notificació",
                    ),
                ),
                (
                    "payment",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="core.payment",
                        verbose_name="pagament",
                    ),
                ),
            ],
            options={
                "verbose_name": "decisió sobre una notificació sense intent",
                "verbose_name_plural": "decisions sobre notificacions sense intent",
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(("outcome", "linked"), ("payment__isnull", False)),
                            models.Q(("outcome", "discarded"), ("payment__isnull", True)),
                            _connector="OR",
                        ),
                        name="provider_event_decision_payment",
                    )
                ],
            },
        ),
        migrations.RunSQL(APPEND_ONLY_SQL, REVERSE_SQL),
        migrations.RunPython(load, unload),
    ]
