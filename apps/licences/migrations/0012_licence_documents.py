"""ENC-134 (decisió 134; RN-M06-29): els documents d'una llicència, la casella «Demana còpia del DNI»
dels tipus (cap de marcada, P-1272), els quatre tipus de document inicials i els ajustos de la
conservació (VC-82 i VC-83). Els permisos per editar-los són a `core/0138`."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

DOCUMENT_TYPES = (
    ("Foto de la llicència", False),
    ("Carnet d'una altra agència", False),
    ("Justificant de la federació", False),
    ("Document d'identitat", True),
)
SETTINGS = {  # clau: (valor inicial, mínim, màxim)
    "licences.document_retention_months": (12, 1, 72),
    "licences.identity_copy_days": (30, 1, 90),
}


def load(apps, schema_editor):
    LicenceDocumentType = apps.get_model("licences", "LicenceDocumentType")
    for name, is_identity in DOCUMENT_TYPES:
        LicenceDocumentType.objects.create(name=name, is_identity=is_identity)
    Setting = apps.get_model("core", "Setting")
    for key, (initial, low, high) in SETTINGS.items():
        Setting.objects.get_or_create(
            key=key,
            defaults={
                "module": "licences", "value_type": "integer", "initial_value": initial,
                "min_value": low, "max_value": high,
            },
        )  # fmt: skip


def unload(apps, schema_editor):
    # Només els ajustos sense cap versió: l'historial d'un valor canviat no s'esborra mai.
    apps.get_model("core", "Setting").objects.filter(
        key__in=SETTINGS, versions__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("activities", "0049_filing_identity_copy"),
        ("core", "0138_licence_documents"),
        ("licences", "0011_email_texts"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="licencetype",
            name="requires_identity_copy",
            field=models.BooleanField(default=False, verbose_name="demana còpia del DNI"),
        ),
        migrations.CreateModel(
            name="LicenceDocumentType",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("name", models.CharField(max_length=80, unique=True, verbose_name="nom")),
                ("active", models.BooleanField(default=True, verbose_name="actiu")),
                (
                    "is_identity",
                    models.BooleanField(default=False, verbose_name="és un document d'identitat"),
                ),
            ],
            options={
                "verbose_name": "tipus de document de llicència",
                "verbose_name_plural": "tipus de document de llicència",
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("is_identity", True)),
                        fields=("is_identity",),
                        name="licences_document_type_one_identity",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="LicenceAttachment",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                ("uploaded_at", models.DateTimeField(auto_now_add=True, verbose_name="pujat el")),
                (
                    "removal",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("withdrawn", "Retirat"),
                            ("completed", "El tràmit ja no el necessita"),
                            ("expired", "Ha passat el termini de conservació"),
                            ("erased", "Esborrat de les dades de la persona"),
                        ],
                        max_length=9,
                        verbose_name="esborrat",
                    ),
                ),
                (
                    "removal_reason",
                    models.TextField(blank=True, verbose_name="motiu de la retirada"),
                ),
                ("removed_at", models.DateTimeField(null=True, verbose_name="esborrat el")),
                (
                    "file",
                    models.OneToOneField(
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="core.privatefile",
                        verbose_name="fitxer",
                    ),
                ),
                (
                    "filing",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="attachments",
                        to="activities.certificationfiling",
                        verbose_name="homologació",
                    ),
                ),
                (
                    "licence",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="attachments",
                        to="licences.licence",
                        verbose_name="llicència",
                    ),
                ),
                (
                    "removed_by",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="esborrat per",
                    ),
                ),
                (
                    "uploaded_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="pujat per",
                    ),
                ),
                (
                    "document_type",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="licences.licencedocumenttype",
                        verbose_name="tipus",
                    ),
                ),
            ],
            options={
                "verbose_name": "document de llicència",
                "verbose_name_plural": "documents de llicència",
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(("filing__isnull", True), ("licence__isnull", False)),
                            models.Q(("filing__isnull", False), ("licence__isnull", True)),
                            _connector="OR",
                        ),
                        name="licences_attachment_one_target",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(
                                ("file__isnull", False),
                                ("removal", ""),
                                ("removed_at__isnull", True),
                            ),
                            models.Q(
                                ("file__isnull", True),
                                ("removal__in", ["withdrawn", "completed", "expired", "erased"]),
                                ("removed_at__isnull", False),
                            ),
                            _connector="OR",
                        ),
                        name="licences_attachment_file_or_removed",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(("removal", "withdrawn"), _negated=True),
                            models.Q(("removal_reason__regex", "^\\s*$"), _negated=True),
                            _connector="OR",
                        ),
                        name="licences_attachment_withdrawn_has_reason",
                    ),
                ],
            },
        ),
        migrations.RunPython(load, unload),
    ]
