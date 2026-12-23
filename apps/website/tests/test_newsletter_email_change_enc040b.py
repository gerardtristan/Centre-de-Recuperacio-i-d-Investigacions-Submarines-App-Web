"""ENC-040 (b): el butlletí segueix el correu d'entrada del compte personal (CA-17.3 de la 00;
P-630 A). Si es quedés a l'adreça antiga, ni el perfil ni l'àrea del soci no l'aturarien. Només
dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts import email_links, tokens
from apps.core import consents, crypto
from apps.core.models import AuditEntry, Consent, LegalText, Setting
from apps.website import clients, newsletter
from apps.website.models import NewsletterSubscription

pytestmark = pytest.mark.django_db
URL = reverse("website:my_newsletter")
NEW = "adreca.nova@example.org"
S = NewsletterSubscription.Status
B = NewsletterSubscription.Basis


@pytest.fixture
def text():
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    return LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")


@pytest.fixture
def subscribed(personal_account, text):
    """La subscripció d'un soci, amb el seu consentiment i una preferència."""
    consents.grant(personal_account.person, "newsletter", channel=Consent.Channel.WEB)
    row = newsletter.subscribe_verified(personal_account, source="area")
    newsletter.set_preference(row.token, "Un resum al mes")
    return NewsletterSubscription.objects.get()


def change_email(account, new=NEW):
    token = tokens.make_token(account, tokens.CHANGE_EMAIL, e=crypto.encrypt(new))
    assert email_links.confirm_email_change(token) == account
    account.refresh_from_db()


def receiving() -> list[str]:
    return list(newsletter.recipients().values_list("email", flat=True))


def public_form(email, text):
    row, _needs = newsletter.subscribe(email, legal_text=text)
    return row


def test_the_subscription_follows_the_verified_new_address(personal_account, subscribed):
    change_email(personal_account)
    assert receiving() == [NEW]
    moved = NewsletterSubscription.objects.get()  # la mateixa fila: l'enllaç de baixa val
    assert (moved.pk, moved.token, moved.preference, moved.confirmed_at) == (
        subscribed.pk, subscribed.token, "Un resum al mes", subscribed.confirmed_at,
    )  # fmt: skip
    entry = AuditEntry.objects.get(action=newsletter.ACTION_MOVED)
    assert (entry.actor_account, entry.target_id) == (personal_account, str(moved.pk))
    assert "@" not in f"{entry.details}{entry.old_value}{entry.new_value}"  # RN-M07-14


@pytest.mark.parametrize("where", ["profile", "area", "old_link"])
def test_ca_17_3_after_the_change_every_way_to_say_no_works(
    client, login_as, personal_account, subscribed, where
):
    change_email(personal_account)
    login_as(personal_account, "personal")
    if where == "profile":
        client.post(reverse("members:consent"), {"kind": "newsletter", "action": "withdraw"})
    elif where == "area":
        client.post(URL, {"accio": "baixa"})
    else:  # l'enllaç d'un butlletí enviat a l'adreça antiga
        newsletter.unsubscribe(subscribed.token)
    assert receiving() == []
    assert not consents.has_consent(personal_account.person, "newsletter")


def test_a_later_no_at_the_new_address_wins(personal_account, subscribed):
    clients.object_to(NEW)
    change_email(personal_account)
    assert receiving() == []


def test_a_no_from_before_the_consent_does_not_count(personal_account, text):
    """Decisió 122, punt 2: val la voluntat més recent."""
    clients.object_to(NEW)
    consents.grant(personal_account.person, "newsletter", channel=Consent.Channel.WEB)
    newsletter.subscribe_verified(personal_account, source="area")
    change_email(personal_account)
    assert receiving() == [NEW]


@pytest.mark.parametrize("confirmed", [True, False])
def test_with_a_subscription_already_at_the_new_address_only_one_is_left(
    personal_account, subscribed, text, confirmed
):
    other = public_form(NEW, text)
    if confirmed:
        newsletter.confirm(other.token)
    change_email(personal_account)
    assert receiving() == [NEW]
    assert NewsletterSubscription.objects.exclude(status=S.UNSUBSCRIBED).count() == 1


def test_a_subscription_the_person_never_consented_to_does_not_move(personal_account, text):
    """Feta amb el formulari públic abans que el compte fos actiu: pot ser d'una altra persona amb
    la mateixa bústia. No subscriu l'adreça nova."""
    row, old = public_form(personal_account.login, text), personal_account.login
    NewsletterSubscription.objects.filter(pk=row.pk).update(status=S.CONFIRMED)
    change_email(personal_account)
    assert receiving() == [old]


def test_a_client_subscription_does_not_move(personal_account, subscribed):
    """L'excepció de client no és cap consentiment, i ja mira els correus d'ara en enviar."""
    old = personal_account.login
    NewsletterSubscription.objects.update(basis=B.CLIENT, legal_text=None)
    change_email(personal_account)
    assert NewsletterSubscription.objects.get().email == old


def test_without_a_subscription_nothing_happens(personal_account, text):
    consents.grant(personal_account.person, "newsletter", channel=Consent.Channel.WEB)
    change_email(personal_account)
    assert not NewsletterSubscription.objects.exists()
