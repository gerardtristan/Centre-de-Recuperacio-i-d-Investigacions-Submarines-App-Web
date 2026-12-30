"""Els pagaments i els càrrecs de la cerca global (ENC-153, b; RN-M01-110).

- **Pagaments:** B6, amb la consulta del llistat: el concepte, l'import i la referència del
  proveïdor; la de la transferència, amb T1. Qui paga només surt, i només s'hi busca, amb P4
  (P-1376 B, decisió 141).
- **Càrrecs:** els que encara no tenen cap pagament (els altres ja surten a dalt), cadascun amb el
  permís d'on ja es veu: amb B6, els que surten a «A revisar» del llistat de pagaments; la resta
  són a la fitxa de la persona i demanen també P4, els d'un no soci, P24, i les quotes, P10
  (P-1353)."""

from django.db.models import BooleanField, ExpressionWrapper, Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core import page_titles, search
from apps.core.charges import euros
from apps.core.models import Charge
from apps.members import non_members
from apps.members.permissions import P4, P10, P24, READ
from apps.members.physical_cards import concept_field, shown_concept

from . import reviews
from .listings import search as search_rows
from .models import PaymentAttempt

VIEW = "payments.view"  # B6
REFERENCES = "treasury.view"  # T1
DETAIL = "administration:payments_detail"
LIST = "administration:payments_list"


def _detail(*parts) -> str:
    return " · ".join(str(part) for part in parts if part)


def find_payments(account, permissions, words, limit):
    from .payment_admin_views import _found

    names = P4 in permissions
    rows = _found(
        PaymentAttempt.objects.select_related("charge__person"),
        {"q": words.text},
        names=names,
        references=REFERENCES in permissions,
    )
    return [
        search.Result(
            shown_concept(attempt.charge, names),
            reverse(DETAIL, args=[attempt.pk]),
            _detail(
                euros(attempt.amount_cents),
                f"{timezone.localdate(attempt.created_at):%d/%m/%Y}",
                names and attempt.charge.person,
            ),
        )
        for attempt in rows.order_by("-created_at", "-pk")[:limit]
    ]


def find_charges(account, permissions, words, limit):
    from .payment_admin_views import transfers_without_receipt

    names, filed = P4 in permissions, Q(pk__in=[])
    if names:
        filed = Q(person__member__isnull=False)
        if P24 in permissions:
            filed |= Q(person__in=non_members.people())
        if P10 not in permissions:
            filed &= ~Q(kind=Charge.Kind.FEE)
    listed = Q(pk__in=[int(entry.target_id) for entry in reviews.open_charge_reviews()])
    listed |= Q(pk__in=transfers_without_receipt().order_by().values("pk"))
    rows = Charge.objects.filter(filed | listed, attempts__isnull=True)
    rows = search_rows(
        rows.alias(shown=concept_field("", names))
        .annotate(filed=ExpressionWrapper(filed, output_field=BooleanField()))
        .select_related("person__member"),
        words.text,
        "shown",
        person="person__" if names else None,
        amount="amount_cents",
        charges=(lambda charge: Q(pk=charge)) if REFERENCES in permissions else None,
    )
    return [
        search.Result(
            shown_concept(charge, names),
            _file(charge.person) if charge.filed else f"{reverse(LIST)}#pagaments-a-revisar",
            _detail(
                euros(charge.amount_cents),
                charge.get_status_display() if charge.filed else _("A revisar"),
                names and charge.person,
            ),
        )
        for charge in rows.order_by("-created_at", "-pk")[:limit]
    ]


def _file(person) -> str:
    if member := getattr(person, "member", None):
        return reverse("administration:member_detail", args=[member.pk])
    return reverse("administration:non_member_detail", args=[person.pk])


def _title(account, permissions, attempt_id):
    attempt = PaymentAttempt.objects.select_related("charge").filter(pk=attempt_id).first()
    if attempt is None:
        return None
    concept = shown_concept(attempt.charge, P4 in permissions)
    return _("Pagament de %(concept)s") % {"concept": concept}


def register() -> None:
    payments = ((VIEW, READ),)
    search.register(
        search.Source(
            key="payments",
            label=_("Pagaments"),
            icon="credit-card",
            order=30,
            needs=(payments,),
            find=find_payments,
            more=LIST,
        )
    )
    search.register(
        search.Source(
            key="charges",
            label=_("Càrrecs sense cap pagament"),
            icon="receipt",
            order=31,
            needs=(payments,),
            find=find_charges,
        )
    )
    page_titles.register(DETAIL, (payments,), _title, "credit-card")
