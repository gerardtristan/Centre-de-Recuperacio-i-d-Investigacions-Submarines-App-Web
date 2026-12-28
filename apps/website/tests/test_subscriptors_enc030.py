"""ENC-030 (a): el llistat de subscriptors del butlletí i la seva exportació (WP7; RN-M07-06 i 14;
CA-M07-10 i 18). Només dades inventades."""

import pytest
from django.http import Http404
from django.urls import reverse

from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.website import newsletter
from apps.website.models import NewsletterSubscription
from apps.website.tests.test_newsletter_sending_07 import enabled, three  # noqa: F401

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:website_subscribers")
NEWSLETTERS = reverse("administration:website_newsletters")


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


def exported():
    return AuditEntry.objects.filter(action="website.subscribers_exported")


def test_the_list_shows_who_receives_it_and_only_how_many_are_pending(three, admin):  # noqa: F811
    html = main_of(admin_client(admin).get(URL).content.decode())
    assert "confirmada@example.org" in html and "1 subscripció" in html
    assert "pendent@example.org" not in html and "baixa@example.org" not in html
    assert "1 persona encara no ha confirmat" in html
    assert three.token not in html
    assert not exported().exists()  # mirar-la no és exportar-la


def test_the_file_has_the_address_the_state_and_the_preference_and_nothing_else(three, admin):  # noqa: F811
    NewsletterSubscription.objects.filter(pk=three.pk).update(preference="Un resum al mes")
    response = admin_client(admin).post(URL)
    assert response["Content-Type"].startswith("text/csv")
    assert response["Content-Disposition"].startswith("attachment")
    assert response.content.decode("utf-8-sig").splitlines() == [
        "Correu;Estat;Preferència",
        "confirmada@example.org;Confirmada;Un resum al mes",
    ]


def test_each_export_is_recorded_without_any_address(three, admin):  # noqa: F811
    client = admin_client(admin)
    client.post(URL)
    client.post(URL)
    first, second = exported()
    assert first.actor_account == second.actor_account == admin
    assert first.details["rows"] == 1 and "@" not in str(first.details)
    log = client.get(reverse("administration:audit_log")).content.decode()
    assert "Llista de subscriptors exportada" in log


def test_an_address_is_never_read_as_a_formula(three, admin):  # noqa: F811
    NewsletterSubscription.objects.filter(pk=three.pk).update(
        email="+suma@example.org", preference="=1+1"
    )
    lines = newsletter.export_subscribers(actor=admin).decode("utf-8-sig").splitlines()
    assert lines[1] == "'+suma@example.org;Confirmada;'=1+1"


def test_who_no_longer_enters_as_a_client_is_not_listed(three, admin):  # noqa: F811
    NewsletterSubscription.objects.filter(pk=three.pk).update(
        basis=NewsletterSubscription.Basis.CLIENT
    )
    assert not newsletter.subscribers(admin).exists()  # l'excepció de client és apagada


@pytest.mark.parametrize("role", [R.PRESIDENT, R.SECRETARY, R.BOARD])
def test_ca_m07_18_only_with_wp7(three, make_admin, role):  # noqa: F811
    account = make_admin(role)
    client = admin_client(account)
    assert client.get(URL).status_code == client.post(URL).status_code == 404
    with pytest.raises(Http404):
        newsletter.export_subscribers(actor=account)
    assert not exported().exists()


def test_the_link_is_only_for_who_can_open_it(three, admin, make_admin):  # noqa: F811
    assert URL in main_of(admin_client(admin).get(NEWSLETTERS).content.decode())
    other = admin_client(make_admin(R.PRESIDENT))
    assert URL not in main_of(other.get(NEWSLETTERS).content.decode())


def test_ca_m07_10_with_the_newsletter_off_it_is_not_found(admin):
    client = admin_client(admin)
    assert client.get(URL).status_code == client.post(URL).status_code == 404


def test_the_list_is_paged(three, admin):  # noqa: F811
    NewsletterSubscription.objects.bulk_create(
        NewsletterSubscription(email=f"s{n:03}@example.org", token=f"t{n}", status="confirmed",
                               requested_at=three.requested_at, confirmed_at=three.confirmed_at)
        for n in range(60)
    )  # fmt: skip
    client = admin_client(admin)
    html = main_of(client.get(URL + "?ordre=correu").content.decode())
    assert "61 subscripcions" in html and "Pàgina 1 de 2" in html and "s058@" not in html
    assert "s058@example.org" in client.get(URL + "?ordre=correu&pagina=2").content.decode()
    assert len(client.post(URL).content.splitlines()) == 62  # el fitxer, sencer
