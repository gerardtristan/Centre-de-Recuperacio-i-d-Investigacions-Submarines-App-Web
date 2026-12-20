"""Avisos del M01 a l'inici de l'àrea de socis (T-M01-35; RN-M01-55, CA-M01-43). La 00 no
importa cap mòdul: la plantilla d'inici carrega aquesta etiqueta."""

from django import template

from .. import birth_date

register = template.Library()


@register.inclusion_tag("members/_birth_date_notice.html", takes_context=True)
def birth_date_notice(context):
    user = context.get("user")
    person = getattr(user, "person", None) if getattr(user, "is_authenticated", False) else None
    return {"show": person is not None and birth_date.missing_for(person)}


def session_person(context):
    """La persona de la sessió, només al compte personal: el d'administrador no és la porta del
    soci (decisions 015 i 018)."""
    user = context.get("user")
    person = getattr(user, "person", None) if getattr(user, "is_authenticated", False) else None
    return person if getattr(user, "kind", None) == "personal" else None


def session_member(context):
    """El soci de la persona de la sessió, només al compte personal. Sense soci, cap."""
    from ..models import Member

    person = session_person(context)
    return None if person is None else Member.objects.filter(person=person).first()


@register.simple_tag(takes_context=True)
def member_home(context):
    """Inici de l'àrea de socis (T-DX-17 i T-DX-60; design-system §6.18): la quota, el carnet, els
    pendents, els pagaments recents, la història i la llicència, només del soci de la sessió i
    amb els mateixos càlculs que «Les meves quotes», «Com pago la quota» i «El meu carnet». Sense
    soci (o amb el compte d'administrador), None."""
    from apps.core.models import Charge
    from apps.payments.models import FeeMethod
    from apps.payments.preferences import fee_payment_method

    from .. import cards, roster, services
    from .. import settings as member_settings
    from ..fee_rules import local_today
    from ..models import AnnualFee
    from ..views.personal import _fee_row
    from .vigencia import in_fee_warning_window

    member = session_member(context)
    if member is None:
        return None
    loaded = cards.load_member(member.pk)
    today = local_today()
    fee = roster.fee_state(loaded, today)
    card = cards.active_card(loaded)
    years = cards.years_of_membership(loaded, today)
    classic = member_settings.classic_member_years()  # VC-04: 0, sense insígnia
    method = fee_payment_method(member)
    rows = [
        _fee_row(f)
        for f in AnnualFee.objects.filter(member=member)
        .select_related("charge")
        .prefetch_related("charge__payments__cancellation")
        .order_by("-period", "-id")
    ]
    return {
        "member": loaded,
        "fee": fee,
        "countdown": fee is not None and in_fee_warning_window(fee.until),
        "method": method,
        "method_label": FeeMethod(method).label if method else "",
        "card": card,
        "validity": cards.validity(loaded, card, today) if card else None,
        "pending": [r for r in rows if r["fee"].charge.status == Charge.Status.PENDING],
        "recent": [r for r in rows if r["fee"].charge.status == Charge.Status.PAID][:3],
        "years": years,
        # El mateix que el carnet (RN-M01-23): mai amb una data d'alta aproximada.
        "classic": bool(classic)
        and years is not None
        and not loaded.joined_on_is_approximate
        and years >= classic,
        "licence": services.licence_record(loaded.person),
        "todo": _todo(member.person, member, method, today),
    }


@register.simple_tag(takes_context=True)
def person_home(context, soci):
    """P-1123 (A): el «Què has de fer ara» de l'inici i, sense fitxa de soci, «Els meus pagaments».
    Amb soci, el de `member_home`. Sense soci, només els càrrecs de la persona de la sessió: la
    consulta filtra per aquesta persona, i «Paga ara» torna a comprovar que el càrrec és seu. Al
    compte d'administrador, None."""
    from apps.core.charges import euros
    from apps.core.models import Charge

    from ..fee_rules import local_today

    if soci:
        return {"todo": soci["todo"]}
    person = session_person(context)
    if person is None:
        return None
    paid = person.charges.filter(status=Charge.Status.PAID).order_by("-created_at", "-pk")
    return {
        "todo": _todo(person, None, None, local_today()),
        "paid": [{"charge": c, "amount": euros(c.amount_cents)} for c in paid],
    }


def _todo(person, member, method, today) -> dict:
    """«Què has de fer ara» (T-DX-222; auditoria P0-2, F2 i F11): tots els càrrecs pendents o
    retornats, amb la mateixa regla que «Esborra el compte» (`unpaid_charges`), i les
    sol·licituds obertes (el canvi de tipus, la baixa i el suplement amb el venciment). La quota
    que es cobrarà per domiciliació no porta «Paga ara»: la domiciliació només és de quotes
    recurrents (decisió 017). Un retornat tampoc: el tresorer decideix el reintent o el pagament
    alternatiu, i només llavors torna a «pendent» (05b, P-M05b-F i RN-M05b-14). Sense soci
    (P-1123), només els càrrecs de la persona."""
    from apps.core.charges import euros
    from apps.core.models import Charge
    from apps.payments.checkout import CARD_REVIEW, payment_status

    from .. import member_requests
    from ..models import AnnualFee, MemberRequest
    from ..views.personal import unpaid_charges

    K, RS = MemberRequest.Kind, MemberRequest.Status
    recurring = (AnnualFee.Kind.ANNUAL, AnnualFee.Kind.INSTALMENT)
    charges = list(unpaid_charges(person).order_by("created_at", "pk"))
    fees = {f.charge_id: f for f in AnnualFee.objects.filter(charge__in=charges)}
    supplements = set(
        member.requests.filter(kind=K.CHANGE_TYPE, supplement_fee__isnull=False).values_list(
            "supplement_fee_id", flat=True
        )
        if member
        else ()
    )
    rows = []
    for charge in charges:
        fee = fees.get(charge.pk)
        returned = charge.status == Charge.Status.RETURNED
        # T-DX-261 (P0-5, P-982): una targeta sense confirmar no es torna a pagar des de l'inici.
        card_review = not returned and payment_status(charge).state == CARD_REVIEW
        rows.append(
            {
                "charge": charge,
                "amount": euros(charge.amount_cents),
                "due_on": fee.due_on if fee else None,
                "overdue": fee is not None and fee.due_on < today,
                "returned": returned,
                "card_review": card_review,
                "supplement": fee is not None and fee.pk in supplements,
                "by_debit": not returned
                and method == "direct_debit"
                and fee is not None
                and fee.kind in recurring,
            }
        )
    payable = [r for r in rows if not (r["by_debit"] or r["returned"] or r["card_review"])]
    for row in rows:
        row["primary"] = bool(payable) and row is payable[0]
    if member is None:
        return {"charges": rows, "requests": [], "any": bool(rows)}
    open_requests = member.requests.filter(
        kind__in=(K.CHANGE_TYPE, K.LEAVE), status=RS.PENDING
    ).select_related("requested_type")
    scheduled = member_requests.open_leaves(member).filter(status=RS.APPROVED).first()
    downgrade = member_requests.accepted_downgrade(member)
    requests = list(open_requests)
    return {
        "charges": rows,
        "requests": requests,
        "scheduled_leave": scheduled,
        "downgrade": downgrade,
        "any": bool(rows or requests or scheduled or downgrade),
    }
