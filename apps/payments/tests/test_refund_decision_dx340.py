# ruff: noqa: F811
"""T-DX-340: «Descarta» no es desfà, i a «Revisa una devolució» té el seu propi formulari: sota el
de «Fes la devolució», amb el seu motiu i el seu `boto-perill`. Només dades inventades."""

import re

import pytest

from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.payments.models import RefundRequest
from apps.payments.tests.test_processing import transit  # noqa: F401 (fixture)
from apps.payments.tests.test_refund_screens import (  # noqa: F401 (fixtures)
    card,
    decision_url,
    licence_proposal,
    post_refund,
    provider,
    treasurer,
)
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db


def forms_of(response):
    """Els formularis de la pàgina, de dalt a baix (menys el de tancar la sessió, fora del cos)."""
    return re.findall(r"<form .*?</form>", main_of(response.content.decode()), flags=re.S)


def test_discard_has_its_own_form_reason_and_danger_button(treasurer, licence_proposal):
    page = client_for(treasurer).get(decision_url("llicencia", licence_proposal))
    make, discard = forms_of(page)
    assert 'value="fes"' in make and "boto-principal" in make and "boto-perill" not in make
    assert 'value="descarta"' in discard and "boto-perill" in discard
    assert "boto-principal" not in discard
    assert make.count("<textarea") == discard.count("<textarea") == 1  # un motiu a cada formulari
    ids = re.findall(r'<textarea id="([^"]+)"', make + discard)
    assert len(set(ids)) == 2  # cap identificador repetit: cada etiqueta porta al seu camp
    assert "no es pot desfer" in discard and "comprova al proveïdor" not in discard


def test_a_failed_discard_shows_its_error_in_the_discard_form_only(treasurer, licence_proposal):
    client = client_for(treasurer)
    url = decision_url("llicencia", licence_proposal)
    page = client.post(url, {"accio": "descarta", "reason": " "})
    make, discard = forms_of(page)
    assert "Cal un motiu." in discard and "Cal un motiu." not in make
    assert '<textarea id="id_reason"' in discard  # l'enllaç de la errata hi arriba
    assert "id_reason" not in make
    assert 'href="#id_reason"' in page.content.decode()


def test_a_failed_refund_shows_its_error_in_the_refund_form_only(treasurer, licence_proposal):
    page = client_for(treasurer).post(
        decision_url("llicencia", licence_proposal), {"accio": "fes", "reason": " "}
    )
    make, discard = forms_of(page)
    assert "Cal un motiu que" in make and "Cal un motiu que" not in discard
    assert '<textarea id="id_reason"' in make and "id_reason" not in discard


def test_a_pending_refund_asks_to_check_the_provider_before_discarding(
    treasurer, card, monkeypatch
):
    from apps.payments.providers import base, fake

    def broken(*args, **kwargs):
        raise base.ProviderError("prova")

    monkeypatch.setattr(fake.FakeProvider, "refund", broken)
    client = client_for(treasurer)
    post_refund(client, card, "20,00")
    pending = RefundRequest.objects.get(status=RefundRequest.Status.PENDING)
    make, discard = forms_of(client.get(decision_url("pendent", pending)))
    assert "comprova al proveïdor o al banc" in discard and "comprova" not in make
