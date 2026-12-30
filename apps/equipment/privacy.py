"""RGPD del 03 (ENC-021; L-M03-07; M03-12; decisions 028 i 058, punt 7). Es registra a la base
comuna des de `EquipmentConfig.ready`; la 00 no importa el mòdul.

- **Exportació:** les necessitats (què porta, talla i litres) i les assignacions de material de les
  inscripcions de la persona, sense dades d'altres persones. La nota de l'assignació l'escriu
  l'administració: va a les notes (`admin_notes`), no a l'exportació pròpia.
- **Anonimització:** les necessitats i les assignacions es queden, lligades a la inscripció de la
  persona ja anonimitzada: els costos de l'activitat no canvien (L-M03-07). La nota, text lliure,
  passa a un text neutre. El càrrec del lloguer no es toca: la 00 en bloqueja la identitat. Les
  entrades del registre de les assignacions passen a la referència (`audit_targets`); de les del
  càrrec del lloguer, només el motiu, que en anul·lar-lo es copia de la nota (`audit_reasons`).
"""

from django.utils.translation import gettext as _

from apps.core.privacy import note

from . import rental_charges
from .models import EquipmentAssignment, EquipmentNeed


def _needs(person):
    return EquipmentNeed.objects.filter(enrolment__person=person).select_related(
        "enrolment__activity", "equipment_type"
    )


def _assignments(person):
    return EquipmentAssignment.objects.filter(enrolment__person=person).select_related(
        "activity", "equipment_type"
    )


def export_personal_data(person) -> dict:
    return {
        "necessitats": [
            {
                "activitat": str(need.enrolment.activity),
                "tipus": need.equipment_type.name,
                "porta_el_seu": need.brings_own,
                "talla": need.size,
                "litres": need.litres,
                "no_li_cal_res_mes": need.enough,
            }
            for need in _needs(person).order_by("pk")
        ],
        "assignacions": [
            {
                "activitat": str(row.activity),
                "tipus": row.equipment_type.name,
                "origen": row.get_origin_display(),
                "estat": row.get_status_display(),
                "preu_per_al_participant_centims": row.participant_price_cents,
                # Amb els càrrecs apagats no en surt cap (ENC-151 b).
                "preu_nou_per_acceptar_centims": (
                    row.proposed_price_cents if rental_charges.enabled() else None
                ),
                "lliurada_el": row.delivered_at,
                "retornada_el": row.returned_at,
            }
            for row in _assignments(person).order_by("created_at", "pk")
        ],
    }


def admin_notes(person) -> list[dict]:
    return [
        note(f"equipment.assignment.{row.pk}", _("Nota del material «%(type)s» a «%(activity)s»")
             % {"type": row.equipment_type.name, "activity": row.activity},
             row.created_at, row.note)
        for row in _assignments(person).exclude(note="")
    ]  # fmt: skip


def audit_targets(person) -> dict:
    ids = list(_assignments(person).values_list("pk", flat=True))
    return {"equipment.equipmentassignment": ids} if ids else {}


def audit_reasons(person) -> dict:
    rentals = _assignments(person).filter(charge__isnull=False)
    return {"core.charge": list(rentals.values_list("charge_id", flat=True))}


def anonymise(person, *, by, request=None) -> None:
    _assignments(person).exclude(note="").update(note=_("Esborrat RGPD de la persona."))
