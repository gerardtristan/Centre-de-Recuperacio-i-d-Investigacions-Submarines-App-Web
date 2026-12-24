"""RGPD de la facturació (ENC-021; M09-8 `invoicing.export_personal_data` i `invoicing.block`;
M09-12; L-M09-07; decisions 028 i 058, punt 7). Es registra a la base comuna des de
`InvoicingConfig.ready`; la 00 no importa el mòdul.

- **Exportació:** les factures a nom de la persona (sèrie, número, data, estat i imports).
- **Bloqueig, no anonimització:** les factures no s'esborren ni es modifiquen. La fila no porta
  cap dada personal (només la persona); la identitat del client la bloqueja la 00, xifrada, amb
  el càrrec de la factura (`locked_data.lock`: una factura a una persona sempre neix d'un càrrec).
  El PDF porta el nom i el document: es conserva, però la vista de fitxers ja no l'obre
  (`pdf_can_open`). Només s'obre amb M13 i un motiu, des de «Dades bloquejades»
  (`locked_data.open_file`; P-1045 B, decisió 128). Passat el termini legal,
  `locked_data.destroy_expired_files` el destrueix, si l'interruptor és encès (P-1074); la fila no
  canvia mai (RN-M09-31). Les entrades del registre de les factures no
  porten dades personals i no se substitueixen, com les dels càrrecs; només el motiu, passat el
  termini legal (`economic_reasons`; P-1234 C, decisió 132).
- **No s'esborra** mentre té una factura demanada o fallida (`blockers`; P-1046 A, decisió 128): si
  s'emetés després, sortiria a nom de la referència. Una de tancada com a «no s'emetrà» ja no
  l'atura (`services.abandon`; P-1086 A, decisió 130).
"""

from django.db.models import Max
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.core.models import Person

from .models import Invoice


def _invoices(person):
    return Invoice.objects.filter(customer_person=person)


def export_personal_data(person) -> dict:
    return {
        "factures": [
            {
                "serie": invoice.get_series_display(),
                "numero": invoice.number,
                "data": invoice.issued_on,
                "estat": invoice.get_status_display(),
                "base_centims": invoice.base_cents,
                "iva_centims": invoice.tax_cents,
                "total_centims": invoice.total_cents,
            }
            for invoice in _invoices(person).order_by("pk")
        ]
    }


def describe(person) -> list[str]:
    count = _invoices(person).filter(status=Invoice.Status.ISSUED).count()
    if not count:
        return []
    return [
        ngettext(
            "Té %(count)s factura a nom seu: es conserva, bloquejada, fins al final del termini "
            "legal, i el PDF només s'obre amb motiu, des de «Dades bloquejades».",
            "Té %(count)s factures a nom seu: es conserven, bloquejades, fins al final del "
            "termini legal, i els PDF només s'obren amb motiu, des de «Dades bloquejades».",
            count,
        )
        % {"count": count}
    ]


def blockers(person) -> list[str]:
    waiting = _invoices(person).filter(status__in=[Invoice.Status.REQUESTED, Invoice.Status.FAILED])
    return [
        _(
            "Té una factura pendent d'emetre (núm. intern %(pk)s): l'esborrat no es pot aprovar "
            "fins que el servei de facturació l'hagi emesa o el tresorer la tanqui, amb motiu, a "
            "«Factures fallides»."
        )
        % {"pk": pk}
        for pk in waiting.order_by("pk").values_list("pk", flat=True)
    ]


def pdf_can_open(file) -> bool:
    """Guarda d'`ISSUED_INVOICE`: el PDF d'una persona anonimitzada no s'obre per la vista de
    fitxers, sense motiu (bloqueig); vegeu `locked_data.open_file`."""
    return file.owner_id is None or file.owner.status == Person.Status.ACTIVE


def last_issued_on(person_id):
    """L'última factura emesa a la persona: allarga el termini legal de la identitat bloquejada i
    del PDF (ENC-041). Una rectificativa pot ser d'anys després de l'últim pagament."""
    invoices = Invoice.objects.filter(customer_person=person_id)
    return invoices.aggregate(last=Max("issued_on"))["last"]


def audit_targets(person) -> dict:
    return {}


def anonymise(person, *, by, request=None) -> None:
    """Res a fer a la fila: vegeu el docstring del mòdul (`invoicing.block`)."""


def economic_reasons(person) -> list[tuple]:
    """Els motius de tancar o de rectificar una factura només són al registre d'activitat."""
    return [(_invoices(person), "")]
