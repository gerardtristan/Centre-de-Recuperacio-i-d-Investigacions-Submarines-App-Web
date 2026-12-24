from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import AppendOnlyModel


class ExpenseCategory(models.Model):
    """Categoria de despesa (M09-6, T-M09-03): una dada que s'amplia des de l'app (VC-33). Les
    inicials (F §7) les posa la migració."""

    name = models.CharField(_("nom"), max_length=80, unique=True)
    active = models.BooleanField(_("activa"), default=True)
    # RN-M09-04 i RN-M03-10: la factura d'un centre de lloguer substitueix l'estimació del 03.
    is_material_rental = models.BooleanField(_("és lloguer de material"), default=False)

    class Meta:
        verbose_name = _("categoria de despesa")
        verbose_name_plural = _("categories de despesa")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Supplier(models.Model):
    """Proveïdor (M09-6): només el nom i el NIF o CIF de la factura. Sense adreça, telèfon ni
    compte bancari (M09-12)."""

    name = models.CharField(_("nom"), max_length=140)
    tax_id = models.CharField(_("NIF o CIF"), max_length=20, blank=True)
    active = models.BooleanField(_("actiu"), default=True)

    class Meta:
        verbose_name = _("proveïdor")
        verbose_name_plural = _("proveïdors")
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def reference(self) -> str:
        """El que queda del nom i del NIF d'una persona passat el termini legal (`retention`)."""
        return f"PROV-{self.pk:04d}"

    @property
    def identity_destroyed(self) -> bool:
        return self.tax_id == self.reference


class Expense(models.Model):
    """Despesa amb factura (M09-6, T-M09-04). Una despesa pagada o anul·lada no es modifica:
    s'anul·la amb motiu i se'n registra una de nova (RN-M09-11). Pagar i anul·lar: T-M09-05; la
    còpia emmascarada i la marca «il·legible» dels documents: `documents.py` (T-M09-25b)."""

    class Status(models.TextChoices):
        TO_PAY = "to_pay", _("Per pagar")
        PAID = "paid", _("Pagada")
        ANNULLED = "annulled", _("Anul·lada")

    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name="expenses", verbose_name=_("proveïdor")
    )
    invoice_number = models.CharField(_("número de factura"), max_length=40, blank=True)
    invoice_date = models.DateField(_("data de la factura"))
    category = models.ForeignKey(
        ExpenseCategory, on_delete=models.PROTECT, related_name="+", verbose_name=_("categoria")
    )
    # Sense dades de persones (M09-6).
    description = models.CharField(_("descripció"), max_length=200)
    amount_cents = models.PositiveBigIntegerField(_("import (cèntims)"))
    tax_cents = models.PositiveBigIntegerField(_("IVA (cèntims)"), null=True, blank=True)
    department = models.ForeignKey(
        "core.Department", on_delete=models.PROTECT, related_name="+", verbose_name=_("departament")
    )
    cost_centre = models.ForeignKey(
        "treasury.CostCentre",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("centre de cost"),
    )
    # Sense factura, la despesa és «sense factura» (RN-M09-09).
    invoice_file = models.ForeignKey(
        "core.PrivateFile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("factura"),
    )
    # Documents de justificació (051, T-M09-25b): xifrats, només els obren el tresorer i la junta.
    # Els posa `documents.py`; el vigent és el d'aquí i l'il·legible es conserva a la marca.
    payment_proof_file = models.ForeignKey(
        "core.PrivateFile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("comprovant del banc"),
    )
    # Còpies amb l'IBAN emmascarat (quatre últims dígits). Sense còpia, el document surt a
    # `documents.pending_masking` («not_detected»): el tresorer la puja a mà (CA-M09-24).
    invoice_masked_file = models.ForeignKey(
        "core.PrivateFile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("factura emmascarada"),
    )
    payment_proof_masked_file = models.ForeignKey(
        "core.PrivateFile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("comprovant emmascarat"),
    )
    # RN-M09-23 precisada (108, P-550; T-M09-33): el tresorer marca que el document no porta dades
    # bancàries de cap persona física (el compte del club o d'una empresa): no cal còpia
    # emmascarada i el paquet de justificació porta l'original. Un document nou ho torna a demanar.
    invoice_masking_not_needed = models.BooleanField(
        _("la factura no necessita còpia emmascarada"), default=False
    )
    payment_proof_masking_not_needed = models.BooleanField(
        _("el comprovant no necessita còpia emmascarada"), default=False
    )
    status = models.CharField(
        _("estat"), max_length=8, choices=Status.choices, default=Status.TO_PAY
    )
    # El moviment `expense` de la 04; el posa `services.pay` (T-M09-05).
    paid_movement = models.OneToOneField(
        "treasury.Movement",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("moviment del pagament"),
    )
    recorded_by = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("registrada per"),
    )
    recorded_at = models.DateTimeField(_("registrada"), auto_now_add=True)
    updated_at = models.DateTimeField(_("modificada"), auto_now=True)

    class Meta:
        verbose_name = _("despesa")
        verbose_name_plural = _("despeses")
        ordering = ["-invoice_date", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_cents__gt=0), name="expense_amount_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["to_pay", "paid", "annulled"]),
                name="expense_status_valid",
            ),
            # Pagada sempre amb el seu moviment; per pagar, mai.
            models.CheckConstraint(
                condition=~models.Q(status="paid", paid_movement__isnull=True)
                & ~models.Q(status="to_pay", paid_movement__isnull=False),
                name="expense_paid_has_movement",
            ),
            # Només entre les vives: una pagada es corregeix anul·lant-la i tornant a registrar
            # la mateixa factura (RN-M09-11; ENC-009 a2).
            models.UniqueConstraint(
                fields=["supplier", "invoice_number"],
                condition=~models.Q(invoice_number="") & ~models.Q(status="annulled"),
                name="expense_invoice_number_unique_per_supplier",
            ),
        ]

    def __str__(self):
        return f"{self.description} ({self.amount_cents} c)"


