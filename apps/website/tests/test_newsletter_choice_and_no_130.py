"""Butlletí (decisió 130; RN-M07-06): qui l'envia tria a quines preferències arriba (P-1073 A),
també a les antigues que algú encara té (P-1233 B, decisió 131), i la casella «No vull rebre
informació d'activitats» també l'atura (P-1076 A). Només dades inventades."""

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core import consents
from apps.core.models import AuditEntry, Consent, LegalText, Role, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import clients, newsletter
from apps.website.models import Newsletter, NewsletterDelivery, NewsletterSubscription

pytestmark = pytest.mark.django_db
S = NewsletterSubscription.Status
TRIPS, MONTHLY = "Només les sortides i els cursos", "Un resum al mes"
OLD = "Una alternativa esborrada"


@pytest.fixture
def text():
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    Setting.objects.filter(key=newsletter.ALTERNATIVES).update(initial_value=f"{TRIPS}\n{MONTHLY}")
    return LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")


def subscribed(text, name, preference=""):
    row, _needs = newsletter.subscribe(f"{name}@example.org", legal_text=text)
    newsletter.confirm(row.token)
    NewsletterSubscription.objects.filter(pk=row.pk).update(preference=preference)
    return row


@pytest.fixture
def four(text):
    """Sense preferència, amb cada una de les d'ara i amb una que ja no és a l'ajust."""
    subscribed(text, "tot")
    subscribed(text, "sortides", TRIPS)
    subscribed(text, "resum", MONTHLY)
    subscribed(text, "antiga", OLD)


@pytest.fixture
def president(make_admin):  # noqa: F811
    return make_admin(Role.Code.PRESIDENT)


@pytest.fixture
def draft(president):
    return newsletter.save_draft(actor=president, subject="Sortides de gener", body="Text inventat")


def got_it() -> set[str]:
    emails = NewsletterDelivery.objects.values_list("subscription__email", flat=True)
    return {email.split("@")[0] for email in emails}


def url(item, name="edit"):
    return reverse(f"administration:website_newsletter_{name}", args=[item.pk])


# --- P-1073 A: a quines preferències arriba -----------------------------------------------------


def test_every_preference_is_ticked_with_its_count_and_never_an_address(four, president, draft):
    page = main_of(admin_client(president).get(url(draft)).content.decode())
    assert f"{TRIPS} (1)" in page and f"{MONTHLY} (1)" in page
    assert page.count('name="preferences"') == 3 and page.count(" checked") == 3
    assert f"{OLD} (1) · preferència antiga" in page and page.count("preferència antiga") == 1
    assert page.index(MONTHLY) < page.index(OLD) and "@example.org" not in page


def test_an_old_preference_nobody_has_any_more_is_not_shown(four, president, draft):
    clients.object_to("antiga@example.org")
    assert OLD not in admin_client(president).get(url(draft)).content.decode()


@pytest.mark.parametrize(
    ("ticked", "expected"),
    [
        ([TRIPS, MONTHLY, OLD], {"tot", "sortides", "resum", "antiga"}),
        ([TRIPS, MONTHLY], {"tot", "sortides", "resum"}),
        ([TRIPS, OLD], {"tot", "sortides", "antiga"}),
        ([], {"tot"}),  # qui no n'ha triat cap el rep sempre
    ],
)
def test_it_only_reaches_the_ticked_preferences(four, president, draft, ticked, expected):
    client = admin_client(president)
    client.post(url(draft, "send"), {"confirm": "on", "preferences": ticked})
    assert got_it() == expected
    draft.refresh_from_db()
    left_out = [name for name in (TRIPS, MONTHLY, OLD) if name not in ticked]
    assert draft.status == Newsletter.Status.SENT and draft.excluded_preferences == left_out
    details = AuditEntry.objects.get(action=newsletter.ACTION_SENT).details
    assert details.get("excluded_preferences", []) == left_out
    page = main_of(client.get(url(draft)).content.decode())
    assert ("No s'ha enviat a qui havia triat" in page) == bool(left_out)


def test_a_missing_confirmation_keeps_the_ticks(four, president, draft):
    page = admin_client(president).post(url(draft, "send"), {"preferences": [TRIPS]})
    page = main_of(page.content.decode())
    assert page.count(" checked") == 1 and not NewsletterDelivery.objects.exists()


def test_an_unknown_preference_sends_nothing(four, president, draft):
    data = {"confirm": "on", "preferences": ["Una que no ha tingut mai ningú"]}
    assert admin_client(president).post(url(draft, "send"), data).status_code == 200
    draft.refresh_from_db()
    assert draft.status == Newsletter.Status.DRAFT and not NewsletterDelivery.objects.exists()


