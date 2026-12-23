"""Butlletí aturat des d'un formulari públic (ENC-066; P-1230 B, decisió 131; RN-M07-06): l'adreça
no hi és verificada, i qui s'hi havia subscrit rep un sol correu que ho diu. Només dades
inventades."""

import re

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.tests.test_google_108 import EMAIL as GOOGLE_EMAIL
from apps.accounts.tests.test_google_108 import fake  # noqa: F401 (fixture)
from apps.accounts.tests.test_signup_108 import EMAIL as SIGNUP_EMAIL
from apps.accounts.tests.test_signup_108 import URL as SIGNUP
from apps.accounts.tests.test_signup_108 import _data as signup_data
from apps.accounts.tests.test_signup_objection_t_m07_36e import _google_signup
from apps.core.models import LegalText, OutgoingEmail, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences.tests.conftest import *  # noqa: F403 (fixtures `annual` i `price_setter`)
from apps.licences.tests.test_guests import EMAIL as GUEST_EMAIL
from apps.licences.tests.test_guests import URL as GUEST
from apps.licences.tests.test_guests import options, priced, privacy  # noqa: F401 (fixtures)
from apps.members.tests.test_join import (  # noqa: F401 (fixtures `texts` i `secretary`)
    IN_PERSON,
    PUBLIC,
    admin_client,
    form_data,
    secretary,
    texts,
    visitor,
)
from apps.members.tests.test_join_041 import GUARDIAN, GUARDIAN_EMAIL, UNDER14
from apps.website import clients, newsletter
from apps.website.models import NewsletterSubscription

pytestmark = pytest.mark.django_db
S = NewsletterSubscription.Status
NO = {clients.FIELD: "on"}
JOIN_EMAIL = "laia.dorada@example.org"


@pytest.fixture(autouse=True)
def switched_on(texts):  # noqa: F811
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)


def subscribed(email):
    # Un text qualsevol: publicar-ne ara un del butlletí canviaria els que porten els formularis.
    row, _needs = newsletter.subscribe(email, legal_text=LegalText.objects.first())
    return newsletter.confirm(row.token)


def notices():
    return OutgoingEmail.objects.filter(template=newsletter.STOPPED_TEMPLATE)


def told() -> list[str]:
    return sorted(notices().values_list("to_address", flat=True))


def test_create_the_account_tells_the_address_once_and_answers_the_same():
    subscribed(SIGNUP_EMAIL)
    answers = [Client().post(SIGNUP, signup_data(**NO)) for _ in range(2)]
    other = Client().post(SIGNUP, signup_data(email="ningu.inventat@example.org", **NO))
    assert told() == [SIGNUP_EMAIL]
    assert {(r.status_code, r["Location"]) for r in (*answers, other)} == {
        (303, answers[0]["Location"])
    }


def test_create_the_account_with_google(fake):  # noqa: F811
    subscribed(GOOGLE_EMAIL)
    _google_signup(Client(), fake, **NO)
    assert told() == [GOOGLE_EMAIL]


def test_join_the_club_tells_every_written_address():
    subscribed(JOIN_EMAIL)
    subscribed(GUARDIAN_EMAIL)
    data = form_data(birth_date=UNDER14, **GUARDIAN, **NO)
    assert visitor().post(reverse(PUBLIC), data).status_code == 303
    assert told() == sorted([JOIN_EMAIL, GUARDIAN_EMAIL])


def test_at_the_desk_it_stops_without_a_message(secretary):  # noqa: F811
    row = subscribed(JOIN_EMAIL)
    assert admin_client(secretary).post(reverse(IN_PERSON), form_data(**NO)).status_code == 303
    row.refresh_from_db()
    assert row.status == S.UNSUBSCRIBED and told() == []


def test_the_licence_for_a_guest(client, options, privacy, priced):  # noqa: F811
    subscribed(GUEST_EMAIL)
    post = {"tipus": priced.pk, "first_name": "Mar", "last_name": "Convidada",
            "contact_email": GUEST_EMAIL, "birth_date": "1990-05-01",
            "accept_privacy": "on"}  # fmt: skip
    assert client.post(GUEST, post).status_code == 303 and told() == []  # sense la casella
    assert client.post(GUEST, {**post, **NO}).status_code == 303
    assert told() == [GUEST_EMAIL]


def _pending(email):
    newsletter.subscribe(email, legal_text=LegalText.objects.first())


def _client_exception(email):
    now = timezone.now()
    NewsletterSubscription.objects.create(
        email=email, status=S.CONFIRMED, basis="client", requested_at=now, confirmed_at=now,
    )  # fmt: skip


def _switched_off(email):
    subscribed(email)
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=False)


@pytest.mark.parametrize(
    "prepare", [lambda email: None, _pending, _client_exception, _switched_off]
)
def test_who_had_not_subscribed_gets_nothing(prepare):
    prepare("mar@example.org")
    clients.object_to("mar@example.org", notify=True)
    assert told() == [] and clients.objected("mar@example.org")


def test_opening_the_link_subscribes_nobody_and_coming_back_is_the_usual_way():
    email = "mar@example.org"
    LegalText.objects.get_or_create(kind="newsletter", version=1, defaults={"content": "Inventat"})
    subscribed(email)
    clients.object_to(email, notify=True)
    body = notices().get().body_text
    assert "ha marcat que no vol rebre informació d'activitats" in body
    path = re.search(r"https?://[^/\s]+(/\S*)", body).group(1)
    assert path == reverse("website:newsletter") and "mar" not in path  # cap adreça a l'enllaç

    client = Client()
    assert client.get(path).status_code == 200
    assert newsletter.active_subscription(email) is None
    assert client.post(path, {"email": email, "accept_newsletter": "on"}).status_code == 303
    confirmation = OutgoingEmail.objects.get(template=newsletter.CONFIRMATION_TEMPLATE)
    confirm = re.search(r"https?://[^/\s]+(/\S*)", confirmation.body_text).group(1)
    client.get(confirm)
    assert not newsletter.recipients().exists()
    client.post(confirm)
    assert newsletter.recipients().get().email == email  # la voluntat més recent
