"""El preu d'un material ja assignat que puja: l'accepta el participant (ENC-151 b, decisió 134;
RN-M03-11). Tot, darrere de l'interruptor `equipment.rental_charges_enabled`, apagat.

- `prices` desa el preu nou a `proposed_price_cents` i en diu el perquè al registre. L'assignació i
  el càrrec es queden amb el d'abans; si el participant el paga, la proposta ja no hi és.
- `tell`: qui té compte en rep l'avís i el correu `avis-preu-material`; un convidat, l'enllaç del
  càrrec, que porta a la mateixa pregunta. El d'un menor de 14 anys va al representant.
- `answer`: accepta (el càrrec passa al preu nou) o no el vol: si encara no és lliurat, es treu, com
  a «Ja no el vol»; si ja el té o l'activitat ja ha començat, es queda amb el preu d'abans: així un
  no no treu un càrrec de material que potser s'ha fet servir. Repetir la resposta no fa res més.
  Qui la crida ha comprovat que és seu: aquí no es mira cap permís.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.invitations import has_active_personal_account
from apps.activities.models import Activity
from apps.core import audit, charges, guest_links, mail, notices
from apps.core.models import Charge
from apps.payments import checkout

from . import rental_charges
from .assignments import days_of
from .costs import MONEY_CHANGED
from .inventory import lock_item
from .models import EquipmentAssignment

TEMPLATE = "avis-preu-material"
S = EquipmentAssignment.Status
REFUSED = gettext_lazy("El participant no ha acceptat el preu nou.")


def problem(row) -> str:
    """Per què no se li pot pujar el preu; buit, si es pot."""
    who = {"who": row.enrolment.person}
    if row.status != S.PLANNED:  # ja no podria triar no llogar-ho (P-1393)
        return _("%(who)s ja el té: el preu no pot pujar.") % who
    if has_active_personal_account(row.enrolment.person):
        return ""
    if row.charge_id and mail.recipient_for(row.enrolment.person):
        return ""
    return _("%(who)s no té com respondre: ni compte ni enllaç de pagament.") % who


def tell(rows) -> None:
    """Un avís per participant, dins de la mateixa transacció."""
    by_person: dict[int, list] = {}
    for row in rows:
        by_person.setdefault(row.enrolment.person_id, []).append(row)
    for own in by_person.values():
        person = own[0].enrolment.person
        if not has_active_personal_account(person):
            for row in own:
                guest_links.create(person, row.charge, by=rental_charges.NOTICE_ACTOR)
            continue
        url, title = reverse("activities:mine"), own[0].activity.title
        line = _("%(what)s: abans %(old)s, ara %(new)s")
        what = "; ".join(
            line % {
                "what": row.equipment_type.name, "old": charges.euros(paid_now(row)),
                "new": charges.euros(row.proposed_price_cents),
            }
            for row in own
        )  # fmt: skip
        notices.create_for_person(
            person, _("El preu del material ha pujat: %(title)s") % {"title": title}, what, url
        )
        if to := mail.recipient_for(person):
            context = {"title": title, "equipment": what, "link": settings.PUBLIC_SITE_URL + url}
            mail.queue_email(TEMPLATE, to=to, person=person, context=context)


def waiting():
    """Les assignacions amb un preu nou que espera resposta. Amb el càrrec ja pagat, o l'activitat
    cancel·lada o tancada, ja no; apagat l'interruptor, cap."""
    if not rental_charges.enabled():
        return EquipmentAssignment.objects.none()
    return (
        EquipmentAssignment.objects.filter(
            # Amb algun pagament, encara que s'hagi desfet, l'import ja no canvia (`charges`).
            Q(charge=None)
            | Q(charge__status=Charge.Status.PENDING, charge__payments__isnull=True),
            proposed_price_cents__isnull=False, status__in=EquipmentAssignment.LIVE,
        )
        .exclude(activity__status__in=(Activity.Status.CANCELLED, Activity.Status.CLOSED))
        .select_related("activity", "equipment_type", "charge")
        .order_by("pk")
    )  # fmt: skip


def paid_now(row) -> int:
    """El que paga ara: el del càrrec. Una assignació feta amb els càrrecs apagats, res."""
    return row.charge.amount_cents if row.charge_id else 0


def cards(rows, url_of) -> list[dict]:
    """Per a la peça `equipment/_canvi_preu.html`. L'adreça porta el preu que s'ensenya."""
    return [
        {
            "id": row.pk,
            "material": row.equipment_type.name,
            "abans_centims": paid_now(row),
            "ara_centims": row.proposed_price_cents,
            "accio_url": f"{url_of(row)}?preu={row.proposed_price_cents}",
        }
        for row in rows
    ]


@transaction.atomic
def answer(row, *, accept, cents, by, request=None) -> str:
    """Torna el text per a la persona. `ValidationError` si el preu no és el que va veure."""
    from . import handover  # importa `detail`, que importa aquest mòdul

    if row.item_id:  # la peça abans que l'assignació, com sempre
        lock_item(row.item_id)
    row = (
        EquipmentAssignment.objects.select_for_update(of=("self",))
        .select_related("activity", "session", "enrolment__person", "equipment_type")
        .get(pk=row.pk)
    )
    if row.charge_id:
        row.charge = Charge.objects.select_for_update().get(pk=row.charge_id)
    accepted = _("Preu acceptat: %(amount)s.") % {"amount": charges.euros(cents)}
    removed = _("D'acord: aquest material ja no és a la teva llista.")
    settled = row.proposed_price_cents is None and row.participant_price_cents == cents
    if accept and settled and row.status in EquipmentAssignment.LIVE:
        return accepted  # ja havia respost
    if not accept and row.status == S.CANCELLED:
        return removed
    if not waiting().filter(pk=row.pk).exists():
        raise ValidationError(_("Aquest preu ja no espera cap resposta."))
    if row.proposed_price_cents != cents:
        raise ValidationError(_("El preu ha tornat a canviar. Mira'l abans de respondre."))
    started = timezone.localdate() >= days_of(row.activity, row.session)[0]
    if not accept and row.status == S.PLANNED and not started:
        handover.give_up(row, by=by, reason=str(REFUSED))
        return removed
    if row.charge_id and checkout.payment_status(row.charge).state not in (
        checkout.PENDING, checkout.FAILED,
    ):  # fmt: skip
        raise ValidationError(_("Tens un pagament en curs amb el preu d'abans: val aquest."))
    old, row.proposed_price_cents = row.participant_price_cents, None
    if accept:
        row.participant_price_cents = cents
    row.save(update_fields=["participant_price_cents", "proposed_price_cents"])
    changes = {"proposed_price_cents": (cents, None)}
    if accept:
        changes["participant_price_cents"] = (old, cents)
    reason = "" if accept else str(REFUSED)
    audit.record_changes(
        MONEY_CHANGED, actor=by, target=row, changes=changes, reason=reason, request=request
    )
    if not accept:
        if row.status == S.PLANNED:
            return _("D'acord: com que l'activitat ja ha començat, val el preu d'abans.")
        return _("D'acord: com que ja el tens, val el preu d'abans.")
    if row.charge_id:
        rental_charges.set_amount(row, cents, by=by)
    else:
        rental_charges.charge_for(row, by=by)
    return accepted
