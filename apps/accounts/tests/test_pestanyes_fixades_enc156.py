"""ENC-156 (decisió 134; P-96): les pestanyes fixades, al servidor. Són del compte, a qualsevol
ordinador; se'n desa el camí i no el títol; una sense permís no surt. Només dades inventades."""

import time
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.db.models import QuerySet
from django.urls import reverse

from apps.accounts import privacy, tabs
from apps.accounts.models import Account, PinnedTab
from apps.accounts.security import AREA_PERSONAL
from apps.core.models import AccountRole, Person, Role
from apps.core.permissions import effective_permissions
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.core.tests.test_search_permissions import give
from conftest import CommittedDataTestCase, run_together

from .test_titols_pestanyes_enc155 import MOVEMENTS, ROSTER, ficha  # noqa: F401 (fixture)

R = Role.Code
PIN = reverse("administration:tab_pin")
ORDER = reverse("administration:tab_pin_order")
TITLES = reverse("administration:tab_titles")
AUDIT = reverse("administration:audit_log")

pytestmark = pytest.mark.django_db


def pin(client, url, pinned="1"):
    response = client.post(PIN, {"url": url, "pinned": pinned})
    assert response.status_code == 200, response.content
    return [tab["url"] for tab in response.json()["pinned"]]


def pinned(client):
    return [tab["url"] for tab in client.post(TITLES).json()["pinned"]]


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


def test_they_are_there_on_another_computer_and_no_other_account_sees_them(admin, make_admin):  # noqa: F811
    assert pin(admin_client(admin), ROSTER) == [ROSTER]
    assert pin(admin_client(admin), ROSTER) == [ROSTER]  # dues vegades no en fa dues
    assert pinned(admin_client(admin)) == [ROSTER]
    other = admin_client(make_admin(R.ADMINISTRATOR))
    assert pinned(other) == [] and pin(other, ROSTER, "0") == []
    assert pinned(admin_client(admin)) == [ROSTER]
    assert pin(admin_client(admin), ROSTER, "0") == []


def test_only_the_path_is_kept_and_the_title_is_of_the_moment(admin, ficha):  # noqa: F811
    client = admin_client(admin)
    pin(client, ficha)
    assert client.post(TITLES).json()["pinned"][0]["title"] == "Soci 0042 · Aina Inventada"
    assert list(PinnedTab.objects.values_list("path", flat=True)) == [ficha]
    kept = pin(client, f"{MOVEMENTS}?account=1&q=Aina+Inventada")  # el text d'una cerca, mai
    assert kept == [ficha, f"{MOVEMENTS}?account=1"]


def test_only_a_screen_that_the_account_can_open(make_admin):  # noqa: F811
    give(R.SHOP_MANAGER, "treasury.view")
    client = admin_client(make_admin(R.SHOP_MANAGER))
    for url in (
        ROSTER, f"//example.org{MOVEMENTS}", f"https://example.org{MOVEMENTS}", "",
        "javascript:alert(1)", reverse("members:card"), reverse("administration:logout"),
    ):  # fmt: skip
        response = client.post(PIN, {"url": url, "pinned": "1"})
        assert response.status_code == 400, url
        assert response.json() == {"error": "Aquesta pantalla no es pot fixar."}  # tampoc diu què
    assert not PinnedTab.objects.exists()


def test_without_the_permission_it_hides_and_comes_back_to_its_place(make_admin):  # noqa: F811
    give(R.SHOP_MANAGER, "members.list", "treasury.view", "core.audit.view")
    client = admin_client(make_admin(R.SHOP_MANAGER))
    for url in (ROSTER, MOVEMENTS, AUDIT):
        pin(client, url)
    give(R.SHOP_MANAGER, "members.list", "core.audit.view")
    assert pinned(client) == [ROSTER, AUDIT]
    moved = client.post(ORDER, {"url": [AUDIT, ROSTER, "/gestio/no-hi-es/"]}).json()["pinned"]
    assert [tab["url"] for tab in moved] == [AUDIT, ROSTER]
    give(R.SHOP_MANAGER, "members.list", "treasury.view", "core.audit.view")
    assert pinned(client) == [AUDIT, MOVEMENTS, ROSTER]


def test_there_is_a_maximum(admin, monkeypatch):
    monkeypatch.setattr(tabs, "MAX_TABS", 2)
    client = admin_client(admin)
    pin(client, ROSTER)
    pin(client, MOVEMENTS)
    response = client.post(PIN, {"url": AUDIT, "pinned": "1"})
    assert response.status_code == 400 and "Ja en tens 2 de fixades" in response.json()["error"]


@pytest.mark.parametrize("url", [PIN, ORDER])
def test_only_by_post_with_csrf_and_an_administration_session(
    url, client, admin, login_as, personal_account
):
    data = {"url": ROSTER, "pinned": "1"}
    assert client.post(url, data).status_code == 302
    assert login_as(personal_account, AREA_PERSONAL).post(url, data).status_code in (302, 401)
    own = admin_client(admin)
    assert own.get(url).status_code == 405
    own.handler.enforce_csrf_checks = True
    assert own.post(url, data).status_code == 403
    assert not PinnedTab.objects.exists()


def test_the_copy_of_the_data_has_them_and_anonymising_removes_them(make_admin, admin):  # noqa: F811
    person = make_admin(R.TREASURER).person
    account = person.accounts.get(kind="admin")
    pin(admin_client(account), MOVEMENTS)
    pin(admin_client(admin), ROSTER)
    assert MOVEMENTS in str(privacy.export(person))
    Person.objects.filter(pk=person.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0777"
    )
    person.refresh_from_db()
    privacy.anonymise(person, by=admin)
    assert list(PinnedTab.objects.values_list("account", flat=True)) == [admin.pk]


class TestTwoAtOnce(CommittedDataTestCase):
    def test_two_requests_at_once_do_not_pass_the_maximum(self):
        person = Person.objects.create(first_name="Pestanyes", origin="in_person")
        account = Account.objects.create_admin(person, "pestanyes.prova")
        role = Role.objects.get(code="administrator")
        AccountRole.objects.create(admin_account=account, role=role)
        count = QuerySet.count

        def slow(query):  # eixampla la finestra entre comptar i desar
            found = count(query)
            time.sleep(0.5 if query.model is PinnedTab else 0)
            return found

        def fix(url):
            try:
                tabs.pin(account, effective_permissions(account), url)
            except ValidationError as error:
                return error.messages[0]
            return ""

        with mock.patch.object(tabs, "MAX_TABS", 1), mock.patch.object(QuerySet, "count", slow):
            results = run_together([lambda: fix(ROSTER), lambda: fix(MOVEMENTS)])
        assert PinnedTab.objects.filter(account=account).count() == 1
        assert sum("Ja en tens 1" in text for text in results) == 1
