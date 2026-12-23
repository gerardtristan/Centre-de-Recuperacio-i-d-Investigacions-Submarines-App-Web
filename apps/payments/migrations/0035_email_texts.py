"""ENC-018 (c) (P-383 B, decisió 130): l'àrea de textos dels correus de pagaments (catàleg:
AJ00-T6), d'inici només de l'Administrador (097, P-380), amb una versió nova de la matriu (060), i
els ajustos buits (el text per defecte del codi, `email_texts.py`). La cel·la és aquí, i no al
`core`, com la de la 0023. Una migració no importa el codi de l'app: còpia fixa de les claus."""

from django.db import migrations
from django.db.models import Max

AREA = "texts-payments"
CODE = f"settings.section.{AREA}"
NOTE = "Textos dels correus de pagaments, de l'administrador (ENC-018; P-383 B, decisió 130)."
NAMES = [
    "avis-previ-remesa",
    "mandat-signat",
    "mandat-revocat",
    "mandat-caducat",
    "campanya-mandats-invitacio",
    "campanya-mandats-recordatori",
    "campanya-mandats-darrer-recordatori",
    "pagament-confirmat",
    "recordatori-transferencia",
    "alternativa-rebut-retornat",
    "alternativa-mandat-nou",
    "alternativa-targeta-no-cobrada",
    "alternativa-targeta-inservible",
]


def load(apps, schema_editor):
    Setting = apps.get_model("core", "Setting")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    admin = apps.get_model("core", "Role").objects.get(code="administrator")
    _cell, created = apps.get_model("core", "RolePermission").objects.get_or_create(
        role=admin, permission_code=CODE, defaults={"scope": "all"}
    )
    if created:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        diff = [{"role": admin.code, "permission": CODE, "before": None, "after": "all"}]
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)
    for name in NAMES:
        Setting.objects.get_or_create(
            key=f"{AREA}.{name}",
            defaults={
                "module": AREA,
                "value_type": "text",
                "initial_value": "",
                "max_length": 5000,
            },
        )


def unload(apps, schema_editor):
    """Només la cel·la que va crear `load` i els textos sense cap versió: l'historial d'un text
    editat no s'esborra mai."""
    versions = apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE)
    if versions.exists():
        apps.get_model("core", "RolePermission").objects.filter(
            permission_code=CODE, role__code="administrator"
        ).delete()
        versions.delete()
    keys = [f"{AREA}.{name}" for name in NAMES]
    apps.get_model("core", "Setting").objects.filter(key__in=keys, versions__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0117_text_area_permissions"),
        ("payments", "0034_manual_payment_correction_switch"),
    ]

    operations = [migrations.RunPython(load, unload)]
