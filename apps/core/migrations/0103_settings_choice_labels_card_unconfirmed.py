"""P1-2a de l'auditoria del disseny (decisió 117; P-992 i P-982).

- Les opcions dels ajustos de llista passen a tenir el nom en català com a dada: `choices` és ara
  `[[codi, nom], ...]`, en ordre (el valor desat continua sent el codi; un `jsonb` no guarda
  l'ordre de les claus, per això no és un diccionari). Els quatre ajustos de llista que hi ha:
  els dos modes de requisits (02), el període per defecte del dashboard (08) i la durada del
  període del marge (09). Si ja tenen noms, no es toquen.
- Les cel·les inicials dels dos ajustos de la P0-5 (P-982, el pagament amb targeta que no es
  confirma; els ajustos, a `payments/0030`): el Tresorer i l'Administrador, amb una versió nova
  de la matriu (060).

Els onze ajustos sense nom de la P-992 tenen entrada al catàleg sense cap cel·la: la matriu no
canvia. Una migració no importa el catàleg: còpia fixa.
"""

from django.db import migrations
from django.db.models import Max

MODE = {"warn": "Avís", "block": "Bloqueig"}
LABELS = {
    "activities.default_requirements_mode": MODE,
    "activities.instructor_requirements_mode": MODE,
    "dashboard.default_period": {
        "month": "Aquest mes",
        "quarter": "Aquest trimestre",
        "year": "Aquest any",
        "last_12_months": "Darrers 12 mesos",
    },
    "margin.period_length": {"monthly": "Mensual", "quarterly": "Trimestral"},
}
CODES = (
    "settings.edit.payments.card_unconfirmed_review_enabled",
    "settings.edit.payments.card_unconfirmed_minutes",
)
ROLES = ("treasurer", "administrator")
NOTE = "Pagament amb targeta que no es confirma: el Tresorer i l'Administrador (P-982, 117)."


def load(apps, schema_editor):
    for setting in apps.get_model("core", "Setting").objects.filter(key__in=LABELS):
        labels = LABELS[setting.key]
        if all(isinstance(code, str) for code in setting.choices):
            setting.choices = [[code, labels.get(code, code)] for code in setting.choices]
            setting.save(update_fields=["choices"])
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    diff = []
    for code in CODES:
        for role in ROLES:
            _cell, created = RolePermission.objects.get_or_create(
                role=Role.objects.get(code=role), permission_code=code, defaults={"scope": "all"}
            )
            if created:
                diff.append({"role": role, "permission": code, "before": None, "after": "all"})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    for setting in apps.get_model("core", "Setting").objects.filter(key__in=LABELS):
        if all(isinstance(choice, list) for choice in setting.choices):
            setting.choices = [code for code, _label in setting.choices]
            setting.save(update_fields=["choices"])
    RolePermission = apps.get_model("core", "RolePermission")
    for version in apps.get_model("core", "PermissionMatrixVersion").objects.filter(note=NOTE):
        for cell in version.diff:
            RolePermission.objects.filter(
                permission_code=cell["permission"], role__code=cell["role"]
            ).delete()
        version.delete()


class Migration(migrations.Migration):
    dependencies = [
        # De REVISIÓ (T-DX-229); fins que sigui a master, aquesta branca no corre sola.
        ("core", "0102_invoices_notice_exempt_switch_permissions"),
        ("activities", "0017_instructor_requirements_mode"),
        ("dashboard", "0003_settings"),
        ("margins", "0006_period_length"),
    ]

    operations = [migrations.RunPython(load, unload)]
