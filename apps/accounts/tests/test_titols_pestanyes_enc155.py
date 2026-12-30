"""ENC-155 (decisió 134; P-96, RN-M01-110): els títols de les pestanyes obertes. Els posa el
servidor cada cop, amb el permís del moment, i no en queda res enlloc. Només dades inventades."""

from datetime import date

import pytest
from django.contrib.sessions.models import Session
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.core.models import AuditEntry, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.core.tests.test_search_permissions import every_log, give  # noqa: F401 (fixture)
from apps.members.models import Member, MembershipType

R = Role.Code
URL = reverse("administration:tab_titles")
ROSTER = reverse("administration:members_list")
MOVEMENTS = reverse("administration:treasury_movements")

pytestmark = pytest.mark.django_db


@pytest.fixture
def ficha(make_person):
    member = Member.objects.create(
        person=make_person("Aina", "Inventada"),
        type=MembershipType.objects.get(code="full"),
        member_number=42,
        joined_on=date(2026, 1, 10),
        status=Member.Status.ACTIVE,
    )
    return reverse("administration:member_detail", args=[member.pk])


def titles(client, *urls):
    response = client.post(URL, {"url": urls})
    assert response.status_code == 200 and response.json()["pinned"] == []
    return {tab["url"]: tab["title"] for tab in response.json()["tabs"]}


def test_a_record_with_its_name_and_a_screen_of_the_menu_with_its_filters(make_admin, ficha):  # noqa: F811
    client = admin_client(make_admin(R.ADMINISTRATOR))
    filtered = f"{MOVEMENTS}?account=1&pagina=2"
    assert titles(client, ficha, filtered, ROSTER) == {
        ficha: "Soci 0042 · Aina Inventada",
        filtered: "Moviments",  # l'adreça torna com l'ha enviada el navegador
        ROSTER: "Llistat de socis",
    }


def test_a_tab_goes_away_with_the_permission(make_admin, ficha):  # noqa: F811
    give(R.SHOP_MANAGER, "members.list")
    client = admin_client(make_admin(R.SHOP_MANAGER))
    assert set(titles(client, ficha, ROSTER)) == {ficha, ROSTER}
    give(R.SHOP_MANAGER, "treasury.view")
    assert titles(client, ficha, ROSTER, MOVEMENTS) == {MOVEMENTS: "Moviments"}
    give(R.SHOP_MANAGER)
    assert titles(client, ficha, ROSTER, MOVEMENTS) == {}


def test_a_screen_without_a_title_says_where_it_hangs_from(make_admin):  # noqa: F811
    """Una pantalla de sota d'una entrada del menú en porta el nom, si el compte veu l'entrada."""
    url = reverse("administration:website_page_editor", args=[1])
    assert titles(admin_client(make_admin(R.ADMINISTRATOR)), url) == {url: "Pàgines"}
    assert titles(admin_client(make_admin()), url) == {}


def test_a_record_that_does_not_exist_does_not_borrow_the_title_of_the_menu(make_admin):  # noqa: F811
    gone = reverse("administration:member_detail", args=[999999])
    assert titles(admin_client(make_admin(R.ADMINISTRATOR)), gone) == {}


def test_an_anonymised_person_is_only_the_reference(make_admin, ficha):  # noqa: F811
    Person.objects.filter(member__isnull=False).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0777"
    )
    assert titles(admin_client(make_admin(R.ADMINISTRATOR)), ficha) == {ficha: "A-0777"}


def test_only_addresses_of_the_administration_and_thirty_at_most(make_admin):  # noqa: F811
    client = admin_client(make_admin(R.ADMINISTRATOR))
    outside = [
        f"//example.org{ROSTER}", f"https://example.org{ROSTER}", "javascript:alert(1)", "",
        reverse("members:card"), reverse("administration:logout"),
    ]  # fmt: skip
    assert titles(client, *outside) == {}
    assert len(titles(client, *[f"{ROSTER}?pagina={n}" for n in range(40)])) == 30


def test_only_by_post_with_csrf_and_an_administration_session(
    client,
    make_admin,  # noqa: F811
    login_as,
    personal_account,
):
    assert client.post(URL, {"url": ROSTER}).status_code == 302
    member = login_as(personal_account, AREA_PERSONAL).post(URL, {"url": ROSTER})
    assert member.status_code in (302, 401) and b"Llistat" not in member.content
    admin = admin_client(make_admin(R.ADMINISTRATOR))
    assert admin.get(URL, {"url": ROSTER}).status_code == 405
    assert "no-store" in admin.post(URL, {"url": ROSTER})["Cache-Control"]
    admin.handler.enforce_csrf_checks = True
    assert admin.post(URL, {"url": ROSTER}).status_code == 403


def test_the_name_stays_nowhere(make_admin, ficha, every_log):  # noqa: F811
    client = admin_client(make_admin(R.ADMINISTRATOR))
    entries = AuditEntry.objects.count()
    assert "Aina Inventada" in titles(client, ficha)[ficha]
    assert "Inventada" not in " ".join(every_log) and AuditEntry.objects.count() == entries
    assert not any("Inventada" in str(s.get_decoded()) for s in Session.objects.all())
