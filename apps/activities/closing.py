"""Comprovacions de tancament d'una activitat (T-M02-22; P-M02-H; RN-M02-22; CA-M02-23; M02-8:
`closing_blockers` i `mark_closed`).

- `closing_blockers(activitat)`: els motius que impedeixen tancar-la econòmicament. Del 02:
  inscripcions pendents de pagament o amb una plaça oferta, càrrecs de reforç sense pagar i
  propostes de devolució sense resoldre. Altres mòduls hi afegeixen els seus amb
  `extensions.register_closing_check` (el 03: material pendent).
- `mark_closed(activitat, actor=…)`: passa una activitat feta a «tancada econòmicament».
  **Només l'ha de cridar el 09** (`margins.close_activity`), que és qui comprova el seu permís:
  cap pantalla del 02 la crida, i fins que existeixi el 09 cap activitat no hi arriba. Amb algun
  motiu pendent, `ClosingBlocked`.

Els motius són frases sense dades personals: diuen quantes coses falten, no de qui són.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from . import cancellation, extensions, reinforcement, states
from .models import Activity, Enrolment

S = Enrolment.Status


class ClosingBlocked(ValidationError):
    """L'activitat no es pot tancar: encara té coses pendents (RN-M02-22)."""

    def __init__(self, reasons):
        super().__init__(list(reasons))
        self.reasons = list(reasons)


def closing_blockers(activity) -> list[str]:
    """Els motius que impedeixen tancar l'activitat. Llista buida = es pot tancar."""
    reasons = []
    unpaid = Enrolment.objects.filter(activity=activity, status=S.PENDING_PAYMENT).count()
    if unpaid:
        reasons.append(
            ngettext(
                "Hi ha %(count)s inscripció pendent de pagament.",
                "Hi ha %(count)s inscripcions pendents de pagament.",
                unpaid,
            )
            % {"count": unpaid}
        )
    offered = Enrolment.objects.filter(activity=activity, status=S.OFFERED).count()
    if offered:
        reasons.append(
            ngettext(
                "Hi ha %(count)s plaça oferta sense resposta.",
                "Hi ha %(count)s places ofertes sense resposta.",
                offered,
            )
            % {"count": offered}
        )
    reinforcements = reinforcement.unpaid_charges(activity).count()
    if reinforcements:
        reasons.append(
            ngettext(
                "Hi ha %(count)s càrrec de reforç sense pagar.",
                "Hi ha %(count)s càrrecs de reforç sense pagar.",
                reinforcements,
            )
            % {"count": reinforcements}
        )
    refunds = cancellation.open_proposals(activity).count()
    if refunds:
        reasons.append(
            ngettext(
                "Hi ha %(count)s proposta de devolució sense resoldre.",
                "Hi ha %(count)s propostes de devolució sense resoldre.",
                refunds,
            )
            % {"count": refunds}
        )
    reasons.extend(str(reason) for reason in extensions.closing_reasons(activity))
    return [str(reason) for reason in reasons]


@transaction.atomic
def mark_closed(activity, *, actor, now=None, request=None) -> Activity:
    """`done → closed` (M02-8). Només per al 09. `ClosingBlocked` si queda res pendent."""
    locked = states._lock(activity)
    if locked.status != Activity.Status.DONE:
        raise states.InvalidTransition(_("Només es tanca una activitat que ja s'ha fet."))
    reasons = closing_blockers(locked)
    if reasons:
        raise ClosingBlocked(reasons)
    states._apply(
        locked, Activity.Status.CLOSED, actor=actor, now=now or timezone.now(), request=request
    )
    return states._refresh(activity, locked)
