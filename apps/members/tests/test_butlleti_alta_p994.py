"""Auditoria de disseny, F17; P-994 (decisió 120, opció A, provisional; T-DX-264): qui accepta el
butlletí al formulari d'alta en té el consentiment quan s'aprova i, amb el butlletí encès, una
subscripció pendent i el correu de confirmació (doble confirmació, com a la web). Apagat, només
el consentiment. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core import consents
from apps.core.models import OutgoingEmail, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import admissions
from apps.members.models import MemberRequest
from apps.members.tests.test_join import IN_PERSON, admin_client, texts  # noqa: F401 (fixture)
from apps.members.tests.test_join_041 import (  # noqa: F401
    NEWSLETTER,
    TEEN,
    data,
    minor,
    optional,
    post,
    sec,
)
from apps.website import newsletter
from apps.website.models import NewsletterSubscription

pytestmark = pytest.mark.usefixtures("texts")

EMAIL = "laia.dorada@example.org"
Status = NewsletterSubscription.Status


@pytest.fixture
def enabled():
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)


def confirmations():
    return list(
        OutgoingEmail.objects.filter(template=newsletter.CONFIRMATION_TEMPLATE).values_list(
            "to_address", flat=True
        )
    )


def approve(**kwargs):
    request = MemberRequest.objects.get()
    admissions.approve_join(request, by=kwargs.pop("by"), **kwargs)
    return request


def test_the_newsletter_accepted_at_join_becomes_a_subscription(optional, sec, enabled):  # noqa: F811
    post(accept_newsletter="on")
    request = MemberRequest.objects.get()
    admissions.approve_join(request, by=sec)
    assert consents.has_consent(request.person, NEWSLETTER)
    assert NewsletterSubscription.objects.filter(email="laia.dorada@example.org").exists()
    subscription = NewsletterSubscription.objects.get()
    assert subscription.status == Status.PENDING
    assert subscription.legal_text == consents.current_text(NEWSLETTER)
    assert confirmations() == [EMAIL]


def test_switch_off_keeps_only_the_consent(optional, sec):  # noqa: F811
    post(accept_newsletter="on")
    request = approve(by=sec)
    assert consents.has_consent(request.person, NEWSLETTER)
    assert not NewsletterSubscription.objects.exists()
    assert confirmations() == []


def test_without_the_box_there_is_no_subscription(optional, sec, enabled):  # noqa: F811
    post()
    approve(by=sec)
    assert not NewsletterSubscription.objects.exists() and confirmations() == []


def test_a_pending_link_still_valid_is_not_sent_again(optional, sec, enabled):  # noqa: F811
    first, _ = newsletter.subscribe(EMAIL, legal_text=consents.current_text(NEWSLETTER))
    newsletter.send_confirmation(first)
    post(accept_newsletter="on")
    approve(by=sec)
    assert NewsletterSubscription.objects.get().token == first.token
    assert confirmations() == [EMAIL]


def test_an_already_confirmed_subscription_is_not_touched(optional, sec, enabled):  # noqa: F811
    first, _ = newsletter.subscribe(EMAIL, legal_text=consents.current_text(NEWSLETTER))
    newsletter.confirm(first.token)
    post(accept_newsletter="on")
    approve(by=sec)
    assert NewsletterSubscription.objects.get().status == Status.CONFIRMED
    assert confirmations() == []


def test_a_former_unsubscribe_asks_for_confirmation_again(optional, sec, enabled):  # noqa: F811
    """Com la web: la baixa ja no guarda el correu (`forget`); no es torna a subscriure en
    silenci, sinó que demana la doble confirmació."""
    first, _ = newsletter.subscribe(EMAIL, legal_text=consents.current_text(NEWSLETTER))
    newsletter.unsubscribe(first.token)
    post(accept_newsletter="on")
    approve(by=sec)
    assert NewsletterSubscription.objects.filter(email=EMAIL).get().status == Status.PENDING
    assert confirmations() == [EMAIL]


def test_in_person_admission_too(optional, sec, enabled):  # noqa: F811
    response = admin_client(sec).post(reverse(IN_PERSON), data(accept_newsletter="on"))
    assert response.status_code == 303
    approve(by=sec)
    assert NewsletterSubscription.objects.get().status == Status.PENDING
    assert confirmations() == [EMAIL]


def test_under_14_guardian_acceptance_creates_no_subscription(optional, sec, enabled):  # noqa: F811
    minor(id_document="00000003A", accept_newsletter="on")
    approve(by=sec, guardian_checked=True)
    assert not NewsletterSubscription.objects.exists() and confirmations() == []


def test_14_to_17_own_acceptance_uses_the_minor_own_email(optional, sec, enabled):  # noqa: F811
    minor(TEEN, id_document="00000003A", accept_newsletter="on")
    approve(by=sec, guardian_checked=True)
    assert NewsletterSubscription.objects.get().email == EMAIL  # el seu, no el del representant
    assert confirmations() == [EMAIL]


def test_an_unsubscribe_after_the_request_is_respected(optional, sec, enabled):  # noqa: F811
    """Ordre del propietari del 17/12/2026, punt 3: qui es dona de baixa després de sol·licitar
    l'alta no rep la confirmació en aprovar-la, ni torna a quedar pendent."""
    first, _ = newsletter.subscribe(EMAIL, legal_text=consents.current_text(NEWSLETTER))
    newsletter.confirm(first.token)
    post(accept_newsletter="on")
    newsletter.unsubscribe(first.token)
    approve(by=sec)
    assert not NewsletterSubscription.objects.filter(email=EMAIL).exists()
    assert confirmations() == []


def test_a_second_unsubscribe_after_the_request_is_respected(optional, sec, enabled):  # noqa: F811
    """La baixa anterior a la sol·licitud no tapa una altra baixa posterior."""
    text = consents.current_text(NEWSLETTER)
    first, _ = newsletter.subscribe(EMAIL, legal_text=text)
    newsletter.unsubscribe(first.token)
    post(accept_newsletter="on")
    again, _ = newsletter.subscribe(EMAIL, legal_text=text)
    newsletter.confirm(again.token)
    newsletter.unsubscribe(again.token)
    approve(by=sec)
    assert not NewsletterSubscription.objects.filter(email=EMAIL).exists()
    assert confirmations() == []