class ExpenseAnnulment(AppendOnlyModel):
    """Anul·lació d'una despesa (M09-6, RN-M09-11): només INSERT. Si estava pagada, porta el
    contramoviment de la 04."""

    expense = models.OneToOneField(
        Expense, on_delete=models.PROTECT, related_name="annulment", verbose_name=_("despesa")
    )
    reason = models.TextField(_("motiu"))
    reversal_movement = models.OneToOneField(
        "treasury.Movement",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("contramoviment"),
    )
    annulled_by = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("anul·lada per"),
    )
    annulled_at = models.DateTimeField(_("anul·lada"), auto_now_add=True)

    class Meta:
        verbose_name = _("anul·lació d'una despesa")
        verbose_name_plural = _("anul·lacions de despeses")
        constraints = [
            models.CheckConstraint(condition=~models.Q(reason=""), name="expense_annulment_reason")
        ]


class DocumentIllegibleMark(models.Model):
    """Document il·legible (M09-6, RN-M09-25 i 27; T-M09-25b). No es modifica ni s'esborra:
    l'únic canvi és `replaced_at`, de buit a una data, una sola vegada, i ho fa complir un
    activador de PostgreSQL. És la font única de «il·legible», «sense factura» i «sense
    comprovant»: marcar un document no escriu mai a la fila d'`Expense` (RN-M09-11)."""

    class Document(models.TextChoices):
        INVOICE = "invoice", _("Factura")
        PAYMENT_PROOF = "payment_proof", _("Comprovant del banc")

    expense = models.ForeignKey(
        Expense, on_delete=models.PROTECT, related_name="illegible_marks", verbose_name=_("despesa")
    )
    document = models.CharField(_("document"), max_length=13, choices=Document.choices)
    # El fitxer il·legible: es conserva xifrat i deixa de ser el vigent.
    file = models.ForeignKey(
        "core.PrivateFile", on_delete=models.PROTECT, related_name="+", verbose_name=_("fitxer")
    )
    reason = models.TextField(_("motiu"))
    marked_by = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("marcada per"),
    )
    marked_at = models.DateTimeField(_("marcada"), auto_now_add=True)
    notified_person = models.ForeignKey(
        "core.Person", on_delete=models.PROTECT, related_name="+", verbose_name=_("avisada")
    )
    replaced_at = models.DateTimeField(_("substituït"), null=True, blank=True)

    class Meta:
        verbose_name = _("document il·legible")
        verbose_name_plural = _("documents il·legibles")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(document__in=["invoice", "payment_proof"]),
                name="illegible_mark_document_valid",
            ),
            models.CheckConstraint(condition=~models.Q(reason=""), name="illegible_mark_reason"),
            # Com a màxim una marca oberta per document (CA-M09-33).
            models.UniqueConstraint(
                fields=["expense", "document"],
                condition=models.Q(replaced_at__isnull=True),
                name="illegible_mark_one_open_per_document",
            ),
        ]

    def __str__(self):
        return f"{self.get_document_display()} {self.expense_id}"


