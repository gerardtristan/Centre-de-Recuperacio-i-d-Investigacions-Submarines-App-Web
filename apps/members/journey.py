"""«Com va» (ENC-172; design-system §6.42): el recorregut de «Fer-se soci», a partir dels estats que
ja hi ha. Només lectura. Dona el que pinta `members/_recorregut.html`; el de les llicències és a
`licences.journey`, amb les mateixes `stages` i `with_action`.

- Una etapa només surt feta si el servidor la té feta; la quota, amb el càrrec pagat.
- Cap nota interna, ni qui ha revisat la sol·licitud, ni el motiu del rebuig, que avui no es
  comunica a la persona (RN-M01-88, punt 2; P-1289).
- `payable` (el que la persona pot pagar ara, `member_notices`) hi posa «Esperem una cosa teva».
  L'administració no el passa: allà no hi ha cap acció.
"""

from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import texts
from apps.core.charges import active_payments
from apps.core.models import Charge

from . import admissions
from .models import AnnualFee, Member, MemberRequest

TEXT = "texts-members.recorregut-alta-"


def _day(moment):
    return timezone.localdate(moment) if moment else None


def stages(rows, text=texts.current) -> list[dict]:
    """De (clau del text, títol, feta, moment): la primera que no és feta és la d'ara."""
    found, waiting = [], False
    for key, title, done, moment in rows:
        state = "feta" if done else "pendent" if waiting else "ara"
        waiting = waiting or not done
        found.append(
            {"titol": title, "estat": state, "data": _day(moment) if done else None,
             "detall": text(key)}
        )  # fmt: skip
    return found


def payment(charge) -> tuple[bool, object]:
    """Si el càrrec és pagat (confirmat al servidor) i quan."""
    if charge is None or charge.status != Charge.Status.PAID:
        return False, None
    return True, max((p.paid_at for p in active_payments(charge) if p.paid_at), default=None)


def with_action(journey: dict, charge, payable, text) -> dict:
    row = (payable or {}).get(charge.pk) if charge else None
    if row is None:
        return journey
    detail = f"{charge.concept}: {row['amount']}."
    if row["due_on"]:
        message = _("Va vèncer el %(date)s.") if row["overdue"] else _("Venç el %(date)s.")
        detail += " " + message % {"date": texts.short_date(row["due_on"])}
    return journey | {
        "accio_text": text,
        "accio_url": reverse("payments:charge", args=[charge.pk]),
        "accio_detall": detail,
        "charge_id": charge.pk,
    }


def _open_join(person, member) -> MemberRequest | None:
    """L'alta que encara no s'ha acabat, o la que s'ha rebutjat i no en té cap de posterior. Amb un
    soci actiu o impagat no n'hi ha cap: una sol·licitud nova amb el seu document la pot haver
    enviat qualsevol (CA-M01-02)."""
    S = MemberRequest.Status
    joins = MemberRequest.objects.filter(person=person, kind=MemberRequest.Kind.JOIN).order_by(
        "-created_at", "-pk"
    )
    if member is None or member.status == Member.Status.LEFT:
        last = joins.first()
        return last if last and last.status in (S.PENDING, S.REJECTED) else None
    if member.status == Member.Status.PENDING:
        return joins.filter(status=S.APPROVED).first()
    return None


def _fee_charge(member, since) -> Charge | None:
    """El càrrec de la quota (o del primer termini) d'aquesta alta, no d'una d'anterior."""
    fee = (
        AnnualFee.objects.filter(
            member=member,
            kind__in=(AnnualFee.Kind.ANNUAL, AnnualFee.Kind.INSTALMENT),
            due_on__gte=since,
        )
        .exclude(charge__status=Charge.Status.CANCELLED)
        .select_related("charge")
        .prefetch_related("charge__payments__cancellation")
        .order_by("-period", "-sequence", "instalment")
        .first()
    )
    return fee.charge if fee else None


def join_journey(person, *, payable=None, show_fee=True) -> dict | None:
    """Sense cap alta oberta ni rebutjada, `None`. `show_fee`: qui mira pot veure les quotes."""
    member = Member.objects.filter(person=person).first()
    request = _open_join(person, member)
    if request is None:
        return None
    S = MemberRequest.Status
    journey = {"id": "recorregut-alta", "titol": _("Fer-se soci"), "status": request.status}
    sent = (TEXT + "enviada", _("Sol·licitud enviada"), True, request.created_at)
    if request.status == S.REJECTED:
        rejected = {"titol": _("Revisada"), "estat": "rebutjada", "data": _day(request.resolved_at),
                    "detall": texts.current(TEXT + "rebutjada")}  # fmt: skip
        return journey | {"etapes": [*stages([sent]), rejected]}
    approved = request.status == S.APPROVED
    rows = [sent, (TEXT + "revisada", _("Revisada"), approved, request.resolved_at)]
    charge = None
    exempt = request.birth_date and admissions.is_exempt(request, timezone.localdate())
    if approved or not exempt:  # un exempt per edat no paga: l'alta aprovada ja és activa
        if approved:
            since = request.effective_on or _day(request.created_at)
            charge = _fee_charge(member, since)
        rows.append((TEXT + "quota", _("Quota pagada"), *payment(charge)))
    # Mai feta: el carnet s'emet en passar a actiu, i llavors el recorregut ja s'ha acabat.
    found = stages([*rows, (TEXT + "carnet", _("Carnet"), False, None)])
    if not show_fee and len(found) == 4:
        del found[2]
        found[-1]["estat"] = "pendent"  # que no digui si la quota és pagada
    return with_action(journey | {"etapes": found}, charge, payable, _("Paga la quota"))
