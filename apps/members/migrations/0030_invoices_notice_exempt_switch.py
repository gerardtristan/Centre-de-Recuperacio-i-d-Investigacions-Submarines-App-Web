"""T-DX-229 (auditoria de disseny; P-989 i P-993, opció A): dos ajustos de l'apartat «Socis».

- `members.invoices_receipt_notice` (text): «Les meves factures» diu on és el rebut de la quota i
  quins pagaments tenen factura. Valor inicial prudent, que no promet cap factura; el text
  definitiu és de la junta. No canvia res de la facturació.
- `members.exempt_full_rights_blocked` (interruptor, apagat): encès, un soci exempt de quota per
  edat (Q-002) no pot demanar ni rebre el canvi a ple dret; apagat, no canvia res. És irreversible
  (diners, D2): no s'encén a producció sense la resposta de la junta.

Els permisos, `core/0102`."""

from django.db import migrations

NOTICE = (
    "El rebut de cada quota pagada és a «Les meves quotes», al detall de la quota. Aquí només "
    "surten les factures que el club emet a nom teu: un pagament que no hi surt té el rebut, "
    "però no factura."
)
SETTINGS = [
    # clau, tipus, valor inicial, llargada màxima
    ("members.invoices_receipt_notice", "text", NOTICE, 500),
    ("members.exempt_full_rights_blocked", "boolean", False, None),
]


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    for key, kind, initial, length in SETTINGS:
        Setting.objects.get_or_create(
            key=key,
            defaults={"module": "members", "value_type": kind, "initial_value": initial,
                      "max_length": length, "affects_money": False, "effective_dated": False},
        )  # fmt: skip


def unload(apps, schema_editor):
    """Els ajustos es queden: un valor canviat té historial."""


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0102_invoices_notice_exempt_switch_permissions"),
        ("members", "0029_instalments_surcharge_p998"),
    ]

    operations = [migrations.RunPython(load, unload)]
