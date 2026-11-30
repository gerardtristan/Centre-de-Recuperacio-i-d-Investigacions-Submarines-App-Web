"""Revisió del lot del 30/11: la subscripció de client (T-M07-36) amb la casella del compte
(T-M07-32) i l'avís de l'àrea del soci (T-M07-34). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.core import consents
from apps.core.models import Consent, LegalText, Setting
from apps.website import clients, newsletter
from apps.website.models import NewsletterSubscription
from apps.website.tests.test_client_exception_36 import paid

pytestmark = pytest.mark.django_db
B = NewsletterSubscription.Basis
NOTICE = "Vols rebre les sortides, els cursos i les novetats del C.R.I.S.?"


@pytest.fixture
def switches():
    Setting.objects.filter(key__in=[newsletter.ENABLED, clients.SWITCH]).update(initial_value=True)
    return LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")


def test_a_client_who_then_consents_becomes_a_consent_subscription(personal_account, switches):
    client_subscription = clients.on_charge_paid(paid(email=personal_account.login))
    assert client_subscription.basis == B.CLIENT
    consents.grant_accepted(personal_account.person, switches, channel=Consent.Channel.WEB)
    subscription = newsletter.subscribe_verified(personal_account, source="compte")
    assert (subscription.pk, subscription.basis, subscription.legal_text) == (
        client_subscription.pk, B.CONSENT, switches,
    )  # fmt: skip
    assert subscription.token == client_subscription.token  # els enllaços de baixa enviats valen
    Setting.objects.filter(key=clients.SWITCH).update(initial_value=False)
    assert list(newsletter.recipients()) == [subscription]  # ja no depèn de l'excepció


def test_a_client_who_unsubscribes_does_not_see_the_notice_again(
    login_as, personal_account, client, switches
):
    subscription = clients.on_charge_paid(paid(email=personal_account.login))
    newsletter.unsubscribe(subscription.token)
    login_as(personal_account, AREA_PERSONAL)
    assert NOTICE not in client.get(reverse("core:home")).content.decode()
