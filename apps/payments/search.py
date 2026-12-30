"""Els pagaments i els càrrecs de la cerca global (ENC-153, b; RN-M01-110).

- **Pagaments:** B6, amb la consulta del llistat: el concepte, l'import i la referència del
  proveïdor; la de la transferència, amb T1, i el nom de qui paga, amb P4.
- **Càrrecs:** els que encara no tenen cap pagament (els altres ja surten a dalt). Porten a la fitxa
  de la persona, i per això demanen B6 i P4; els d'un no soci, també P24, i les quotes, P10."""

from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core import page_titles, search
from apps.core.charges import euros
from apps.core.models import Charge
from apps.members import non_members
from apps.members.permissions import P4, P10, P24, READ
from apps.members.physical_cards import shown_concept

from .listings import search as search_rows
from .models import PaymentAttempt

VIEW = "payments.view"  # B6
REFERENCES = "treasury.view"  # T1
DETAIL = "administration:payments_detail"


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
    reachable = Q(person__member__isnull=False)
    if P24 in permissions:
        reachable |= Q(person__in=non_members.people())
    rows = Charge.objects.filter(reachable, attempts__isnull=True)
    if P10 not in permissions:
        rows = rows.exclude(kind=Charge.Kind.FEE)
    rows = search_rows(
        rows.select_related("person__member"),
        words.text,
        "concept",
        person="person__",
        amount="amount_cents",
        charges=(lambda charge: Q(pk=charge)) if REFERENCES in permissions else None,
    )
    return [
        search.Result(
            charge.concept,
            _file(charge.person),
            _detail(euros(charge.amount_cents), charge.get_status_display(), charge.person),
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
            more="administration:payments_list",
        )
    )
    search.register(
        search.Source(
            key="charges",
            label=_("Càrrecs sense cap pagament"),
            icon="receipt",
            order=31,
            needs=(((VIEW, READ), (P4, READ)),),
            find=find_charges,
        )
    )
    page_titles.register(DETAIL, (payments,), _title, "credit-card")
