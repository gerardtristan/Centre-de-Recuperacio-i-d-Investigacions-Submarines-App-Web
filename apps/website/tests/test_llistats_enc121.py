"""ENC-121 (c), decisió 134: els missatges de contacte i els subscriptors amb el servei comú de
llistats (ENC-120). El número de cada prova és el del criteri. Només dades inventades."""

from datetime import UTC, datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website.models import ContactMessage, ContactReason, NewsletterSubscription
from apps.website.tests.test_contact_07 import _message
from apps.website.tests.test_newsletter_sending_07 import enabled, three  # noqa: F401

pytestmark = pytest.mark.django_db
R = Role.Code
INBOX = reverse("administration:website_contact")
SUBSCRIBERS = reverse("administration:website_subscribers")
NIGHTS = (
    datetime(2026, 5, 9, 21, 59, tzinfo=UTC),  # 23.59 del dia 9 a Barcelona
    datetime(2026, 5, 9, 22, 1, tzinfo=UTC),  # 00.01 del dia 10
    datetime(2026, 5, 11, 10, tzinfo=UTC),
)


@pytest.fixture
def inbox(make_admin):  # noqa: F811
    for when, reason, name in zip(
        NIGHTS, ("Quotes", "Cursos", "Quotes"), ("Núria", "Biel", "Àlex"), strict=True
    ):
        message = _message(reason)
        ContactMessage.objects.filter(pk=message.pk).update(
            created_at=when, name=name, email=f"{name[0].lower()}@prova.example.org"
        )
    hidden = _message("Quotes")  # d'un motiu que no li arriba
    ContactMessage.objects.filter(pk=hidden.pk).update(
        name="Zoe Amagada", reason=ContactReason.objects.create(name="Fora d'abast")
    )
    return admin_client(make_admin(R.SECRETARY))


@pytest.fixture
def subscribers(three, make_admin):  # noqa: F811
    """Tres de confirmades; de `three` queden, a més, una de pendent i una de baixa."""
    for when, name, preference in zip(
        NIGHTS, ("laia", "biel", "anna"), ("", "Resum", "Cursos"), strict=True
    ):
        fields = {
            "email": f"{name}@prova.example.org", "confirmed_at": when, "preference": preference,
        }  # fmt: skip
        if name == "laia":
            NewsletterSubscription.objects.filter(pk=three.pk).update(**fields)
        else:
            NewsletterSubscription.objects.create(
                token=name, status="confirmed", requested_at=when, **fields
            )
    return admin_client(make_admin(R.ADMINISTRATOR))


def names(response):
    assert response.status_code == 200
    rows = response.context["listing"].page
    return [getattr(row, "name", None) or row.email.split("@")[0] for row in rows]


def search(client, url, text, **data):
    return client.post(url, {"ordre": "", "q": text, **data})


def visible(response):
    html = response.content.decode().replace(str(response.context["csrf_token"]), "")
    return html.replace(response.context["listing"].text, "")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("nuria", ["Núria"]),
        ("quotes", ["Àlex", "Núria"]),
        ("b@prova.example.org", ["Biel"]),
        ("cursos biel", ["Biel"]),
        ("res", []),
    ],
)
def test_1_messages_search(inbox, text, expected):
    assert names(search(inbox, INBOX, text)) == expected


def test_1_messages_dates_in_local_time(inbox):
    one_day = {"des_de": "2026-05-10", "fins_a": "2026-05-10"}
    assert names(inbox.get(INBOX, one_day)) == ["Biel"]


@pytest.mark.parametrize(
    ("order", "expected"),
    [("", ["Àlex", "Biel", "Núria"]), ("data", ["Núria", "Biel", "Àlex"]),
     ("-nom", ["Núria", "Biel", "Àlex"]), ("motiu", ["Biel", "Núria", "Àlex"]),
     ("email", ["Àlex", "Biel", "Núria"])],
)  # fmt: skip
def test_1_messages_order(inbox, order, expected):
    if "nom" in order:  # la col·lació de la base de dades pot posar «À» al final
        ContactMessage.objects.filter(name="Àlex").update(name="Alex")
        expected = ["Alex" if name == "Àlex" else name for name in expected]
    assert names(inbox.get(INBOX, {"ordre": order})) == expected