class OtherIncome(models.Model):
    """Ingrés que no és un càrrec: ajut, patrocini, donatiu o un altre (M09-6, T-M09-08). Compta
    al departament o, si porta l'activitat, al seu marge com a altre ingrés directe (RN-M09-03;
    ENC-088); un ajut mai a una activitat (RN-M09-08). El projecte (02) encara no hi és."""

    class Kind(models.TextChoices):
        GRANT = "grant", _("Ajut")
        SPONSORSHIP = "sponsorship", _("Patrocini")
        DONATION = "donation", _("Donatiu")
        OTHER = "other", _("Un altre")

    kind = models.CharField(_("tipus"), max_length=11, choices=Kind.choices)
    # Organisme o empresa. Donatius de persones: només anònims fins a la gestoria (S-M09-03).
    # Passat el termini legal, la referència (`retention.destroy_payers`).
    payer = models.CharField(_("pagador"), max_length=140)
    amount_cents = models.PositiveBigIntegerField(_("import (cèntims)"))
    department = models.ForeignKey(
        "core.Department", on_delete=models.PROTECT, related_name="+", verbose_name=_("departament")
    )
    cost_centre = models.ForeignKey(
        "treasury.CostCentre",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("centre de cost"),
    )
    activity = models.ForeignKey(
        "activities.Activity",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("activitat"),
    )
    # Resolució o contracte; obligatori en un ajut. Passat el termini legal es destrueix i la fila
    # del fitxer es queda (`retention.destroy_income_documents`).
    document_file = models.ForeignKey(
        "core.PrivateFile",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("resolució o contracte"),
    )
    movement = models.OneToOneField(
        "treasury.Movement", on_delete=models.PROTECT, related_name="+", verbose_name=_("moviment")
    )
    # RN-M09A-09: l'ingrés d'un ajut es lliga a la seva sol·licitud (bestreta i saldo).
    grant_application = models.ForeignKey(
        "grants.GrantApplication",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="incomes",
        verbose_name=_("sol·licitud d'ajut"),
    )
    recorded_by = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("registrat per"),
    )
    recorded_at = models.DateTimeField(_("registrat"), auto_now_add=True)
    # ENC-032: la clau del formulari d'«Altres ingressos». Enviat dues vegades, un sol ingrés.
    request_key = models.UUIDField(
        _("clau del formulari"), null=True, blank=True, unique=True, editable=False
    )

    class Meta:
        verbose_name = _("altre ingrés")
        verbose_name_plural = _("altres ingressos")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_cents__gt=0), name="other_income_amount_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(kind__in=["grant", "sponsorship", "donation", "other"]),
                name="other_income_kind_valid",
            ),
            models.CheckConstraint(
                condition=~models.Q(kind="grant", document_file__isnull=True),
                name="other_income_grant_has_document",
            ),
            models.CheckConstraint(
                condition=models.Q(kind="grant") | models.Q(grant_application__isnull=True),
                name="other_income_application_only_for_grants",
            ),
            # CA-M09-09 i CA-M09A-12: un ajut mai no es posa a una activitat (RN-M09-08).
            models.CheckConstraint(
                condition=~models.Q(kind="grant") | models.Q(activity__isnull=True),
                name="other_income_grant_without_activity",
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} ({self.amount_cents} c)"

    @property
    def reference(self) -> str:
        """El que queda del pagador passat el termini legal (`retention.destroy_payers`)."""
        return f"PAG-{self.pk:04d}"


class VolunteerHours(models.Model):
    """Hores de voluntariat (M09-6, T-M09-17; RN-M09-21): per funció i **mai per persona**. No es
    valoren en euros dins el marge. L'activitat i el projecte (02) s'afegeixen amb el 02."""

    date = models.DateField(_("data"))
    hours = models.DecimalField(_("hores"), max_digits=5, decimal_places=2)
    # La funció o el rol («instructor», «patró»), mai el nom de qui hi ha anat.
    role_label = models.CharField(_("funció"), max_length=80)
    department = models.ForeignKey(
        "core.Department", on_delete=models.PROTECT, related_name="+", verbose_name=_("departament")
    )
    description = models.CharField(_("descripció"), max_length=200, blank=True)
    recorded_by = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("registrades per"),
    )
    recorded_at = models.DateTimeField(_("registrades"), auto_now_add=True)

    class Meta:
        verbose_name = _("hores de voluntariat")
        verbose_name_plural = _("hores de voluntariat")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(hours__gt=0), name="volunteer_hours_positive"
            ),
            models.CheckConstraint(condition=~models.Q(role_label=""), name="volunteer_role_label"),
        ]

    def __str__(self):
        return f"{self.role_label}: {self.hours} h"


class ExpenseAllocation(models.Model):
    """Part d'una despesa imputada a una activitat (M09-6; RN-M09-10; T-M09-07). Únic per despesa i
    activitat; la suma no passa de l'import (ho comprova `apps.expenses.allocation`). El que no es
    reparteix queda al departament de la despesa, sense activitat."""

    class Method(models.TextChoices):
        PARTICIPANTS = "participants", _("Per participants")
        EQUAL = "equal", _("A parts iguals")
        MANUAL = "manual", _("A mà")

    expense = models.ForeignKey(
        Expense, on_delete=models.PROTECT, related_name="allocations", verbose_name=_("despesa")
    )
    activity = models.ForeignKey(
        "activities.Activity",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("activitat"),
    )
    amount_cents = models.PositiveBigIntegerField(_("import (cèntims)"))
    method = models.CharField(_("criteri"), max_length=12, choices=Method.choices)
    created_by = models.ForeignKey(
        "accounts.Account", on_delete=models.PROTECT, related_name="+", verbose_name=_("fet per")
    )
    created_at = models.DateTimeField(_("fet el"), auto_now_add=True)

    class Meta:
        verbose_name = _("repartiment")
        verbose_name_plural = _("repartiments")
        constraints = [
            models.UniqueConstraint(
                fields=["expense", "activity"], name="expense_allocation_one_per_activity"
            ),
            models.CheckConstraint(
                condition=models.Q(amount_cents__gt=0), name="expense_allocation_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(method__in=["participants", "equal", "manual"]),
                name="expense_allocation_method_valid",
            ),
        ]

    def __str__(self):
        return f"{self.expense_id} → {self.activity_id} ({self.amount_cents} c)"
