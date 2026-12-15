"""Decisió 119 (T-DX-227b): la comanda del carnet físic i els quatre ajustos `members.cards.*`
(l'interruptor apagat, el preu a 0 cèntims amb data d'entrada en vigor, el termini de 30 dies i el
departament buit, que vol dir «General»). Els permisos, `core/0104`."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

SETTINGS = {
    "members.cards.physical_and_number_enabled": {
        "value_type": "boolean", "initial_value": False,
    },
    "members.cards.physical_price_cents": {
        "value_type": "cents", "initial_value": 0, "min_value": 0, "affects_money": True,
        "effective_dated": True,
    },
    "members.cards.physical_delivery_days": {
        "value_type": "integer", "initial_value": 30, "min_value": 1, "max_value": 365,
    },
    "members.cards.physical_department": {
        "value_type": "text", "initial_value": "", "max_length": 80,
    },
}  # fmt: skip


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key, fields in SETTINGS.items():
        Setting.objects.get_or_create(key=key, defaults={"module": "members", **fields})


def unload(apps, schema_editor):
    """Els ajustos es queden: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0104_physical_card_kind_and_permissions"),
        ("members", "0028_card_back_domain_116"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PhysicalCardOrder",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "delivery_days",
                    models.PositiveIntegerField(verbose_name="termini d'entrega (dies)"),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="demanat el")),
                ("paid_at", models.DateTimeField(blank=True, null=True, verbose_name="pagat el")),
                (
                    "delivered_at",
                    models.DateTimeField(blank=True, null=True, verbose_name="lliurat el"),
                ),
                (
                    "card",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="physical_order",
                        to="members.membercard",
                        verbose_name="carnet",
                    ),
                ),
                (
                    "charge",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="physical_card_order",
                        to="core.charge",
                        verbose_name="càrrec",
                    ),
                ),
                (
                    "delivered_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="lliurat per",
                    ),
                ),
            ],
            options={
                "verbose_name": "comanda de carnet físic",
                "verbose_name_plural": "comandes de carnet físic",
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("delivered_at__isnull", True), ("delivered_by__isnull", True)
                            ),
                            models.Q(
                                ("delivered_at__isnull", False),
                                ("delivered_by__isnull", False),
                                ("paid_at__isnull", False),
                            ),
                            _connector="OR",
                        ),
                        name="physicalcardorder_delivered_after_paid",
                    )
                ],
            },
        ),
        migrations.RunPython(load, unload),
    ]
