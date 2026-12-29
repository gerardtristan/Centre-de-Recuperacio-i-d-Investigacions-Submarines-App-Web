"""ENC-151 (b): les dues portes per respondre un preu que puja (criteris 1 i 6; RN-M03-11).
El compte de cada persona i l'enllaç de convidat. Els càrrecs, encesos només dins de la prova.
Només dades inventades."""

import time

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.activities.tests.test_convidats_menors_enc025 import CHILD, TO
from apps.core.models import GuestLink, Notice, OutgoingEmail
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import last_token, main, open_link
from apps.equipment import rental_charges

from .test_assignments import keeper, manager  # noqa: F401 (fixtures)
from .test_costos_preus_enc151 import (  # noqa: F401 (fixtures)
    activity,
    amounts,
    centre,
    key,
    rent,
    save,
    treasurer,
)
from .test_preu_puja_enc151 import (  # noqa: F401 (fixture)
    ACCEPTED,
    ASKED,
    MINE,
    account,
    ana,
    raise_to,
    state,
    without_account,
)
from .test_rental_charges import switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
GUEST_ANSWER = reverse("equipment:guest_price_answer")


def reply(client, row, answer="accepta", cents=1500, url=None):
    url = url or reverse("equipment:price_answer", args=[row.pk])
    return client.post(f"{url}?preu={cents}", {"resposta": answer})


def signed_in(row):
    client = Client()
    client.force_login(account(row))
    session = client.session
    session[AREA_SESSION_KEY], session[AUTH_AT_SESSION_KEY] = AREA_PERSONAL, time.time()
    session.save()
    return client


def test_the_participant_sees_both_prices_and_accepts(ana, treasurer):  # noqa: F811
    raise_to(ana, treasurer)
    client = signed_in(ana)
    page = client.get(MINE).content.decode().replace("\xa0", " ")
    assert "El preu ha pujat: Jaquet" in page and "Accepto pagar 15,00 €" in page
    reply(client, ana, cents=1400)  # un altre preu que el que hi ha
    assert state(ana) == ASKED
    assert "El preu ha tornat a canviar" in client.get(MINE).content.decode()
    assert reply(client, ana).status_code == 303 and state(ana) == ACCEPTED
    assert "El preu ha pujat" not in client.get(MINE).content.decode()


def test_nobody_answers_for_someone_else(ana, treasurer, centre, make_admin):  # noqa: F811
    other = rent(ana.activity, centre, treasurer, "Biel")
    raise_to(ana, treasurer)  # tots dos, que són a la mateixa fila
    assert reply(signed_in(other), ana).status_code == 404
    staff = Client()
    staff.force_login(treasurer)
    assert reply(staff, ana).status_code != 303 or state(ana) == ASKED
    assert reply(Client(), ana).status_code == 302  # a l'entrada
    assert state(ana) == ASKED and state(other) == ASKED
    client = signed_in(ana)
    assert client.get(reverse("equipment:price_answer", args=[ana.pk])).status_code == 405
    assert reply(client, ana, "potser").status_code == 404
    assert reply(client, ana, cents="-1").status_code == 404
    assert reply(client, ana, url=GUEST_ANSWER).url == reverse("core:guest")  # sense enllaç
    assert state(ana) == ASKED


@pytest.mark.parametrize("child", [False, True])
def test_a_guest_answers_through_their_link(activity, centre, treasurer, switch_on, child):  # noqa: F811
    row = without_account(activity, centre, treasurer, birth_date=CHILD if child else None)
    other = rent(activity, centre, treasurer, "Biel")
    OutgoingEmail.objects.all().delete()
    raise_to(row, treasurer)
    sent = OutgoingEmail.objects.get(person=row.enrolment.person)
    assert sent.to_address == (TO if child else "convidada@example.org")
    token, client = last_token(), Client()
    assert reply(client, row, url=GUEST_ANSWER).url == reverse("core:guest")  # sense obrir-lo
    assert state(row) == ASKED
    page = main(open_link(client, token)).replace("\xa0", " ")
    assert "El preu ha pujat: Jaquet" in page and "Accepto pagar 15,00 €" in page
    assert "&lt;section" not in page and page.count("boto-principal") == 1
    # Amb l'enllaç, només el seu: la porta dels comptes no s'obre.
    assert reply(client, other).status_code == 302 and state(other) == ASKED
    assert reply(client, row, url=GUEST_ANSWER).status_code == 303
    assert state(row) == ACCEPTED and state(other) == ASKED
    after = main(client.get(reverse("core:guest"))).replace("\xa0", " ")
    assert "15,00 €" in after and "El preu ha pujat" not in after


def test_a_guest_who_does_not_want_it(activity, centre, treasurer, switch_on):  # noqa: F811
    row = without_account(activity, centre, treasurer)
    raise_to(row, treasurer)
    client = Client()
    open_link(client, last_token())
    page = main(client.post(f"{GUEST_ANSWER}?preu=1500", {"resposta": "no_llogo"}, follow=True))
    assert state(row)[2:] == ("cancelled", (1200, "cancelled"))
    assert "aquest material ja no és a la teva llista" in page and "avis-error" not in page


def test_criterion_1_switched_off_nothing_is_seen_or_answered(
    activity, centre, treasurer, monkeypatch  # noqa: F811
):  # fmt: skip
    with monkeypatch.context() as on:
        on.setattr(rental_charges, "enabled", lambda: True)
        ana = rent(activity, centre, treasurer, "Ana")
        guest = without_account(activity, centre, treasurer)
        raise_to(ana, treasurer)
        token = last_token()
    Notice.objects.all().delete()
    client, visitor = signed_in(ana), Client()
    for page in (client.get(MINE).content.decode(), main(open_link(visitor, token))):
        assert "El preu ha pujat" not in page and "15,00" not in page
    assert reply(client, ana).status_code == 404
    assert reply(visitor, guest, url=GUEST_ANSWER).status_code == 404
    assert state(ana) == ASKED and state(guest) == ASKED
    # I sense cap càrrec, pujar un preu no avisa ningú ni proposa res.
    OutgoingEmail.objects.all().delete()
    links = GuestLink.objects.count()
    row = rent(activity, centre, treasurer, "Biel")
    group = key(row)
    assert save(activity, treasurer, row, group=group, price="15")[0] == 1
    assert amounts(row) == [(1000, 1500)] and state(row)[1] is None
    assert not (OutgoingEmail.objects.exists() or Notice.objects.exists())
    assert GuestLink.objects.count() == links
