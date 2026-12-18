"""Decisió 122 (P-1003, P-1004 i P-1005, A; T-DX-264c): un «no» al butlletí posterior a la
sol·licitud d'alta guanya, i l'aprovació no en dona el consentiment de la 00. Les altres
acceptacions sí que passen a `core.Consent` (Q-044). Només dades inventades."""

import pytest

from apps.core import consents
from apps.core.models import AuditEntry, Consent
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import admissions
from apps.members.models import MemberRequest
from apps.members.tests.test_join import texts  # noqa: F401 (fixture)
from apps.members.tests.test_join_041 import NEWSLETTER, optional, post, sec  # noqa: F401
from apps.website import clients, newsletter
from apps.website.models import NewsletterSubscription

pytestmark = pytest.mark.usefixtures("texts")

EMAIL = "laia.dorada@example.org"


def approve(sec):  # noqa: F811
    request = MemberRequest.objects.get()
    admissions.approve_join(request, by=sec)
    return request.person


def newsletter_consents(person):
    return Consent.objects.filter(person=person, legal_text__kind=NEWSLETTER)


def withheld():
    return AuditEntry.objects.get(action=admissions.APPROVED).details["newsletter_withheld"]


def test_an_unsubscribe_after_the_request_withholds_the_consent(optional, sec):  # noqa: F811
    subscription, _ = newsletter.subscribe(EMAIL, legal_text=consents.current_text(NEWSLETTER))
    newsletter.confirm(subscription.token)
    post(accept_newsletter="on")
    newsletter.unsubscribe(subscription.token)
    person = approve(sec)
    assert not newsletter_consents(person).exists()
    assert consents.has_consent(person, "privacy")  # la resta, com sempre (Q-044)
    assert consents.has_consent(person, "membership_terms")
    assert withheld() is True


def test_the_no_box_of_02_and_06_after_the_request_withholds_it(optional, sec):  # noqa: F811
    post(accept_newsletter="on")
    clients.object_to(EMAIL)  # «No vull rebre informació d'activitats» (P-1004 A)
    person = approve(sec)
    assert not newsletter_consents(person).exists()
    assert consents.has_consent(person, "privacy")


def test_a_no_before_the_request_does_not_block(optional, sec):  # noqa: F811
    """La sol·licitud és la voluntat més recent."""
    clients.object_to(EMAIL)
    post(accept_newsletter="on")
    person = approve(sec)
    assert consents.has_consent(person, NEWSLETTER)
    assert withheld() is False


def test_a_resubscription_after_the_no_still_gets_nothing_from_approval(optional, sec):  # noqa: F811
    """P-1005 A: mana la doble confirmació de la persona, no l'aprovació."""
    post(accept_newsletter="on")
    clients.object_to(EMAIL)
    again, _ = newsletter.subscribe(EMAIL, legal_text=consents.current_text(NEWSLETTER))
    newsletter.confirm(again.token)
    person = approve(sec)
    assert not newsletter_consents(person).exists()
    assert (
        NewsletterSubscription.objects.get(email=EMAIL).status
        == NewsletterSubscription.Status.CONFIRMED
    )


def test_without_any_no_the_consent_is_granted(optional, sec):  # noqa: F811
    post(accept_newsletter="on")
    person = approve(sec)
    assert consents.has_consent(person, NEWSLETTER)
    assert withheld() is False
