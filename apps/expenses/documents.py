"""Documents de justificació d'una despesa (T-M09-25b; 051; RN-M09-23, 25 i 27; M09-6).

Factura (MG1) i comprovant del banc (MG2), desats xifrats (T-M09-25a): només els obren el
tresorer i la junta (C5). Còpia emmascarada (RN-M09-23 precisada per la 108, P-550; T-M09-33):
només cal quan el document porta dades bancàries d'un soci o d'una altra persona física, i la puja
el tresorer a mà (CA-M09-24). Si porta el compte del club o d'una empresa, el tresorer marca que no
cal («not_needed») i el paquet de justificació porta l'original. Fins que fa una cosa o l'altra, el
document queda «not_detected» i a `pending_masking`.
«Il·legible»: una `DocumentIllegibleMark` (mai s'escriu a `Expense`), amb avís sense enllaç a qui
l'havia pujat; el document nou la tanca. Tot queda al registre de la marca (RN-M09-27)."""

from django.db import IntegrityError, transaction
from django.db.models import Exists, Q
from django.dispatch import Signal
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core import audit, files, mail
from apps.core.models import PrivateFile
from apps.core.permission_catalog import SCOPE_ALL
from apps.core.permissions import has_perm, scope_for

from .models import DocumentIllegibleMark, Expense
from .services import PAY, RECORD, ExpenseLocked, ExpenseRejected, _require, open_marks

Document = DocumentIllegibleMark.Document
OPEN_DOCUMENTS = "expenses.documents.open"  # C5
ILLEGIBLE_TEMPLATE = "avis-document-illegible"
DOCUMENT_ATTACHED = "expenses.document_attached"
MASKED_COPY_ATTACHED = "expenses.masked_copy_attached"
MASKING_NOT_NEEDED = "expenses.masking_not_needed"
MARKED_ILLEGIBLE = "expenses.document_marked_illegible"
DOCUMENT_REPLACED = "expenses.document_replaced"

# Els tipus que obre C5 (ENC-032: `files.register_access_check`).
FILE_KINDS = (
    PrivateFile.Kind.EXPENSE_INVOICE,
    PrivateFile.Kind.EXPENSE_BANK_PROOF,
    PrivateFile.Kind.EXPENSE_MASKED_COPY,
)

# M09-6: PDF, JPG o PNG.
DOCUMENT_TYPES = frozenset({"application/pdf", "image/jpeg", "image/png"})
_EXTENSION = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png"}
# document → (tipus de fitxer, permís per pujar-lo, nom). Els camps d'`Expense` són
# `<document>_file` i `<document>_masked_file`.
_FIELDS = {
    Document.INVOICE: (PrivateFile.Kind.EXPENSE_INVOICE, RECORD, "factura"),
    Document.PAYMENT_PROOF: (PrivateFile.Kind.EXPENSE_BANK_PROOF, PAY, "comprovant"),
}

# Senyal intern (M09-ajuts-8): l'apartat d'ajuts avisa el tresorer si el document és en una
# versió enviada d'un paquet (RN-M09A-18). Arguments: `expense`, `document`.
document_marked_illegible = Signal()


def sees_expenses(account, file=None, *, permissions=None) -> bool:
    """Veu els documents de qualsevol despesa: registrar-les (MG1) o pagar-les (MG2), totes. És
    el que demana la pantalla dels documents; obrir-los, a més, és C5."""
    return any(
        scope_for(account, code, permissions=permissions) == SCOPE_ALL for code in (RECORD, PAY)
    )


def _treasurer(by) -> None:
    """Marcar i emmascarar: qui paga despeses (MG2) i pot obrir el document (C5)."""
    _require(by, PAY)
    if not has_perm(by, OPEN_DOCUMENTS):
        raise Http404


def _check_not_destroyed(expense) -> None:
    """Un document nou tornaria a portar el nom que s'ha destruït (RN-M09-31)."""
    if expense.supplier.identity_destroyed:
        raise ExpenseRejected(
            _(
                "Els documents d'aquesta despesa es van destruir en vèncer el termini de "
                "conservació."
            )
        )


