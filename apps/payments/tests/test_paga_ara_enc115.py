# ruff: noqa: F811
"""ENC-115 (MAN-65, decisió 133; RN-M05b-04, P-1249 A): mentre un càrrec té un pagament «a revisar»,
cap pantalla no ofereix pagar-lo i totes diuen «No tornis a pagar»; quan el tresorer el tanca com a
no cobrat, el botó torna. Als vuit llocs que encara el tenien; l'inici ja ho feia. Proveïdor fals,
sense xarxa. Només dades inventades."""

import datetime
import html
import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities.tests.test_deadlines import (  # noqa: F401 (`manager`, fixture)
    a_member,
    an_open_outing,
    enrol,
    manager,
)
from apps.core.models import OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences.models import LicenceType
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.members.fee_rules import local_today
from apps.members.models import MembershipType
from apps.members.tests.test_cards import account_for, add_fee, paid_member
from apps.members.tests.test_inici_que_has_de_fer_dx222 import supplement
from apps.payments import checkout, reviews
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.tests.test_guest_payment import (  # noqa: F401
    charge,
    configured,
    guest,
    guest_charge,
    link,
)
from apps.payments.tests.test_under_review_enc102 import DONT_PAY, review

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("january_2027")]
IN_FIVE_DAYS = datetime.timedelta(days=5)


@pytest.fixture
def member_fee(login_as):
    member = paid_member()
    fee = add_fee(member, period=2027)
    return fee, login_as(account_for(member), AREA_PERSONAL)


@pytest.fixture
def fees(member_fee):
    fee, client = member_fee
    return fee.charge, client, reverse("members:fees"), "Paga ara"


@pytest.fixture
def fee_detail(member_fee):
    fee, client = member_fee
    return fee.charge, client, reverse("members:fee_detail", args=[fee.pk]), "Paga ara"


@pytest.fixture
def supporter():
    member = paid_member()
    member.type = MembershipType.objects.get(code="supporter")
    member.save()
    return member


@pytest.fixture
def change_type(login_as, supporter):
    member = supporter
    fee = supplement(member, local_today() + IN_FIVE_DAYS)
    client = login_as(account_for(member), AREA_PERSONAL)
    return fee.charge, client, reverse("members:change_type"), "Paga ara"


@pytest.fixture
def guest_page(guest, link):
    return link.charge, guest, reverse("core:guest"), "Paga ara"


@pytest.fixture
def enrolled(login_as, manager):
    account = a_member()
    row = enrol(an_open_outing(manager), account)
    return row, login_as(account, AREA_PERSONAL)


@pytest.fixture
def my_activities(enrolled):
    row, client = enrolled
    return row.charge, client, reverse("activities:mine"), "Paga-la"


@pytest.fixture
def enrolment(enrolled):
    row, client = enrolled
    return row.charge, client, reverse("activities:member_enrol", args=[row.activity_id]), "Paga-la"


@pytest.fixture
def licence(login_as, personal_account, make_licence):
    own = guest_charge(lambda *args, **kwargs: personal_account.person)
    make_licence(person=personal_account.person, charge=own)
    client = login_as(personal_account, AREA_PERSONAL)
    return own, client, reverse("licences:mine"), "Paga-la"


PLACES = (
    "fees", "fee_detail", "change_type", "guest_page", "my_activities", "enrolment", "licence",
)  # fmt: skip


def main(client, url):
    return html.unescape(client.get(url).content.decode()).split("<main", 1)[1]


@pytest.mark.parametrize("place", PLACES)
def test_the_button_waits_for_the_review(place, request, make_admin):
    payable, client, url, button = request.getfixturevalue(place)
    page = main(client, url)
    assert button in page and DONT_PAY not in page

    attempt = review(payable)
    page = main(client, url)
    assert DONT_PAY in page
    assert button not in page and reverse("payments:charge", args=[payable.pk]) not in page
    assert "paga el suplement" not in page and "falta pagar-la" not in page

    treasurer = make_admin(Role.Code.TREASURER)
    reviews.close(attempt, outcome="failed", note="No consta (prova).", by=treasurer)
    if place == "guest_page":  # el convidat torna amb l'enllaç nou que acaba de rebre
        body = OutgoingEmail.objects.latest("pk").body_text
        client.get(re.search(r"/convidat/[\w-]+/", body).group())
    page = main(client, url)
    assert button in page and DONT_PAY not in page


