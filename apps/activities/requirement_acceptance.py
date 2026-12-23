"""Acceptar els requisits que falten a un participant (R18-08; P-1104; RN-M02-65; AC30).

Qui té AC30 (per defecte, el responsable de cursos i sortides i l'administrador) accepta, amb
**motiu obligatori**, el que faltava a una inscripció concreta («Requisits per revisar»: nivell,
especialitats, llicència o edat; RN-M02-10, 27, 28 i 33). **Només afecta aquella inscripció**: no
canvia cap dada de la persona ni cap titulació, ni l'estat ni el preu de la inscripció. Queda a la
inscripció (qui, quan i el motiu) i al registre d'activitat (qui, quan, el motiu i què faltava).

- **Sense dades de salut** (RN-M02-17): ho diu l'ajuda del camp; el motiu és text lliure.
- Una inscripció que no porta cap requisit per revisar, o que ja ha acabat (cancel·lada o
  caducada), no s'accepta; una de ja acceptada tampoc (no es torna a acceptar amb un altre motiu).
- Sense AC30, «no trobat» (`permissions.require`), també fora d'una vista.

**Si una titulació desapareix** (`rechecked`; RN-M02-66, P-1117 C, decisió 131): quan la persona en
retira una de declarada o la secretaria la rebutja, es torna a mirar què li falta a cada activitat
on continua inscrita. Si ha canviat, la inscripció ho diu i l'acceptació que hi havia es treu,
perquè era per a una altra cosa. **Ningú no perd la plaça.**
"""

from contextlib import contextmanager

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit

from . import permissions, requirements, states
from .models import Enrolment

ACCEPTED = "activities.enrolment.requirements_accepted"
RECHECKED = "activities.enrolment.requirements_rechecked"
MIN_REASON = 10  # un «ok» no és un motiu
MAX_REASON = 500


def needs_acceptance(enrolment) -> bool:
    """Hi ha requisits per revisar i encara ningú no els ha acceptat (i la inscripció és viva)."""
    return (
        bool(enrolment.requirements_warning)
        and enrolment.requirements_accepted_at is None
        and enrolment.status in Enrolment.LIVE
    )


def _reason(text) -> str:
    text = (text or "").strip()
    if len(text) < MIN_REASON:
        raise ValidationError(
            _("Cal explicar el motiu (almenys %(min)s caràcters).") % {"min": MIN_REASON}
        )
    if len(text) > MAX_REASON:
        raise ValidationError(
            _("El motiu no pot passar de %(max)s caràcters.") % {"max": MAX_REASON}
        )
    return text


def accept(enrolment, *, by, reason, request=None) -> Enrolment:
    """Accepta els requisits que falten a `enrolment`, amb motiu."""
    permissions.require(by, permissions.REQUIREMENTS_ACCEPT, enrolment.activity, request=request)
    reason = _reason(reason)
    with transaction.atomic():
        row = Enrolment.objects.select_for_update(of=("self",)).get(pk=enrolment.pk)
        if row.requirements_accepted_at is not None:
            raise ValidationError(_("Els requisits d'aquesta inscripció ja estan acceptats."))
        if not row.requirements_warning:
            raise ValidationError(_("Aquesta inscripció no té cap requisit per revisar."))
        if row.status not in Enrolment.LIVE:
            raise ValidationError(_("Aquesta inscripció ja no és vigent."))
        row.requirements_accepted_at = timezone.now()
        row.requirements_accepted_by = by
        row.requirements_accepted_reason = reason
        row.save(
            update_fields=[
                "requirements_accepted_at",
                "requirements_accepted_by",
                "requirements_accepted_reason",
                "updated_at",
            ]
        )
        audit.record(
            ACCEPTED,
            actor=by,
            target=row,
            reason=reason,
            details={"activity": row.activity_id, "missing": row.requirements_warning},
            request=request,
        )
    return row


@contextmanager
def rechecked(person, *, by, request=None):
    """Embolcalla el canvi de les titulacions de `person`, dins la transacció de qui el fa."""
    rows = list(
        Enrolment.objects.select_for_update(of=("self",))
        .filter(
            person=person,
            status__in=Enrolment.LIVE,
            activity__status__in=states.EDITABLE_STATUSES,
        )
        .select_related("activity__min_level")
        .order_by("pk")
    )
    before = [requirements.check(row.activity, person).warning_text for row in rows]
    yield
    for row, old in zip(rows, before, strict=True):
        new = requirements.check(row.activity, person).warning_text
        if new == old:
            continue
        audit.record(
            RECHECKED, actor=by, target=row, field="requirements_warning",
            old=row.requirements_warning, new=new,
            details={"was_accepted": row.requirements_accepted_at is not None}, request=request,
        )  # fmt: skip
        row.requirements_warning = new
        row.requirements_accepted_at = row.requirements_accepted_by = None
        row.requirements_accepted_reason = ""
        row.save(
            update_fields=[
                "requirements_warning",
                "requirements_accepted_at",
                "requirements_accepted_by",
                "requirements_accepted_reason",
                "updated_at",
            ]
        )