def _store(by, expense, uploaded, kind, name) -> PrivateFile:
    content_type = files.validate_upload(uploaded, allowed=DOCUMENT_TYPES)
    uploaded.seek(0)
    return files.store(
        uploaded.read(),
        owner=by.person,
        kind=kind,
        content_type=content_type,
        download_name=f"{name}-despesa-{expense.pk}.{_EXTENSION[content_type]}",
    )


def _open_mark(expense, document):
    return DocumentIllegibleMark.objects.filter(
        expense=expense, document=document, replaced_at__isnull=True
    ).first()


@transaction.atomic
def attach(expense: Expense, document: str, uploaded, *, by, request=None) -> PrivateFile:
    """Adjunta la factura (MG1) o el comprovant del banc (MG2). Si el document tenia una marca
    d'il·legible oberta, el nou la tanca (`replaced_at`) i el registre és de la marca; si ja n'hi
    ha un de vigent i llegible, es rebutja: no se substitueix cap justificant sense la marca."""
    kind, permission, name = _FIELDS[document]
    file_field, masked_field = f"{document}_file", f"{document}_masked_file"
    not_needed_field = f"{document}_masking_not_needed"
    _require(by, permission)
    expense = Expense.objects.select_for_update().get(pk=expense.pk)
    if expense.status == Expense.Status.ANNULLED:
        raise ExpenseLocked(_("Una despesa anul·lada no rep cap document."))
    _check_not_destroyed(expense)
    mark = _open_mark(expense, document)
    if getattr(expense, file_field) is not None and mark is None:
        raise ExpenseRejected(_("Aquesta despesa ja té el document. Si és il·legible, marca'l."))
    file = _store(by, expense, uploaded, kind, name)
    setattr(expense, file_field, file)
    setattr(expense, masked_field, None)  # el document nou necessita la seva còpia
    setattr(expense, not_needed_field, False)  # i que el tresorer el torni a mirar (T-M09-33)
    expense.save(update_fields=[file_field, masked_field, not_needed_field, "updated_at"])
    details = {"document": document, "file": str(file.pk)}
    if mark is None:
        audit.record(DOCUMENT_ATTACHED, actor=by, target=expense, details=details, request=request)
    else:
        mark.replaced_at = timezone.now()
        mark.save(update_fields=["replaced_at"])
        details = {"expense": expense.pk, "document": document, "new_file": str(file.pk)}
        audit.record(DOCUMENT_REPLACED, actor=by, target=mark, details=details, request=request)
    return file


@transaction.atomic
def attach_masked_copy(expense: Expense, document: str, uploaded, *, by, request=None):
    """El tresorer puja la còpia amb l'IBAN emmascarat d'un document vigent (CA-M09-24)."""
    _treasurer(by)
    expense = Expense.objects.select_for_update().get(pk=expense.pk)
    _check_not_destroyed(expense)
    if getattr(expense, f"{document}_file") is None:
        raise ExpenseRejected(_("Primer cal el document original."))
    name = f"{_FIELDS[document][2]}-emmascarat"
    file = _store(by, expense, uploaded, PrivateFile.Kind.EXPENSE_MASKED_COPY, name)
    setattr(expense, f"{document}_masked_file", file)
    expense.save(update_fields=[f"{document}_masked_file", "updated_at"])
    details = {"document": document, "file": str(file.pk)}
    audit.record(MASKED_COPY_ATTACHED, actor=by, target=expense, details=details, request=request)
    return file


@transaction.atomic
def set_masking_not_needed(
    expense: Expense, document: str, *, value: bool = True, by, request=None
):
    """T-M09-33 (P-550): el tresorer diu que el document vigent no porta dades bancàries de cap
    persona física (o ho desfà). Amb el valor anterior al registre."""
    _treasurer(by)
    field = f"{document}_masking_not_needed"
    expense = Expense.objects.select_for_update().get(pk=expense.pk)
    if getattr(expense, f"{document}_file") is None:
        raise ExpenseRejected(_("Primer cal el document original."))
    old = getattr(expense, field)
    if old != value:
        setattr(expense, field, value)
        expense.save(update_fields=[field, "updated_at"])
        audit.record(MASKING_NOT_NEEDED, actor=by, target=expense, field=field, old=old,
                     new=value, details={"document": document}, request=request)  # fmt: skip
    return expense