def test_nor_does_an_overdue_supplement_say_it_can_still_be_paid(login_as, supporter):
    fee = supplement(supporter, local_today() - IN_FIVE_DAYS)
    client = login_as(account_for(supporter), AREA_PERSONAL)
    assert "Encara el pots pagar" in main(client, reverse("members:change_type"))
    review(fee.charge)
    page = main(client, reverse("members:change_type"))
    assert DONT_PAY in page and "Encara el pots pagar" not in page


def menu(client):
    page = html.unescape(client.get(reverse("members:profile")).content.decode())
    return page.split('class="ramillete-lateral"', 1)[1].split("</nav>", 1)[0]


def test_the_menu_of_the_members_area(member_fee):
    """El menú és a totes les pantalles: mentre hi hagi una altra quota per pagar, hi porta."""
    fee, client = member_fee
    assert "Paga ara" in menu(client)
    review(fee.charge)
    assert "Paga ara" not in menu(client) and "No tornis a pagar" in menu(client)
    add_fee(fee.member, period=2028)
    assert "Paga ara" in menu(client) and "No tornis a pagar" not in menu(client)


def test_only_the_reviewed_fee_loses_the_button(member_fee):
    fee, client = member_fee
    other = add_fee(fee.member, period=2028)
    review(fee.charge)
    page = main(client, reverse("members:fees"))
    assert page.count("Paga ara") == 1 and page.count(DONT_PAY) == 1
    assert reverse("payments:charge", args=[other.charge_id]) in page


@pytest.mark.parametrize("place", ["fees", "my_activities", "licence"])
def test_the_lists_ask_once_whatever_their_length(place, request, manager, make_licence):
    payable, client, url, _button = request.getfixturevalue(place)

    def asked():
        with CaptureQueriesContext(connection) as queries:
            client.get(url)
        return sum('FROM "payments_paymentattempt"' in q["sql"] for q in queries)

    review(payable)
    before = asked()
    if place == "fees":
        review(add_fee(payable.annual_fee.member, period=2028).charge)
    elif place == "my_activities":
        account = payable.person.accounts.get()
        review(enrol(an_open_outing(manager), account).charge)
    else:
        other = guest_charge(lambda *args, **kwargs: payable.person)
        kind = LicenceType.objects.exclude(licences__person=payable.person).first()
        make_licence(person=payable.person, licence_type=kind, charge=other)
        review(other)
    assert client.get(url).content.decode().count("No tornis a pagar") >= 2
    assert asked() == before


@pytest.mark.parametrize("method", ["card", "bizum", "saved_card"])
def test_it_is_the_rule_of_the_payment_screen(member_fee, method):
    fee, _client = member_fee
    assert checkout.under_review([fee.charge_id]) == {}
    review(fee.charge, method)
    assert set(checkout.under_review([fee.charge_id])) == {fee.charge_id}
    assert checkout.payment_status(fee.charge).state == checkout.CARD_REVIEW


def test_the_text_is_true_whatever_the_reason(member_fee):
    """El motiu pot ser que falta la confirmació del banc o qualsevol altre (`ReviewCode`)."""
    fee, client = member_fee
    review(fee.charge)
    for name in ("core:home", "members:fees"):
        page = html.unescape(client.get(reverse(name)).content.decode())
        assert DONT_PAY in page and "confirmació del banc" not in page
    page = html.unescape(
        client.get(reverse("payments:charge", args=[fee.charge_id])).content.decode()
    )
    assert DONT_PAY in page and "confirmació del banc" not in page
    assert Attempt.objects.count() == 1
