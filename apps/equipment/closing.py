"""«Material pendent» i cancel·lacions (T-M03-15, part de tancament, i T-M03-16; RN-M03-13 i 20;
L-M03-05; CA-M03-09 i 14).

- `pending_reasons(activity)`: es registra al 02 amb `extensions.register_closing_check` (el 02 el
  crida a `closing_blockers`, i el 09 abans de tancar). Motius sense dades personals: peces
  previstes o lliurades sense tancar (CA-M03-09), necessitats «necessito» sense totes les unitats,
  amb el mateix càlcul que la graella i tret que algú marqui que no li calen (`grid.missing`), i
  llistes de lloguer no enviades, i els càrrecs de lloguer sense pagar (CA-M03-19; només amb
  l'interruptor de RN-M03-11 encès n'hi pot haver). En una activitat cancel·lada no hi ha cap
  llista per enviar: només compten les ja enviades, per avisar el centre (L-M03-05).
- Quan una inscripció deixa d'estar viva (cancel·lada o caducada) o es cancel·la l'activitat o una
  sessió (les seves peces; decisió 132), les assignacions previstes passen a «cancel·lades» i les
  peces queden lliures (CA-M03-14). Les ja lliurades no es toquen: s'han de retornar. El 03 escolta
  el `post_save` dels models del 02 (com el material típic), dins de la mateixa operació i sense que
  el 02 l'importi (RN-M03-21; P-1082 B, decisió 130): no se subscriu als esdeveniments de la cua.
"""

from django.db import transaction
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.activities.models import Activity, Enrolment
from apps.core import audit

from . import grid, rental_charges
from .models import EquipmentAssignment
from .rentals import unsent

A = EquipmentAssignment.Status
ACTOR = audit.system("equipment.cancellation")
RELEASED = "equipment.assignment_released"


def pending_reasons(activity) -> list[str]:
    reasons = []
    live = EquipmentAssignment.objects.filter(
        activity=activity, status__in=EquipmentAssignment.LIVE
    )
    if count := live.count():
        reasons.append(
            ngettext(
                "Hi ha %(count)s peça de material prevista o lliurada sense tancar.",
                "Hi ha %(count)s peces de material previstes o lliurades sense tancar.",
                count,
            )
            % {"count": count}
        )
    people = Enrolment.objects.filter(activity=activity, status=Enrolment.Status.CONFIRMED)
    if count := len(grid.missing(grid.build(activity, people))):
        reasons.append(
            ngettext(
                "Hi ha %(count)s necessitat de material sense totes les unitats assignades.",
                "Hi ha %(count)s necessitats de material sense totes les unitats assignades.",
                count,
            )
            % {"count": count}
        )
    origin = EquipmentAssignment.Origin
    if count := rental_charges.unpaid(activity, origin.RENTED).count():  # CA-M03-19 (RN-M03-11)
        reasons.append(
            ngettext(
                "Hi ha %(count)s càrrec de lloguer sense pagar.",
                "Hi ha %(count)s càrrecs de lloguer sense pagar.",
                count,
            )
            % {"count": count}
        )
    if count := rental_charges.unpaid(activity, origin.CLUB).count():  # ENC-151
        reasons.append(
            ngettext(
                "Hi ha %(count)s càrrec de material del club sense pagar.",
                "Hi ha %(count)s càrrecs de material del club sense pagar.",
                count,
            )
            % {"count": count}
        )
    charged = EquipmentAssignment.objects.filter(activity=activity, charge__isnull=False)
    charged = list(charged.values_list("charge", flat=True))
    if charged and rental_charges.left_by_ended(charged).exists():  # P-1396
        reasons.append(
            _(
                "Hi ha material d'una inscripció cancel·lada per cobrar: el tresorer en pot "
                "anul·lar el càrrec a «Devolucions»."
            )
        )
    if activity.status != Activity.Status.CANCELLED and (count := len(unsent(activity))):
        reasons.append(
            ngettext(
                "Hi ha %(count)s llista de lloguer sense enviar.",
                "Hi ha %(count)s llistes de lloguer sense enviar.",
                count,
            )
            % {"count": count}
        )
    return reasons


@transaction.atomic
def _release(rows, reason) -> int:
    """Bloqueja totes les previstes abans d'alliberar la primera. La que mentrestant s'ha lliurat ja
    no hi surt: PostgreSQL torna a mirar l'estat quan obté el pany. Qui hi arriba ja té l'activitat
    bloquejada, el càrrec ve després (ENC-092) i aquí no es bloqueja cap peça: res no es creua."""
    released = 0
    for row in rows.filter(status=A.PLANNED).select_for_update(of=("self",)):
        row.status = A.CANCELLED
        row.note = (f"{row.note}\n{reason}").strip()
        row.save(update_fields=["status", "note"])
        audit.record(RELEASED, actor=ACTOR, target=row, field="status", old=A.PLANNED,
                     new=A.CANCELLED, reason=reason)  # fmt: skip
        rental_charges.void_for(row, reason, by=ACTOR)  # T-M03-16
        released += 1
    return released


def on_enrolment_saved(sender, instance, created, raw=False, **kwargs) -> None:
    if not raw and instance.status in Enrolment.ENDED:
        _release(
            EquipmentAssignment.objects.filter(enrolment=instance),
            _("La inscripció ja no és viva."),
        )


def on_activity_saved(sender, instance, created, raw=False, **kwargs) -> None:
    if not raw and instance.status == Activity.Status.CANCELLED:
        _release(
            EquipmentAssignment.objects.filter(activity=instance), _("L'activitat s'ha cancel·lat.")
        )


def on_session_saved(sender, instance, created, raw=False, **kwargs) -> None:
    if not raw and instance.cancelled:
        _release(
            EquipmentAssignment.objects.filter(session=instance), _("La sessió s'ha cancel·lat.")
        )