def test_2_the_reason_filter_goes_with_the_search_and_the_text_stays_out(inbox):
    quotes = ContactReason.objects.get(name="Quotes")
    data = {"ordre": "", "q": "example.org", "motiu": quotes.pk}
    response = inbox.post(INBOX, data, headers={"HX-Request": "true"})
    assert names(response) == ["Àlex", "Núria"]
    assert response["HX-Replace-Url"] == f"{INBOX}?motiu={quotes.pk}"
    assert "example.org" not in str(response.headers)
    assert "no-store" in response["Cache-Control"]
    assert len(names(inbox.get(INBOX, {"q": "biel"}))) == 3  # a l'adreça no busca


def test_4_a_message_out_of_scope_is_never_confirmed(inbox):
    for real, invented in (("Zoe", "Zzz"), ("Fora", "Zzzz")):
        found, nothing = search(inbox, INBOX, real), search(inbox, INBOX, invented)
        assert names(found) == names(nothing) == []
        assert visible(found) == visible(nothing)


def test_4_a_search_without_wp5_or_wp7_is_not_found(three, make_admin):  # noqa: F811
    client = admin_client(make_admin(R.TREASURER))
    assert search(client, INBOX, "nuria").status_code == 404
    assert search(client, SUBSCRIBERS, "confirmada").status_code == 404


def test_1_subscribers_search(subscribers):
    assert names(search(subscribers, SUBSCRIBERS, "BIEL")) == ["biel"]
    assert names(search(subscribers, SUBSCRIBERS, "prova.example.org")) == ["anna", "biel", "laia"]


def test_1_subscribers_dates_in_local_time(subscribers):
    one_day = {"des_de": "2026-05-10", "fins_a": "2026-05-10"}
    assert names(subscribers.get(SUBSCRIBERS, one_day)) == ["biel"]


@pytest.mark.parametrize(
    ("order", "expected"),
    [("", ["anna", "biel", "laia"]), ("data", ["laia", "biel", "anna"]),
     ("-correu", ["laia", "biel", "anna"]), ("preferencia", ["laia", "anna", "biel"]),
     ("token", ["anna", "biel", "laia"])],
)  # fmt: skip
def test_1_subscribers_order(subscribers, order, expected):
    assert names(subscribers.get(SUBSCRIBERS, {"ordre": order})) == expected


def test_4_who_left_or_has_not_confirmed_is_never_found(subscribers):
    left, pending = "baixa@example.org", "pendent@example.org"
    nothing = search(subscribers, SUBSCRIBERS, "ningu@example.org")
    for text in (left, pending):
        found = search(subscribers, SUBSCRIBERS, text)
        assert names(found) == [] and visible(found) == visible(nothing)
    assert "Cap subscripció amb aquests filtres." in main_of(nothing.content.decode())


def test_2_a_search_is_not_an_export_and_the_file_has_everyone(subscribers):
    exported = AuditEntry.objects.filter(action="website.subscribers_exported")
    response = subscribers.post(
        SUBSCRIBERS, {"ordre": "correu", "q": "biel"}, headers={"HX-Request": "true"}
    )
    assert response["Content-Type"].startswith("text/html") and not exported.exists()
    assert response["HX-Replace-Url"] == f"{SUBSCRIBERS}?ordre=correu"
    assert "biel" not in str(response.headers)
    file = subscribers.post(f"{SUBSCRIBERS}?des_de=2026-05-10")  # el botó, amb la llista filtrada
    assert len(file.content.splitlines()) == 4 and exported.count() == 1


@pytest.mark.parametrize("which", ["inbox", "subscribers"])
def test_the_number_of_queries_does_not_grow_with_the_rows(request, which):
    client = request.getfixturevalue(which)
    url = INBOX if which == "inbox" else SUBSCRIBERS

    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert names(search(client, url, "example"))
        return len(captured)

    queries()
    few = queries()
    for n in range(10):
        _message()
        NewsletterSubscription.objects.create(
            email=f"s{n}@example.org", token=str(n), status="confirmed",
            requested_at=NIGHTS[0], confirmed_at=NIGHTS[0],
        )  # fmt: skip
    assert queries() == few
