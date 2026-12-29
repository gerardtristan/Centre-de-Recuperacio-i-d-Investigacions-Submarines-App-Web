"""Llista de lloguer per centre (T-M03-10; P-M03-D pas 5; RN-M03-18; CA-M03-07; MT9).

- `generate(activity, centre, by=…)`: les línies dels lloguers vius de l'activitat en el centre,
  agrupades per tipus i talla, amb una referència per participant (número d'inscripció i
  inicials; mai el nom complet ni el contacte [A validar: junta, S-M03-04]). El contingut **no es
  desa**: queda una `RentalList` amb l'empremta, qui i quan, i una entrada al registre.
- `to_csv(content)`: CSV per enviar pel canal del club, protegit contra fórmules.
- `mark_sent(rental_list, by=…)`: «enviada», una sola vegada.
- `centres_to_warn(activity)`: si l'activitat s'ha cancel·lat, els centres que ja tenien la llista
  (RN-M03-22; L-M03-05; CA-M03-22); si no, els que hi tenen material que ja no cal (`removed`;
  MAN-86). El que cobrin per la cancel·lació no es cobra als
  participants: és una despesa de l'activitat al 09.
"""

import csv
import hashlib
import io
import json
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models.functions import Cast
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.activities.models import Activity
from apps.core import audit
from apps.core.models import AuditEntry

from .access import require
from .costs import rentals_for
from .models import DiveCentre, EquipmentAssignment, EquipmentNeed, RentalList

MANAGE = "equipment.rental_lists.manage"  # MT9
GENERATED = "equipment.rental_list_generated"
SENT = "equipment.rental_list_sent"


@dataclass(frozen=True)
class RentalContent:
    rental_list: RentalList
    # (tipus, talla, quantitat, referències ordenades)
    lines: tuple[tuple[str, str, int, tuple[str, ...]], ...]


def reference(enrolment) -> str:
    """Número d'inscripció i inicials (RN-M03-18)."""
    person = enrolment.person
    initials = "".join(part[:1].upper() for part in (person.first_name, person.last_name) if part)
    return f"{enrolment.pk}-{initials}"


def _lines(activity, centre):
    groups: dict[tuple[str, str], list[str]] = {}
    rows = rentals_for(activity, centre).select_related("enrolment__person", "item")
    sizes = _sizes(activity)
    for row in rows:
        size = sizes.get((row.enrolment_id, row.equipment_type_id), "")
        groups.setdefault((row.equipment_type.name, size), []).append(reference(row.enrolment))
    return tuple(
        (name, size, len(refs), tuple(sorted(refs)))
        for (name, size), refs in sorted(groups.items())
    )


def _sizes(activity) -> dict:
    """La talla (o els litres) que el participant va dir que necessitava (T-M03-07)."""
    return {
        (n.enrolment_id, n.equipment_type_id): n.size or (str(n.litres) if n.litres else "")
        for n in EquipmentNeed.objects.filter(enrolment__activity=activity)
    }


def generate(activity, centre, *, by, now=None) -> RentalContent:
    require(by, MANAGE, activity)
    now = now or timezone.now()  # abans de llegir: el que es tregui entremig avisa (MAN-86)
    lines = _lines(activity, centre)
    fingerprint = hashlib.sha256(json.dumps(lines, ensure_ascii=False).encode()).hexdigest()
    with transaction.atomic():
        rental_list = RentalList.objects.create(
            activity=activity, centre=centre, generated_by=by,
            generated_at=now, fingerprint=fingerprint,
        )  # fmt: skip
        audit.record(
            GENERATED, actor=by, target=rental_list,
            details={"activity": activity.pk, "centre": centre.pk, "fingerprint": fingerprint},
        )  # fmt: skip
    return RentalContent(rental_list, lines)


def _safe(text: str) -> str:
    # Un text que comença com una fórmula no s'ha d'executar en obrir el CSV.
    return f"'{text}" if text[:1] in ("=", "+", "-", "@") else text


def to_csv(content: RentalContent) -> str:
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\n")
    writer.writerow([_("Material"), _("Talla"), _("Quantitat"), _("Referències")])
    for name, size, quantity, refs in content.lines:
        writer.writerow([_safe(name), _safe(size), quantity, " ".join(refs)])
    return out.getvalue()


def mark_sent(rental_list, *, by, now=None) -> RentalList:
    require(by, MANAGE, rental_list.activity)
    with transaction.atomic():
        row = RentalList.objects.select_for_update().get(pk=rental_list.pk)
        if row.sent_at is not None:
            raise ValidationError(_("Aquesta llista ja és enviada."))
        row.sent_at, row.sent_by = now or timezone.now(), by
        row.save(update_fields=["sent_at", "sent_by"])
        audit.record(SENT, actor=by, target=row, details={"fingerprint": row.fingerprint})
    return row


def removed():
    """Els lloguers trets que encara són a la darrera llista enviada al seu centre (MAN-86): hi eren
    quan es va generar i s'han cancel·lat després, a mà o perquè s'ha cancel·lat la inscripció o la
    classe. Quan es va treure cadascun ho diu el registre d'activitat. Deixen de sortir quan
    s'envia una llista nova, que ja no els porta."""
    cancelled = EquipmentAssignment.Status.CANCELLED
    last = RentalList.objects.filter(
        activity=models.OuterRef("activity"), centre=models.OuterRef("centre"),
        sent_at__isnull=False,
    ).order_by("-generated_at", "-pk")  # fmt: skip
    taken_out = AuditEntry.objects.filter(
        target_type=EquipmentAssignment._meta.label_lower,
        target_id=Cast(models.OuterRef("pk"), models.CharField()),
        field="status", new_value=cancelled, created_at__gt=models.OuterRef("listed_at"),
    )  # fmt: skip
    rows = EquipmentAssignment.objects.filter(status=cancelled, centre__isnull=False)
    rows = rows.annotate(listed_at=models.Subquery(last.values("generated_at")[:1]))
    return rows.filter(models.Exists(taken_out), created_at__lte=models.F("listed_at"))


def centres_to_warn(activity) -> list[DiveCentre]:
    if activity.status == Activity.Status.CANCELLED:
        sent = RentalList.objects.filter(activity=activity, sent_at__isnull=False)
    else:
        sent = removed().filter(activity=activity)
    return list(DiveCentre.objects.filter(pk__in=sent.values("centre_id")).order_by("name"))


def unsent(activity) -> list[RentalList]:
    """La darrera llista de cada centre, si no s'ha enviat (motiu de «material pendent»,
    RN-M03-13). Tornar-la a generar no deixa enrere les anteriors com a pendents."""
    latest: dict[int, RentalList] = {}
    for row in RentalList.objects.filter(activity=activity).order_by("generated_at", "pk"):
        latest[row.centre_id] = row
    return [row for row in latest.values() if row.sent_at is None]
