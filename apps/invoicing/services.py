"""Facturació d'un cobrament i factura manual (T-M09-19; RN-M09-17, 19 i 29; CA-M09-16, 17 i 19).

Tot va darrere de l'ajust `billing.enabled_charge_kinds` (VC-34), que neix buit: la facturació
està desactivada i el justificant és el rebut del 05b fins que es responguin la P-02 i la P-47 i
la junta l'activi. El número el dona el servei (`providers`); el 09 no numera mai."""

import logging
import re
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from apps.core import audit, business_settings, files, mail, notices
from apps.core.charges import euros
from apps.core.models import Charge, PrivateFile
from apps.core.permissions import accounts_with_perm, has_perm
from apps.treasury.models import Movement

from .models import Invoice, InvoiceLine
from .providers import InvoiceData, InvoiceLineData, ProviderError, get_provider

ENABLED_KINDS = "billing.enabled_charge_kinds"  # VC-34
ISSUE = "expenses.invoices.issue"  # MG9
ACTOR = audit.system("invoicing")
INVOICE_ISSUED = "invoicing.invoice_issued"
INVOICE_FAILED = "invoicing.invoice_failed"
INVOICE_ABANDONED = "invoicing.invoice_abandoned"
PDF_NOT_STORED = "invoicing.pdf_not_stored"
SERIES_GAP = "invoicing.series_gap"
SERIES_GAP_TEMPLATE = "avis-salt-serie-factures"
PAY_EXPENSES = "expenses.pay"  # MG2: qui rep els avisos del tresorer (P-473)
MANUAL_REQUESTED = "invoicing.manual_requested"
RECTIFICATION_REQUESTED = "invoicing.rectification_requested"
_TRAILING_NUMBER = re.compile(r"(\d+)$")
logger = logging.getLogger(__name__)


class InvoicingDisabled(ValidationError):
    """RN-M09-19: la facturació no està activada."""


class AlreadyRectified(ValidationError):
    """La devolució ja té la seva rectificativa, o la factura ja està rectificada del tot."""


def check_enabled_kinds(value) -> None:
    """La comprovació de l'ajust (la registra `apps.InvoicingConfig.ready`): només tipus de
    càrrec que existeixen. Buit vol dir facturació desactivada."""
    allowed = {kind.upper() for kind in Charge.Kind.values}
    unknown = set(business_settings.split_list(value)) - allowed
    if unknown:
        raise ValidationError(
            gettext("Tipus de càrrec desconeguts: %(codes)s.")
            % {"codes": ", ".join(sorted(unknown))}
        )


def enabled_kinds(on=None) -> set[str]:
    return {
        code.lower()
        for code in business_settings.split_list(business_settings.get(ENABLED_KINDS, on))
    }


def _customer(invoice) -> tuple[str, str]:
    person = invoice.customer_person
    if person is None:
        return invoice.customer_name, invoice.customer_tax_id
    return f"{person.first_name} {person.last_name}".strip(), person.id_document_number


def _number_value(number: str) -> int | None:
    match = _TRAILING_NUMBER.search(number)
    return int(match.group(1)) if match else None


def _check_series(invoice) -> None:
    """RN-M09-17 (CA-M09-17): la sèrie no pot tenir salts. Un salt queda al registre i avisa el
    tresorer per correu."""
    numbers = [
        _number_value(n)
        for n in Invoice.objects.filter(series=invoice.series, status=Invoice.Status.ISSUED)
        .exclude(pk=invoice.pk)
        .values_list("number", flat=True)
    ]
    previous = max(filter(None, numbers), default=None)
    current = _number_value(invoice.number)
    if previous is not None and current != previous + 1:
        audit.record(
            SERIES_GAP,
            actor=ACTOR,
            target=invoice,
            details={"series": invoice.series, "expected": previous + 1, "got": current},
        )
        _notify_gap(invoice.series, previous + 1, current)


def _notify_gap(series: str, expected: int, got: int | None) -> None:
    """Un correu a cada adreça de qui té MG2 (d'inici el tresorer i l'administrador, com a la
    P-473). Només la sèrie i els números: cap dada del client."""
    sent = set()
    for account in accounts_with_perm(PAY_EXPENSES, write=True):
        address = account.notification_email
        if address and address not in sent:
            context = {"series": series, "expected": expected, "got": got}
            mail.queue_email(
                SERIES_GAP_TEMPLATE, to=address, person=account.person, context=context
            )
            sent.add(address)