@transaction.atomic
def mark_illegible(
    expense: Expense, document: str, *, reason: str, by, request=None
) -> DocumentIllegibleMark:
    """Marca el document vigent com a il·legible (RN-M09-25). No escriu mai a la despesa."""
    _treasurer(by)
    reason = (reason or "").strip()
    if not reason:
        raise ExpenseRejected(_("Cal escriure el motiu."))
    expense = Expense.objects.get(pk=expense.pk)
    _check_not_destroyed(expense)
    file = getattr(expense, f"{document}_file")
    if file is None:
        raise ExpenseRejected(_("Aquesta despesa no té aquest document."))
    try:
        with transaction.atomic():
            mark = DocumentIllegibleMark.objects.create(
                expense=expense,
                document=document,
                file=file,
                reason=reason,
                marked_by=by,
                notified_person=file.owner,
            )
    except IntegrityError as error:
        raise ExpenseRejected(_("Aquest document ja està marcat com a il·legible.")) from error
    audit.record(
        MARKED_ILLEGIBLE,
        actor=by,
        target=mark,
        reason=reason,
        details={"expense": expense.pk, "document": document, "file": str(file.pk)},
        request=request,
    )
    _notify_uploader(mark)
    document_marked_illegible.send(sender=DocumentIllegibleMark, expense=expense, document=document)
    return mark


def _notify_uploader(mark: DocumentIllegibleMark) -> None:
    """Avís a qui l'havia pujat, a l'adreça de notificació dels seus comptes d'administrador
    actius (qui puja documents ho fa des de l'administració). Sense el document ni cap enllaç."""
    from apps.accounts.models import Account

    addresses = (
        Account.objects.filter(
            person=mark.notified_person, kind=Account.Kind.ADMIN, status=Account.Status.ACTIVE
        )
        .exclude(notification_email="")
        .values_list("notification_email", flat=True)
    )
    context = {
        "expense_id": mark.expense_id,
        "document": str(Document(mark.document).label),
        "reason": mark.reason,
    }
    for address in sorted(set(addresses)):
        mail.queue_email(
            ILLEGIBLE_TEMPLATE, to=address, person=mark.notified_person, context=context
        )


def illegible(expense: Expense, document: str) -> bool:
    return _open_mark(expense, document) is not None


def without_payment_proof():
    """«Sense comprovant» (RN-M09-25): pagades, sense comprovant o amb el comprovant il·legible.
    «Sense factura» és `services.without_invoice`."""
    return Expense.objects.filter(status=Expense.Status.PAID).filter(
        Q(payment_proof_file__isnull=True) | Exists(open_marks(Document.PAYMENT_PROOF))
    )


def pending_masking() -> list[tuple[Expense, str]]:
    """Documents vigents sense còpia emmascarada («not_detected», CA-M09-24), per al tresorer."""
    rows = Expense.objects.exclude(status=Expense.Status.ANNULLED).filter(
        Q(invoice_file__isnull=False, invoice_masked_file__isnull=True)
        | Q(payment_proof_file__isnull=False, payment_proof_masked_file__isnull=True)
    )
    return [
        (expense, document)
        for expense in rows.order_by("pk")
        for document in _FIELDS
        if getattr(expense, f"{document}_file_id")
        and masking_status(expense, document) == "not_detected"
    ]


def masking_status(expense: Expense, document: str) -> str:
    """«masked» (hi ha la còpia), «not_needed» (el tresorer diu que no porta dades bancàries de
    cap persona física, T-M09-33) o «not_detected» (encara per fer)."""
    if getattr(expense, f"{document}_masked_file_id"):
        return "masked"
    if getattr(expense, f"{document}_masking_not_needed"):
        return "not_needed"
    return "not_detected"


def shareable_file(expense: Expense, document: str):
    """El fitxer que pot sortir en una còpia compartible (RN-M09A-11): la còpia emmascarada o,
    si no cal, l'original; `None` si encara falta la còpia."""
    status = masking_status(expense, document)
    if status == "masked":
        return getattr(expense, f"{document}_masked_file")
    if status == "not_needed":
        return getattr(expense, f"{document}_file")
    return None
