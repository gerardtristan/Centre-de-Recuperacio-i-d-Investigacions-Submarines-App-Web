# ruff: noqa: F811 (fixture importada com a paràmetre)
"""T-DX-340 al navegador: a «Revisa una devolució», «Descarta» (que no es desfà) és un formulari a
part, sota el de «Fes la devolució», amb el seu motiu i el seu botó de perill. Pantalles a 1280,
390 i 320 px. Només dades inventades."""

import pytest
from playwright.sync_api import expect

from apps.activities import cancellation
from apps.activities.models import RefundProposal
from apps.activities.tests.helpers import BEFORE_DEADLINE
from apps.core.models import Charge

from .conftest import login_admin, make_admin, menu_entry
from .test_devolucions_enc002 import REASON, paid_enrolment  # noqa: F401 (fixture)

pytestmark = pytest.mark.e2e


def test_discard_is_a_separate_form_with_its_own_reason(
    page,
    live_server,
    paid_enrolment,
    review,
):
    row, account = paid_enrolment
    cancellation.cancel_enrolment(row, by=account, reason=REASON, now=BEFORE_DEADLINE)
    treasurer = make_admin("tresoreria.descarta", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    menu_entry(page, "Devolucions").click()  # només surt amb B5
    page.get_by_role("link", name="Revisa").click()
    expect(page.get_by_role("heading", name="Revisa una devolució")).to_be_visible()
    review("revisa-devolucio-descarta")

    # un sol botó principal; «Descarta» és de perill i viu en un altre formulari
    make = page.get_by_role("button", name="Fes la devolució")
    discard = page.get_by_role("button", name="Descarta", exact=True)
    expect(make).to_have_class("boto boto-principal")
    expect(discard).to_have_class("boto boto-perill")
    expect(page.locator("form", has=make).get_by_role("button", name="Descarta")).to_have_count(0)
    expect(page.locator("textarea[name=reason]")).to_have_count(2)

    # sense motiu: l'error és al formulari de «Descarta», el motiu de dalt queda net
    page.get_by_label("Motiu de la devolució").fill("No és per a la devolució")
    discard.click()
    expect(page.get_by_role("alert")).to_contain_text("Cal un motiu que expliqui la decisió.")
    expect(page.get_by_label("Motiu de la devolució")).to_have_value("")
    expect(page.locator("form", has=discard).locator(".errorlist")).to_be_visible()
    review("descarta-sense-motiu")

    page.get_by_label("Motiu per descartar-la").fill("Fora de termini (motiu inventat)")
    discard.click()
    expect(page.get_by_role("status")).to_contain_text("Descartada. No s'ha tornat cap diner.")
    assert RefundProposal.objects.get().status == RefundProposal.Status.REJECTED
    row.charge.refresh_from_db()
    assert row.charge.status == Charge.Status.PAID  # no s'ha tornat res ni s'ha anul·lat el càrrec
    review("descartada")
