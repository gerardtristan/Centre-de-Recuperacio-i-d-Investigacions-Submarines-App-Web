"""Benvinguda i seguiment per fer-se soci (T-M07-35; decisió 108, C.4 i C.5). Només dades
inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.signals import email_verified
from apps.core import business_settings, texts
from apps.core.models import OutgoingEmail, Setting
from apps.members.models import Member, MembershipType
from apps.website import join_emails, newsletter
from apps.website.models import NewsletterEvent, NewsletterSubscription
from conftest import PASSWORD

pytestmark = pytest.mark.django_db
S = NewsletterSubscription.Status
NOW = timezone.now()


@pytest.fixture
def enabled():
    Setting.objects.filter(key=join_emails.ENABLED).update(initial_value=True)


def _member(person, status=Member.Status.ACTIVE):
    return Member.objects.create(
        person=person,
        member_number=1287,
        type=MembershipType.objects.get(code="full"),
        status=status,
        joined_on=datetime.date(2026, 1, 1),
    )


def _subscription(email, *, days_ago=10, basis=NewsletterSubscription.Basis.CONSENT):
    at = NOW - datetime.timedelta(days=days_ago)
    return NewsletterSubscription.objects.create(
        email=email, status=S.CONFIRMED, basis=basis, token=f"t-{email}-{basis}",
        requested_at=at, confirmed_at=at,
    )  # fmt: skip


def _verify(account):
    email_verified.send(sender=Account, account=account, request=None)


def test_switched_off_by_default_nothing_is_sent(personal_account):
    assert business_settings.get(join_emails.ENABLED) is False
    assert business_settings.get(join_emails.FOLLOWUP_DAYS) == 7
    _subscription(personal_account.login)
    _verify(personal_account)
    assert join_emails.send_followups() == 0
    assert not OutgoingEmail.objects.exists()


def test_a_new_account_that_is_not_a_member_gets_the_welcome_with_the_join_link(
    enabled, personal_account
):
    _verify(personal_account)
    email = OutgoingEmail.objects.get()
    assert (email.template, email.to_address) == ("benvinguda-compte", personal_account.login)
    assert "/fer-se-soci/" in email.body_text
    assert email.headers == {}  # no és el butlletí: cap baixa de subscripció


# ENC-016 (decisió 125): un impagat té fitxa de soci; no rep els correus de fer-se soci.
@pytest.mark.parametrize("status", [Member.Status.ACTIVE, Member.Status.UNPAID])
def test_a_member_gets_no_welcome(enabled, personal_account, status):
    _member(personal_account.person, status)
    _verify(personal_account)
    assert not OutgoingEmail.objects.exists()


def test_the_followup_goes_once_only_to_subscribers_that_are_not_members(
    enabled, personal_account, make_person
):
    _subscription(personal_account.login)
    _subscription("nou@example.org", days_ago=2)  # encara no toca
    other = Account.objects.create_personal(make_person("Pau"), "pau@example.org", PASSWORD)
    other.status = Account.Status.ACTIVE
    other.save()
    _member(other.person)
    _subscription(other.login)  # soci: res
    _subscription("sense.compte@example.org")  # sense compte: no se sap si és soci
    assert join_emails.send_followups() == 1
    email = OutgoingEmail.objects.get()
    sub = NewsletterSubscription.objects.get(email=personal_account.login)
    assert (email.template, email.to_address) == ("seguiment-fer-se-soci", personal_account.login)
    assert newsletter.unsubscribe_url(sub) in email.body_text
    assert email.headers == newsletter.unsubscribe_headers(sub)  # baixa d'un clic (C.5)
    assert sub.events.filter(kind=NewsletterEvent.Kind.FOLLOWUP).count() == 1
    assert join_emails.send_followups() == 0  # una sola vegada


def test_no_followup_for_the_client_exception_or_with_zero_days(enabled, personal_account):
    _subscription(personal_account.login, basis=NewsletterSubscription.Basis.CLIENT)
    assert join_emails.send_followups() == 0
    Setting.objects.filter(key=join_emails.FOLLOWUP_DAYS).update(initial_value=0)
    _subscription("anna2@example.org")
    assert join_emails.send_followups() == 0


def test_an_edited_followup_text_must_keep_the_unsubscribe_link():
    entry = texts.EMAILS["texts-members.seguiment-fer-se-soci"]
    assert entry.required == ("enllac", "baixa")
    with pytest.raises(ValidationError):
        texts.validate("texts-members.seguiment-fer-se-soci", "Assumpte\n\nCos {enllac}")


def test_enc_016_an_unpaid_member_gets_no_followup(enabled, personal_account):
    _member(personal_account.person, Member.Status.UNPAID)
    _subscription(personal_account.login)
    assert join_emails.send_followups() == 0
