"""Canvi de tipus sense bucle al navegador (T-DX-221; auditoria de disseny P0-1, F1): amb el canvi
a ple dret aprovat, el soci veu l'import i el venciment del suplement amb un sol «Paga ara» i, si
ha vençut, què passa ara (RN-M01-76, CA-M01-75). Només dades inventades.
"""

import datetime

import pytest
from playwright.sync_api import expect

from apps.members.fee_rules import local_today

from .test_pas_a_simpatitzant_073 import login_personal

pytestmark = pytest.mark.e2e


def test_approved_change_asks_for_the_supplement_and_says_when_it_is_overdue(
    page, live_server, builder, review
):
    _member, account, change = builder.supplement_case(
        "Oriol", "Serrà Inventat", "suplement.prova@example.org"
    )
    login_personal(page, live_server.url, account)
    page.goto(f"{live_server.url}/socis/canvi-tipus/")
    expect(page.get_by_role("heading", name="Paga el suplement del canvi")).to_be_visible()
    expect(page.get_by_text("Tens una quota sense pagar")).to_have_count(0)
    expect(page.get_by_text("El canvi a ple dret és aprovat: paga el suplement de")).to_be_visible()
    expect(page.locator("#contingut").get_by_role("link", name="Paga ara")).to_have_count(1)
    review("suplement-pendent")

    fee = change.supplement_fee
    fee.due_on = local_today() - datetime.timedelta(days=3)
    fee.save(update_fields=["due_on"])
    page.reload()
    expect(page.get_by_role("heading", name="El suplement ha vençut")).to_be_visible()
    expect(page.get_by_text("el canvi no es farà", exact=False)).to_be_visible()
    expect(page.locator("#contingut").get_by_role("link", name="Paga ara")).to_have_count(1)
    review("suplement-vencut")