def _notify_failed(invoice: Invoice) -> None:
    """L-M09-06: l'avís a la safata de qui té MG2 (P-473), sense cap dada del client."""
    text = gettext(
        "El servei de facturació ha fallat amb la factura núm. intern %(pk)s (%(total)s). "
        "Es torna a demanar cada dia."
    ) % {"pk": invoice.pk, "total": euros(invoice.total_cents)}
    for account in accounts_with_perm(PAY_EXPENSES, write=True):
        url = ""
        if has_perm(account, ISSUE, write=True):
            url = reverse("administration:invoice_failed")
        notices.create(account, gettext("Una factura no s'ha pogut emetre"), text, url)


def _send(invoice: Invoice) -> Invoice:
    """Demana la factura al servei. Si no respon o torna un número repetit, queda «fallida» i al
    registre, i `retry_failed` la torna a demanar (L-M09-06)."""
    name, tax_id = _customer(invoice)
    data = InvoiceData(
        series=invoice.series,
        customer_name=name,
        customer_tax_id=tax_id,
        base_cents=invoice.base_cents,
        tax_cents=invoice.tax_cents,
        total_cents=invoice.total_cents,
        lines=tuple(
            InvoiceLineData(line.description, line.quantity, line.unit_cents, line.total_cents)
            for line in invoice.lines.all()
        ),
        rectifies_number=invoice.rectifies.number if invoice.rectifies_id else "",
    )
    provider = get_provider()
    invoice.attempts += 1
    try:
        issued = (provider.rectify if invoice.rectifies_id else provider.issue)(data)
        if Invoice.objects.filter(series=invoice.series, number=issued.number).exists():
            raise ProviderError(f"Número repetit: {issued.number}")
    except ProviderError as error:
        invoice.status = Invoice.Status.FAILED
        invoice.save()
        audit.record(INVOICE_FAILED, actor=ACTOR, target=invoice, details={"error": str(error)})
        if invoice.attempts == 1:  # un reintent que torna a fallar no avisa cada dia
            _notify_failed(invoice)
        return invoice
    invoice.number, invoice.provider_ref, invoice.qr_payload = (
        issued.number,
        issued.provider_ref,
        issued.qr,
    )
    invoice.issued_on, invoice.status = timezone.localdate(), Invoice.Status.ISSUED
    invoice.save()
    audit.record(INVOICE_ISSUED, actor=ACTOR, target=invoice, details={"number": invoice.number})
    _store_pdf(invoice, issued.pdf)
    _check_series(invoice)
    return invoice


def _pdf_owner(invoice: Invoice):
    """De qui és el fitxer (`PrivateFile.owner`): el client, si és una persona; la d'una empresa
    és del club, sense persona propietària, i només l'obre MG9 (decisió 108, P-592 C,
    provisional; T-M09-32)."""
    return invoice.customer_person if invoice.customer_person_id else None


def _store_pdf(invoice: Invoice, pdf: bytes) -> None:
    """T-M09-19: el PDF del servei, desat xifrat (ISSUED_INVOICE, 051). El número ja és emès: si
    no es pot desar, la factura no torna a «fallida» (en demanaria una altra i faria un salt);
    queda sense PDF i al registre."""
    owner = _pdf_owner(invoice)
    try:
        if not pdf:
            raise ValueError("sense PDF")
        with transaction.atomic():  # punt de desat: un error no trenca la transacció de fora
            invoice.pdf_file = files.store(
                pdf,
                owner=owner,
                kind=PrivateFile.Kind.ISSUED_INVOICE,
                content_type="application/pdf",
                download_name=f"factura-{invoice.number}.pdf",
            )
    except Exception as error:  # noqa: BLE001 - el número ja és emès i no es pot perdre
        audit.record(PDF_NOT_STORED, actor=ACTOR, target=invoice, details={"error": str(error)})
        return
    invoice.save(update_fields=["pdf_file"])


