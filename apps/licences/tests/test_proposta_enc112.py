# ruff: noqa: F811
"""ENC-112, segona part: la proposta d'una llicència no tramitada diu per què. Dades inventades."""

import datetime

import pytest

from apps.core.tests.conftest import make_admin  # noqa: F401
from apps.licences import day
from apps.licences.models import Licence, LicenceRefundProposal, ValidityRule
from apps.treasury import reconciliation

from .test_cancel import requested, secretary, treasurer  # noqa: F401
from .test_carrec_desfet_enc103 import match
from .test_request import options, priced, soci  # noqa: F401


@pytest.mark.django_db
def test_the_proposal_of_a_lapsed_licence_says_why(requested, treasurer):
    """Es desfà la conciliació, el dia passa sense tramitar-la i llavors hi casa la bona."""
    done = match(requested.charge, treasurer)
    reconciliation.undo(done, reason="Casada per error.", by=treasurer)
    past = datetime.date(2026, 1, 10)
    Licence.objects.filter(pk=requested.pk).update(
        validity_rule=ValidityRule.SINGLE_DAY, starts_on=past, expires_on=past
    )
    assert day.lapse_overdue(today=datetime.date(2026, 1, 12)) == 1
    match(requested.charge, treasurer)
    assert LicenceRefundProposal.objects.get().reason
