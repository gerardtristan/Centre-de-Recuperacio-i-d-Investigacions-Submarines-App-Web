"""RGPD del 06 (ENC-011; M06-8 `licences.export_personal_data` i `licences.anonymise`; M06-12;
L-M06-06; decisions 028 i 058, punt 7). Es registra a la base comuna des de `LicencesConfig.ready`;
la 00 no importa el mòdul.

- **Exportació:** les llicències de la persona, també les sol·licitades (una sol·licitud del 06 és
  una llicència «Sol·licitada»), i les propostes de devolució, sense dades d'altres persones. Els
  motius de la cancel·lació i de la decisió de la devolució els escriu l'administració: van a les
  notes (`admin_notes`), no a l'exportació pròpia.
- **Anonimització** (dins la transacció de la 00, amb la persona ja anonimitzada): la llicència no
  s'esborra; se'n buida el número federatiu, l'únic identificador propi, i els motius (text lliure)
  passen a un text neutre, perquè una cancel·lada ha de tenir motiu (restricció de la base de
  dades). El càrrec i el cobrament no es toquen: la 00 en bloqueja la identitat abans
  (`locked_data.lock`). Les entrades del registre de les llicències passen a la referència
  (`audit_targets`); de les del càrrec, només el motiu, que és el de la cancel·lació
  (`audit_reasons`).
- **Documents** (ENC-134; RN-M06-29): a l'exportació, les dades de cada un, també dels ja esborrats;
  el fitxer s'obre a part, amb registre. En anonimitzar, el fitxer el fa caducar la 00
  (`ERASABLE_KINDS`) i la fila es queda sense fitxer i sense el motiu escrit a mà.
- **No s'esborra** mentre té una llicència pagada o tramitada que la federació encara no ha emès
  (`blockers`; P-1041 A, decisió 131): la federació necessita la identitat per emetre-la.
"""

from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core.privacy import note

from .models import Licence, LicenceAttachment, LicenceRefundProposal

NOT_ISSUED = (Licence.Status.PAID, Licence.Status.FILED)


def _licences(person):
    return Licence.objects.filter(person=person).select_related("licence_type")


def _proposals(person):
    return LicenceRefundProposal.objects.filter(licence__person=person).select_related(
        "licence__licence_type"
    )


def _attachments(person):
    return LicenceAttachment.objects.filter(
        Q(licence__person=person) | Q(filing__person=person)
    ).select_related("document_type", "uploaded_by", "licence__licence_type")


def export_personal_data(person) -> dict:
    return {
        "llicencies": [
            {
                "tipus": licence.licence_type.name,
                "estat": licence.get_status_display(),
                "origen": licence.get_origin_display(),
                "inici": licence.starts_on,
                "caducitat": licence.expires_on,
                "numero_federatiu": licence.federation_number,
                "preu_centims": licence.price_cents,
                "sollicitada_el": licence.created_at,
            }
            for licence in _licences(person).order_by("created_at", "pk")
        ],
        "propostes_de_devolucio": [
            {
                "llicencia": p.licence.licence_type.name,
                "import_centims": p.amount_cents,
                "estat": p.get_status_display(),
                "data": p.created_at,
                "decidida_el": p.decided_at,
            }
            for p in _proposals(person).order_by("created_at", "pk")
        ],
        "documents": [
            {
                "tipus": a.document_type.name,
                "llicencia": a.licence.licence_type.name if a.licence_id else _("Homologació"),
                "pujat_el": a.uploaded_at,
                "pujat_per": _("Tu") if a.uploaded_by.person_id == person.pk else _("El club"),
                "esborrat_el": a.removed_at,
                "per_que_s_ha_esborrat": a.get_removal_display(),
            }
            for a in _attachments(person).order_by("uploaded_at", "pk")
        ],
    }


def admin_notes(person) -> list[dict]:
    found = [
        note(f"licences.licence.{licence.pk}", _("Cancel·lació de la llicència «%(type)s»")
             % {"type": licence.licence_type.name}, licence.updated_at, licence.cancellation_reason)
        for licence in _licences(person).exclude(cancellation_reason="")
    ]  # fmt: skip
    found += [
        note(f"licences.document.{a.pk}", _("Retirada del document «%(type)s»")
             % {"type": a.document_type.name}, a.removed_at, a.removal_reason)
        for a in _attachments(person).exclude(removal_reason="")
    ]  # fmt: skip
    return found + [
        note(f"licences.refund.{p.pk}", _("Decisió de la devolució de la llicència «%(type)s»")
             % {"type": p.licence.licence_type.name}, p.decided_at, p.decision_note)
        for p in _proposals(person).exclude(decision_note="")
    ]  # fmt: skip


def audit_targets(person) -> dict:
    ids = list(_licences(person).values_list("pk", flat=True))
    documents = list(_attachments(person).values_list("pk", flat=True))
    targets = {"licences.licence": ids, "licences.licenceattachment": documents}
    return {label: pks for label, pks in targets.items() if pks}


def audit_reasons(person) -> dict:
    charged = _licences(person).filter(charge__isnull=False)
    return {"core.charge": list(charged.values_list("charge_id", flat=True))}


def blockers(person) -> list[str]:
    if not _licences(person).filter(status__in=NOT_ISSUED).exists():
        return []
    return [
        _(
            "Té una llicència pagada o tramitada que la federació encara no ha emès: l'esborrat "
            "no es pot aprovar fins que s'emeti o es cancel·li."
        )
    ]


def anonymise(person, *, by, request=None) -> None:
    neutral = _("Esborrat RGPD de la persona.")
    for licence in _licences(person).exclude(federation_number="", cancellation_reason=""):
        licence.federation_number = ""
        if licence.cancellation_reason:
            licence.cancellation_reason = neutral
        # `save` puja la versió (RN-M06-17): la còpia del 01 ho veu a la comprovació diària.
        licence.save(update_fields=["federation_number", "cancellation_reason", "updated_at"])
    _proposals(person).exclude(reason="").update(reason=neutral)
    _proposals(person).exclude(decision_note="").update(decision_note=neutral)
    attachments = LicenceAttachment.objects.filter(pk__in=_attachments(person).values("pk"))
    attachments.exclude(removal_reason="").update(removal_reason=neutral)
    attachments.filter(file__isnull=False).update(
        file=None,
        removal=LicenceAttachment.Removal.ERASED,
        removed_by=by if isinstance(by, Account) else None,  # o la tasca de les baixes
        removed_at=timezone.now(),
    )
