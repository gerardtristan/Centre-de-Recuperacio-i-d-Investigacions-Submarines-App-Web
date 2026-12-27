"""ENC-130 (decisió 134, respostes 11 i 18; RN-RP-23): l'administrador té, de sortida, tots els
permisos editables amb l'abast més ampli, tret dels que només admeten «les seves sessions»
(AC10a, AC10b i AC12). Els protegits (B3, C5, AJ12 i A9) no tenen cel·la i no es toquen.

Només cel·les del rol administrador, amb el patró de la 0114 i la 0099: es crea la que no hi és
i, als apartats d'ajustos, la que és «Cons.» passa a «Sí». Una cel·la que algú ja ha canviat a
l'editor es deixa com és. Una versió nova de la matriu (060) en guarda el detall, i desfer la
migració només torna enrere el que hi diu."""

from django.db import migrations
from django.db.models import Max

ROLE = "administrator"
# Les llistes queden escrites aquí: una migració no llegeix el catàleg, que canvia amb el temps.
CODES = (
    "core.under_construction.view",  # DX1
    "core.bank_statement.import",  # M9
    "core.gdpr.register_in_person",  # M11b
    "core.charges.record_manual",  # M14
    "members.requests.cancel_supplement",  # P7a
    "members.fees.exempt",  # P22
    "members.fees.edit_instalments",  # P23
    "members.unpaid.mark",  # P9
    "members.card.revoke",  # P21
    "treasury.reconcile",  # T4
    "treasury.exclude",  # T8
    "payments.returns",  # B4
    "payments.refund",  # B5
    "licences.refund",  # LC7
    "activities.refund.execute",  # AC18
    "activities.card_photos.view",  # AC24
    "activities.card_photos.manage",  # AC25
    "activities.participant_card.view",  # AC32
    # Permisos d'un sol ajust (`settings.edit.<clau>`, RN-RP-17).
    "settings.edit.members.fee_reminder_offsets",
    "settings.edit.members.type_change_supplement_due_days",
    "settings.edit.members.renewal_notice_months",
    "settings.edit.payments.prenotification_days",
    "settings.edit.payments.transfer_reminder_days",
    "settings.edit.payments.max_direct_debit_attempts",
    "settings.edit.payments.mandate_campaign_reminder_days",
    "settings.edit.payments.saved_card_charge_window_days",
    "settings.edit.payments.return_codes_retry",
    "settings.edit.payments.return_codes_block_mandate",
    "settings.edit.licences.reminder_days",
    "settings.edit.licences.to_renew_days",
    "settings.edit.licences.next_year_opens_on",
    "settings.edit.licences.first_licence_type",
    "settings.edit.equipment.review_notice_days",
    "settings.edit.equipment.unreturned_after_days",
    "settings.edit.equipment.usage_rates",
    "settings.edit.margin.period_length",
    "settings.edit.activities.default_payment_window_hours",
    "settings.edit.activities.offer_accept_hours",
    "settings.edit.activities.default_requirements_mode",
    "settings.edit.activities.instructor_requirements_mode",
    "settings.edit.activities.card_photo_retention_months",
    "settings.edit.activities.homologation_fee_cents",
    "settings.edit.activities.course_filing_fee_cents",
    "settings.edit.activities.filing_fees_enabled",
    "settings.edit.activities.included_licence_expense_category",
    "settings.edit.activities.homologation_department",
    "settings.edit.activities.reminder_days_before",
)
# Apartats d'ajustos (RN-RP-22): l'administrador hi tenia «Cons.» i passa a «Sí».
SECTIONS = (
    "settings.section.core",  # AJ00
    "settings.section.members",  # AJ01
    "settings.section.activities",  # AJ02
    "settings.section.equipment",  # AJ03
    "settings.section.payments",  # AJ5b
    "settings.section.licences",  # AJ06
    "settings.section.website",  # AJ07
    "settings.section.billing",  # AJ09
    "settings.section.margin",  # AJ09-M
    "settings.section.grants",  # AJ09-A
)
NOTE = (
    "L'administrador té, de sortida, tots els permisos editables (decisió 134, RN-RP-23): "
    "conciliació i la resta de feines de tresoreria, i «Sí» a tots els apartats d'ajustos. "
    "El fitxer de remeses i els documents de justificació continuen protegits."
)


def load(apps, schema_editor):
    Role = apps.get_model("core", "Role")
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    admin = Role.objects.get(code=ROLE)
    diff = []
    for code in CODES + SECTIONS:
        cell, created = RolePermission.objects.get_or_create(
            role=admin, permission_code=code, defaults={"scope": "all"}
        )
        before = None
        if not created:
            if code not in SECTIONS or cell.scope != "read":
                continue
            before = "read"
            cell.scope = "all"
            cell.save(update_fields=["scope"])
        diff.append({"role": ROLE, "permission": code, "before": before, "after": "all"})
    if diff:
        last = PermissionMatrixVersion.objects.aggregate(n=Max("number"))["n"] or 0
        PermissionMatrixVersion.objects.create(number=last + 1, note=NOTE, diff=diff)


def unload(apps, schema_editor):
    """Només les cel·les que va crear o canviar `load` (les del `diff` de la seva versió), i
    només si continuen com les va deixar."""
    RolePermission = apps.get_model("core", "RolePermission")
    PermissionMatrixVersion = apps.get_model("core", "PermissionMatrixVersion")
    for version in PermissionMatrixVersion.objects.filter(note=NOTE):
        for change in version.diff:
            cells = RolePermission.objects.filter(
                role__code=change["role"], permission_code=change["permission"], scope="all"
            )
            if change["before"] is None:
                cells.delete()
            else:
                cells.update(scope=change["before"])
        version.delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0129_destroyed_exclusion_reasons")]

    operations = [migrations.RunPython(load, unload)]
