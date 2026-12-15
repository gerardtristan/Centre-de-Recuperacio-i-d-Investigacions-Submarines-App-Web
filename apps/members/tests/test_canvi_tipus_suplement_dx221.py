"""Canvi de tipus sense bucle (T-DX-221; auditoria de disseny P0-1, F1). Amb el canvi a ple dret
aprovat i el suplement per pagar, la pantalla no diu «Tens una quota sense pagar» (el suplement
és la quota): diu que el canvi és aprovat, l'import i el venciment, amb un sol «Paga ara». Vençut,
ho diu i n'explica la conseqüència (RN-M01-76, CA-M01-75: continua viu fins que la secretaria
l'anul·la). La regla dels impagats (RN-M01-75) es manté per a la resta de quotes. Només dades
inventades.
"""

import re
from datetime import timedelta

from django.urls import reverse

from apps.members import member_requests as mr
from apps.members.fee_rules import local_today
from apps.members.tests.test_member_requests import (
    add_unpaid_fee,
    change_request,
    make_admin,  # noqa: F401 (fixture)
    marta,  # noqa: F401 (fixture)
    personal_client,
)

CHANGE = "members:change_type"
UNPAID = "Tens una quota sense pagar"


def approved(make_admin, member):  # noqa: F811
    request = change_request(member)
    mr.approve_type_change(request, by=make_admin("secretary"))
    request.refresh_from_db()
    return request


def test_approved_change_with_pending_supplement_asks_to_pay_it(make_admin, marta):  # noqa: F811
    member, account = marta
    request = approved(make_admin, member)
    fee = request.supplement_fee
    page = personal_client(account).get(reverse(CHANGE)).content.decode()
    assert UNPAID not in page
    assert "El canvi a ple dret és aprovat: paga el suplement de 55,00 € abans del" in page
    assert fee.due_on.strftime("%d/%m/%Y") in page
    pay = reverse("payments:charge", args=[fee.charge_id])
    assert page.count(pay) == 1  # un sol «Paga ara» al contingut (el menú porta a les quotes)
    assert "ha vençut" not in page
    assert mr.awaiting_supplement(member) == request


def test_overdue_supplement_says_so_and_explains_what_happens(make_admin, marta):  # noqa: F811
    member, account = marta
    request = approved(make_admin, member)
    fee = request.supplement_fee
    fee.due_on = local_today() - timedelta(days=3)
    fee.save(update_fields=["due_on"])
    page = personal_client(account).get(reverse(CHANGE)).content.decode()
    assert UNPAID not in page
    assert "El suplement ha vençut" in page
    assert fee.due_on.strftime("%d/%m/%Y") in page
    assert "la secretaria l'anul·la, el canvi no es farà" in page
    assert page.count(reverse("payments:charge", args=[fee.charge_id])) == 1


def test_the_service_does_not_loop_either(make_admin, marta):  # noqa: F811
    member = marta[0]
    approved(make_admin, member)
    problem = mr.type_change_problem(member)
    assert problem and UNPAID not in problem


def test_other_unpaid_fees_still_block_the_change(marta):  # noqa: F811
    member, account = marta
    add_unpaid_fee(member)
    assert mr.awaiting_supplement(member) is None
    page = personal_client(account).get(reverse(CHANGE)).content.decode()
    assert UNPAID in page and not re.search(r"/socis/pagaments/\d+/", page)


def test_a_paid_or_cancelled_supplement_is_not_awaited(make_admin, marta):  # noqa: F811
    member = marta[0]
    request = approved(make_admin, member)
    fee = request.supplement_fee
    fee.due_on = local_today() - timedelta(days=1)
    fee.save(update_fields=["due_on"])
    mr.cancel_overdue_supplement(request, by=make_admin("secretary"), reason="Acta 5")
    assert mr.awaiting_supplement(member) is None