def on_charge_paid(event) -> None:
    """Subscriptor de `charge.paid` (049): la factura ordinària d'un càrrec pagat, si la
    facturació està activada per al seu tipus (CA-M09-19). Idempotent per càrrec (CA-M09-16)."""
    charge = Charge.objects.select_related("person").get(pk=event.payload["charge"])
    # L'esdeveniment pot arribar tard: si el pagament ja s'ha retornat o anul·lat, cap factura. Si
    # es torna a pagar, n'arriba un altre.
    if charge.status != Charge.Status.PAID or charge.kind not in enabled_kinds():
        return
    invoice, created = Invoice.objects.get_or_create(
        series=Invoice.Series.ORDINARY,
        charge=charge,
        defaults={
            "customer_person": charge.person,
            # L'IVA per tipus de càrrec és de la T-M09-27 [A verificar: gestoria].
            "base_cents": charge.amount_cents,
            "tax_cents": 0,
            "total_cents": charge.amount_cents,
        },
    )
    if not created:
        return
    InvoiceLine.objects.create(
        invoice=invoice,
        description=charge.concept,
        quantity=1,
        unit_cents=charge.amount_cents,
        total_cents=charge.amount_cents,
    )
    _send(invoice)


def retry_failed() -> int:
    """Torna a demanar les factures fallides (tasca `invoicing.retry_failed`, cada dia). Amb la
    facturació apagada no fa res. Una factura amb un error no atura les altres: es torna a provar
    l'endemà. Torna quantes s'emeten."""
    # shortcut: el servei no rep cap clau; si va emetre la factura i la resposta es va perdre, en
    # faria una altra. Cal abans de connectar un servei real (P-293).
    if not enabled_kinds():
        return 0
    issued = 0
    failed = Invoice.objects.filter(status=Invoice.Status.FAILED).order_by("pk")
    for pk in list(failed.values_list("pk", flat=True)):
        try:
            with transaction.atomic():
                invoice = failed.select_for_update().filter(pk=pk).first()
                if invoice is not None:  # si no, una altra execució l'ha emesa mentrestant
                    issued += _send(invoice).status == Invoice.Status.ISSUED
        except Exception:
            logger.exception("No s'ha pogut tornar a demanar la factura %s", pk)
    return issued


def require(by) -> None:
    if not has_perm(by, ISSUE, write=True):
        raise Http404


@transaction.atomic
def abandon(invoice, *, reason, by) -> Invoice:
    """P-1086 A (decisió 130): tanca una factura fallida com a «no s'emetrà», amb motiu. És un
    estat final: la factura es conserva, no es torna a demanar mai més (`retry_failed` només
    mira les fallides, i el seu càrrec ja en té una) i deixa d'aturar l'esborrat de la persona.
    Demana MG9; val també amb la facturació apagada."""
    require(by)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal el motiu per tancar la factura."))
    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if invoice.status != Invoice.Status.FAILED:  # un reintent l'ha emès, o ja és tancada
        raise ValidationError(_("Només es pot tancar una factura fallida."))
    invoice.status = Invoice.Status.ABANDONED
    invoice.save(update_fields=["status"])
    audit.record(
        INVOICE_ABANDONED,
        actor=by,
        target=invoice,
        field="status",
        old=Invoice.Status.FAILED,
        new=Invoice.Status.ABANDONED,
        reason=reason,
    )
    return invoice


