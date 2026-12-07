"""Benvinguda informativa del compte (T-M07-43; decisió 110, P-770 provisional): un sol correu que
diu què es pot fer a la plataforma i enllaça a «Fer-se soci», sense ofertes ni preus. El
seguiment per fer-se soci continua anant només als subscrits amb consentiment. Tot continua
darrere de `website.join_emails_enabled`, apagat. Només dades inventades."""

import datetime

import pytest
from django.utils import timezone

from apps.core import texts
from apps.core.models import Setting
from apps.website import join_emails
from apps.website.models import NewsletterSubscription

pytestmark = pytest.mark.django_db
KEY = "texts-members.benvinguda-compte"
S = NewsletterSubscription.Status
B = NewsletterSubscription.Basis


def _default() -> str:
    return str(texts.EMAILS[KEY].default)


def test_the_default_welcome_is_informative_without_offers_or_prices():
    text = _default().lower()
    for word in ("quota", "preu", "€", "euro", "oferta", "descompte", "guanya", "gratis"):
        assert word not in text
    assert "activitats" in text and "«fer-se soci»" in text and "{enllac}" in text
    texts.validate(KEY, _default())  # el text per defecte compleix les regles del text editat


def test_the_welcome_sent_is_the_informative_text(personal_account):
    from apps.accounts.models import Account
    from apps.accounts.signals import email_verified
    from apps.core.models import OutgoingEmail

    Setting.objects.filter(key=join_emails.ENABLED).update(initial_value=True)
    email_verified.send(sender=Account, account=personal_account, request=None)
    body = OutgoingEmail.objects.get().body_text
    assert "quotes" not in body and "/fer-se-soci/" in body


def _subscription(email, *, status=S.CONFIRMED, basis=B.CONSENT):
    at = timezone.now() - datetime.timedelta(days=10)
    return NewsletterSubscription.objects.create(
        email=email, status=status, basis=basis, token=f"t-{email}",
        requested_at=at, confirmed_at=at,
    )  # fmt: skip


def test_the_followup_goes_only_to_confirmed_consent_subscribers(make_person):
    from apps.accounts.models import Account
    from conftest import PASSWORD

    Setting.objects.filter(key=join_emails.ENABLED).update(initial_value=True)
    logins = {}
    for name, status, basis in [
        ("consentiment", S.CONFIRMED, B.CONSENT),
        ("client", S.CONFIRMED, B.CLIENT),
        ("pendent", S.PENDING, B.CONSENT),
        ("baixa", S.UNSUBSCRIBED, B.CONSENT),
    ]:
        account = Account.objects.create_personal(make_person(name), f"{name}@example.org",
                                                  PASSWORD)  # fmt: skip
        account.status = Account.Status.ACTIVE
        account.save()
        _subscription(account.login, status=status, basis=basis)
        logins[name] = account.login
    assert join_emails.send_followups() == 1
    from apps.core.models import OutgoingEmail

    assert OutgoingEmail.objects.get().to_address == logins["consentiment"]