def test_a_choice_that_reaches_nobody_is_not_sent(text, president, draft):
    subscribed(text, "resum", MONTHLY)
    client = admin_client(president)
    data = {"confirm": "on", "preferences": [TRIPS]}
    page = client.post(url(draft, "send"), data, follow=True).content.decode()
    assert "no l&#x27;ha de rebre ningú" in page
    draft.refresh_from_db()
    assert draft.status == Newsletter.Status.DRAFT and draft.excluded_preferences == []


def test_without_any_preference_there_is_nothing_to_tick(text, president, draft):
    Setting.objects.filter(key=newsletter.ALTERNATIVES).update(initial_value="")
    subscribed(text, "tot")
    client = admin_client(president)
    assert 'name="preferences"' not in client.get(url(draft)).content.decode()
    client.post(url(draft, "send"), {"confirm": "on"})
    assert got_it() == {"tot"}


def test_when_every_preference_is_removed_the_old_ones_can_still_be_left_out(
    four, president, draft
):
    Setting.objects.filter(key=newsletter.ALTERNATIVES).update(initial_value="")
    client = admin_client(president)
    assert client.get(url(draft)).content.decode().count("preferència antiga") == 3
    client.post(url(draft, "send"), {"confirm": "on", "preferences": [MONTHLY]})
    assert got_it() == {"tot", "resum"}


def test_a_send_that_does_not_say_reaches_everyone(four, president, draft):
    assert newsletter.send(draft, actor=president) == 4


# --- P-1076 A: la casella atura el butlletí -----------------------------------------------------


@pytest.mark.parametrize("confirmed", [True, False])
@pytest.mark.parametrize("switched_on", [True, False])
def test_the_box_stops_the_newsletter_at_that_address(text, confirmed, switched_on):
    row, _needs = newsletter.subscribe("mar@example.org", legal_text=text)
    if confirmed:
        newsletter.confirm(row.token)
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=switched_on)
    clients.object_to(" Mar@Example.org ")
    row.refresh_from_db()
    assert row.status == S.UNSUBSCRIBED and "mar" not in row.email
    assert row.events.filter(kind="unsubscribed").count() == 1  # com la baixa
    assert newsletter.confirm(row.token) is None  # un enllaç pendent tampoc no val


def test_a_newsletter_already_in_the_queue_skips_who_ticks_the_box(four, president, draft):
    newsletter.send(draft, actor=president)
    clients.object_to("tot@example.org")
    newsletter.send_batch(list(NewsletterDelivery.objects.values_list("pk", flat=True)))
    assert NewsletterDelivery.objects.filter(skipped=True).count() == 1


@pytest.fixture
def member(personal_account, text):
    consents.grant(personal_account.person, "newsletter", channel=Consent.Channel.WEB)
    newsletter.subscribe_verified(personal_account, source="area")
    return personal_account


def test_with_the_account_the_consent_is_withdrawn_too(member, text):
    clients.object_to_person(member.person)
    clients.object_to_person(member.person)  # dues vegades: una sola retirada
    assert not newsletter.recipients().exists()
    rows = member.person.consents.filter(legal_text__kind="newsletter")
    assert [r.action for r in rows.order_by("id")] == ["granted", "withdrawn"]
    assert not newsletter.show_member_notice(member)  # no s'insisteix a qui ha dit que no
    # Tornar-hi demana subscriure's de nou, i llavors val la voluntat més recent.
    consents.grant(member.person, "newsletter", channel=Consent.Channel.WEB)
    newsletter.subscribe_verified(member, source="area")
    assert newsletter.recipients().count() == 1


def test_a_shared_mailbox_stops_but_the_other_persons_consent_stays(member, make_person):
    """Una persona amb el correu de contacte d'una altra marca la casella: la bústia deixa de
    rebre el butlletí, però ningú no retira el consentiment d'una altra persona en nom seu."""
    from apps.accounts.models import Account

    other = make_person("Biel", contact_email=member.login)
    Account.objects.create_personal(other, "biel.inventat@example.org")
    since = timezone.now()
    clients.object_to_person(other)
    assert not newsletter.recipients().exists()
    assert consents.has_consent(member.person, "newsletter")
    assert newsletter.show_member_notice(member)  # l'avís li deixa tornar-s'hi a subscriure
    assert clients.objected_since(member.person, since)  # decisió 122: compta com un «no»