@transaction.atomic
def issue_manual(*, customer_name, customer_tax_id, lines, by, key=None) -> Invoice:
    """`invoicing.issue_manual` (M09-8): una factura a una empresa, amb línies (descripció,
    quantitat, preu unitari en cèntims). Demana MG9 i la facturació activada. `key` és la clau
    del formulari: enviat dues vegades (un doble clic), torna la mateixa factura."""
    require(by)
    if not enabled_kinds():
        raise InvoicingDisabled(_("La facturació no està activada."))
    customer_name, customer_tax_id = customer_name.strip(), customer_tax_id.strip()
    if not customer_name or not customer_tax_id or len(customer_tax_id) > 20:
        raise ValidationError(_("Cal el nom i el NIF o CIF del client."))
    rows = []
    for description, quantity, unit_cents in lines:
        description = (description or "").strip()
        valid = all(isinstance(v, int) and not isinstance(v, bool) for v in (quantity, unit_cents))
        if (
            not description
            or len(description) > 200
            or not valid
            or quantity <= 0
            or unit_cents < 0
        ):
            raise ValidationError(_("Cada línia porta descripció, quantitat i preu en cèntims."))
        rows.append((description, quantity, unit_cents))
    if not rows:
        raise ValidationError(_("Una factura porta almenys una línia."))
    total = sum(quantity * unit for _description, quantity, unit in rows)
    # Dues peticions alhora: la segona s'espera a l'índex únic fins que la primera acaba.
    invoice, created = Invoice.objects.get_or_create(
        request_key=key or uuid4(),
        defaults={
            "series": Invoice.Series.ORDINARY,
            "customer_name": customer_name[:140],
            "customer_tax_id": customer_tax_id,
            "base_cents": total,
            "tax_cents": 0,
            "total_cents": total,
        },
    )
    if not created:
        sent = list(invoice.lines.values_list("description", "quantity", "unit_cents"))
        if (invoice.customer_name, invoice.customer_tax_id, sent) != (
            customer_name[:140],
            customer_tax_id,
            rows,
        ):
            raise ValidationError(
                _(
                    "Aquest formulari ja s'ha enviat amb unes altres dades. Torna a obrir la "
                    "pàgina per fer una altra factura."
                )
            )
        return invoice
    InvoiceLine.objects.bulk_create(
        InvoiceLine(invoice=invoice, description=d, quantity=q, unit_cents=u, total_cents=q * u)
        for d, q, u in rows
    )
    audit.record(MANUAL_REQUESTED, actor=by, target=invoice, details={"total_cents": total})
    return _send(invoice)


@transaction.atomic
def issue_rectification(invoice, refund_movement, *, reason, by) -> Invoice:
    """`invoicing.issue_rectification` (T-M09-20; RN-M09-18; CA-M09-18): la rectificativa (sèrie
    R) d'una devolució, total o parcial, lligada a la factura original i per l'import de la
    devolució. Una devolució sense factura (L-M09-08) no en té: es rebutja amb el motiu."""
    require(by)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Una rectificativa porta el motiu."))
    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
    refund = Movement.objects.select_related("payment").get(pk=refund_movement.pk)
    if invoice.series != Invoice.Series.ORDINARY or invoice.status != Invoice.Status.ISSUED:
        raise ValidationError(_("Només es rectifica una factura ordinària emesa."))
    if (
        refund.kind != Movement.Kind.REFUND
        or invoice.charge_id is None
        or refund.payment is None
        or refund.payment.charge_id != invoice.charge_id
    ):
        raise ValidationError(_("Aquesta devolució no és del cobrament d'aquesta factura."))
    if Invoice.objects.filter(refund_movement=refund).exists():
        raise AlreadyRectified(_("Aquesta devolució ja té la seva rectificativa."))
    rectified = sum(
        invoice.rectifications.exclude(
            status__in=[Invoice.Status.FAILED, Invoice.Status.ABANDONED]
        ).values_list("total_cents", flat=True)
    )
    if rectified + refund.amount_cents > invoice.total_cents:
        raise AlreadyRectified(_("La rectificativa passaria de l'import de la factura."))
    rectification = Invoice.objects.create(
        series=Invoice.Series.RECTIFYING,
        rectifies=invoice,
        refund_movement=refund,
        customer_person=invoice.customer_person,
        customer_name=invoice.customer_name,
        customer_tax_id=invoice.customer_tax_id,
        base_cents=refund.amount_cents,
        tax_cents=0,
        total_cents=refund.amount_cents,
    )
    InvoiceLine.objects.create(
        invoice=rectification,
        description=(gettext("Rectificació de la factura %(number)s") % {"number": invoice.number})[
            :200
        ],
        quantity=1,
        unit_cents=refund.amount_cents,
        total_cents=refund.amount_cents,
    )
    audit.record(
        RECTIFICATION_REQUESTED,
        actor=by,
        target=rectification,
        reason=reason,
        details={"rectifies": invoice.number, "refund": refund.pk},
    )
    return _send(rectification)
