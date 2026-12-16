"""Auditoria de disseny, F17 (P-994, pendent): qui accepta el butlletí al formulari d'alta en té el
consentiment quan s'aprova, però no cap subscripció. Amb el butlletí encès, no el rep i l'inici li
demana que s'hi subscrigui. L'arreglo depèn de la P-994 (RGPD: subscripció confirmada sense
doble confirmació, o pendent de confirmar per correu): la prova va amb `xfail` i no s'arregla.
Només dades inventades."""

import pytest

from apps.core import consents
from apps.core.models import Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import admissions
from apps.members.models import MemberRequest
from apps.members.tests.test_join import texts  # noqa: F401 (fixture)
from apps.members.tests.test_join_041 import NEWSLETTER, optional, post, sec  # noqa: F401
from apps.website import newsletter
from apps.website.models import NewsletterSubscription

pytestmark = pytest.mark.usefixtures("texts")


@pytest.mark.xfail(strict=True, reason="P-994: falta decidir com queda la subscripció")
def test_the_newsletter_accepted_at_join_becomes_a_subscription(optional, sec):  # noqa: F811
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    post(accept_newsletter="on")
    request = MemberRequest.objects.get()
    admissions.approve_join(request, by=sec)
    assert consents.has_consent(request.person, NEWSLETTER)
    assert NewsletterSubscription.objects.filter(email="laia.dorada@example.org").exists()
