"""ENC-018 (e) (P-383 B, decisió 130): l'àrea de textos dels correus del mòdul 09, una de sola per a
les despeses, els marges, els ajuts i la facturació (catàleg: AJ00-T7), d'inici només de
l'Administrador (097, P-380), amb una versió nova de la matriu (060), i els ajustos buits (el text
per defecte del codi: `email_texts.py` de cada app). La cel·la és aquí, i no al `core`, com la de
`payments/0035`. Una migració no importa el codi de l'app: còpia fixa de les claus."""

from django.db import migrations
from django.db.models import Max

AREA = "texts-expenses"
CODE = f"settings.section.{AREA}"
NOTE = (
    "Textos dels correus de despeses, marges, ajuts i facturació, de l'administrador (ENC-018; "
    "P-383 B, decisió 130)."
)
NAMES = [
    "avis-despesa-sense-factura",
    "avis-document-illegible",
    "avis-marge-baix",
    "avis-reobertura-periode",
    "avis-salt-serie-factures",
    "avis-ajut-tancament",
    "avis-ajut-resposta",
    "avis-ajut-justificacio",
    "avis-ajut-requeriment-nou",
    "avis-ajut-requeriment",
    "avis-ajut-despeses-fora",
    "avis-ajut-despesa-anullada",
    "avis-ajut-document-illegible",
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
        ("expenses", "0012_other_income_request_key"),
    ]

    operations = [migrations.RunPython(load, unload)]
