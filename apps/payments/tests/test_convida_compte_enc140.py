"""ENC-140 (b) (decisió 134, resposta 4): després de pagar amb l'enllaç, la pàgina convida a crear
el compte, sense dir si ja n'hi ha cap, i l'enllaç no obre res més que aquell càrrec. Proveïdor
fals, sense xarxa. Només dades inventades."""

import datetime
import re
import time

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.core import charges
from apps.core.models import Charge, Person, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments.models import PaymentAttempt as Attempt
from apps.payments.tests.test_guest_payment import (  # noqa: F401 (fixtures)
    EMAIL,
    SYSTEM,
    charge,
    configured,
    guest,
    guest_charge,
    link,
    pay,
)
from apps.payments.tests.test_processing import notify, run_queue, transit  # noqa: F401
from conftest import PASSWORD

pytestmark = pytest.mark.django_db
PAGES = [reverse("core:guest"), reverse("payments:guest_charge")]
STATUS = reverse("payments:guest_status")
SIGNUP = f'href="{reverse("accounts:signup")}"'
# ruff: noqa: F811


def seen(client):
    """El que es veu a les tres respostes, sense el testimoni CSRF (canvia cada vegada)."""
    pages = [main_of(client.get(url).content.decode()) for url in PAGES]
    pages.append(client.get(STATUS).content.decode())
    return [re.sub(r'value="[\w]{64}"', "", page) for page in pages]


def mark_paid(charge):
    Charge.objects.filter(pk=charge.pk).update(status=Charge.Status.PAID)


def test_the_invitation_only_arrives_when_the_server_says_it_is_paid(guest, transit):
    assert not any(SIGNUP in page for page in seen(guest))
    pay(guest)
    back = main_of(guest.get(PAGES[1] + "?tornada=ok").content.decode())
    assert SIGNUP not in back  # la tornada del navegador no és cap prova de pagament
    assert not any(SIGNUP in page for page in seen(guest))
    notify(Attempt.objects.get())
    run_queue()
    for page in seen(guest):
        assert page.count(SIGNUP) == 1 and page.count("boto-principal") == 1


def test_it_says_the_same_with_or_without_an_account(guest, charge, make_person):
    """Qui té l'enllaç no pot saber si el correu ja és d'un compte o d'una altra persona."""
    mark_paid(charge)
    before = seen(guest)
    assert all(SIGNUP in page for page in before)
    other = make_person("Berta", "Titular", contact_email=EMAIL)
    assert seen(guest) == before
    account = Account.objects.create_personal(other, EMAIL, PASSWORD)
    assert seen(guest) == before
    Account.objects.filter(pk=account.pk).update(person=charge.person)
    assert seen(guest) == before
    assert not any(word in page for page in before for word in ("Mar", "Berta", EMAIL))


@pytest.mark.parametrize(
    ("changes", "invited"),
    [({"age": 13}, False), ({"age": 14}, True), ({"contact_email": ""}, False)],
)
def test_who_cannot_have_an_account_is_not_invited(guest, charge, changes, invited):
    mark_paid(charge)
    age = changes.pop("age", None)
    if age:
        changes["birth_date"] = timezone.localdate() - datetime.timedelta(days=366 * age)
    Person.objects.filter(pk=charge.person_id).update(**changes)
    assert [SIGNUP in page for page in seen(guest)] == [invited] * 3


def test_someone_with_an_open_session_is_not_invited(guest, charge, personal_account):
    mark_paid(charge)
    guest.force_login(personal_account)
    session = guest.session  # en entrar, l'enllaç obert hi continua
    session[AREA_SESSION_KEY], session[AUTH_AT_SESSION_KEY] = AREA_PERSONAL, time.time()
    session.save()
    page = main_of(guest.get(PAGES[0]).content.decode())
    assert "Aquest pagament ja està fet" in page and SIGNUP not in page


def test_5_the_link_opens_nothing_but_its_charge(guest, charge, make_person):
    """Criteri 5: ni un altre càrrec de la mateixa persona, ni cap pantalla amb compte."""
    second = charges.create_charge(
        charge.person, kind=Charge.Kind.ENROLMENT, amount_cents=4500,
        concept="Sortida a les Medes (inventada)", origin="proves", by=SYSTEM,
        department=charge.department,
    )  # fmt: skip
    foreign = guest_charge(make_person, "Bateig de mar (inventat)")
    for paid in (False, True):
        if paid:
            mark_paid(charge)
        for page in seen(guest):
            assert "Medes" not in page and "Bateig" not in page and "45,00" not in page
        for target in (charge, second, foreign):
            response = guest.get(reverse("payments:charge", args=[target.pk]))
            assert response.status_code == 302
            assert response["Location"].startswith(reverse("accounts:login"))
        for name in ("core:home", "members:fees", "members:profile"):
            assert guest.get(reverse(name)).status_code == 302, name
    assert pay(guest)["Location"] == PAGES[1]
    assert not Attempt.objects.filter(charge__in=[second, foreign]).exists()


def test_the_list_links_the_name_to_the_file_without_a_query_per_row(
    login_as, make_admin, make_person, link
):
    client = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    url = reverse("administration:guest_links")
    client.get(url)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            page = main_of(client.get(url).content.decode())
        return len(captured), page

    few, page = queries()
    assert reverse("administration:non_member_detail", args=[link.person_id]) in page
    assert "<h1>Pagaments de persones sense compte</h1>" in page and "boto-principal" not in page
    for n in range(6):
        guest_charge(make_person, f"Curs inventat {n}")
    assert queries()[0] == few
