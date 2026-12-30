"""ENC-154 (decisió 134): les dreceres de l'inici de l'administració, al servidor. Quines adreces
s'accepten, què se'n desa, qui les veu, l'ordre, el màxim (també amb dues peticions alhora) i la
RGPD. Només dades inventades."""

import importlib
import time
from datetime import date
from unittest import mock

import pytest
from django import forms
from django.contrib.messages import get_messages
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.urls import get_resolver, reverse

from apps.accounts import internal_address, privacy, shortcuts
from apps.accounts.models import Account, Shortcut
from apps.accounts.security import AREA_PERSONAL
from apps.core import business_settings
from apps.core.icones import NAMES
from apps.core.listing import ListingForm
from apps.core.models import (
    AccountRole,
    PermissionMatrixVersion,
    Person,
    Role,
    RolePermission,
    Setting,
)
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.core.tests.test_search_permissions import give
from apps.members.models import Member, MembershipType
from conftest import CommittedDataTestCase, run_together

R = Role.Code
HOME = reverse("administration:home")
ADD = reverse("administration:shortcut_add")
REMOVE = reverse("administration:shortcut_remove")
ORDER = reverse("administration:shortcut_order")
ROSTER = reverse("administration:members_list")
MOVEMENTS = reverse("administration:treasury_movements")
AUDIT = reverse("administration:audit_log")

pytestmark = pytest.mark.django_db


def said(response):
    return " ".join(str(m) for m in get_messages(response.wsgi_request))


def add(client, url=ROSTER, name="Els socis", **data):
    response = client.post(ADD, {"name": name, "url": url, "icon": "list", **data})
    assert response.status_code == 303
    return response


def names(client):
    return [s["name"] for s in client.get(HOME).context["shortcuts"]]


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def member(make_person):
    return Member.objects.create(
        person=make_person("Aina", "Inventada"),
        type=MembershipType.objects.get(code="full"),
        member_number=42,
        joined_on=date(2026, 1, 10),
        status=Member.Status.ACTIVE,
    )


# --- Criteri 1: només adreces de l'administració, i què se'n desa ---------------------------------


def test_only_addresses_of_the_administration_are_saved(admin, member):
    client = admin_client(admin)
    refused = [
        f"https://example.org{ROSTER}", f"//example.org{ROSTER}", f"/\\example.org{ROSTER}",
        f"\\\\example.org{ROSTER}", "javascript:alert(1)", "java\nscript:alert(1)",
        "http://testserver", ROSTER.lstrip("/"), "/no-existeix/",
        reverse("members:card"),  # no és de l'administració
        reverse("administration:login"), reverse("administration:logout"),
        reverse("administration:search"), ADD,  # només POST
        reverse("administration:member_edit", args=[member.pk]),  # no se sap quin permís demana
        reverse("administration:member_detail", args=[member.pk + 1]),
    ]  # fmt: skip
    for url in refused:
        assert "no pot ser una drecera" in said(add(client, url)), url
    assert "massa llarga" in said(add(client, ROSTER + "?estat=" + "a" * 500))
    assert not Shortcut.objects.exists()


def test_a_link_of_this_site_or_a_path_keeps_the_path_and_the_filters(admin, member):
    client = admin_client(admin)
    ficha = reverse("administration:member_detail", args=[member.pk])
    for url, saved in [
        (f"http://testserver{ROSTER}?estat=unpaid&ordre=-numero#llistat-resum",
         f"{ROSTER}?estat=unpaid&ordre=-numero"),
        (f"{MOVEMENTS}?des_de=2026-01-01&account=3", f"{MOVEMENTS}?des_de=2026-01-01&account=3"),
        (ficha, ficha),
    ]:  # fmt: skip
        assert "hem desat la drecera" in said(add(client, url))
        assert Shortcut.objects.latest("pk").path == saved
    assert [s["url"] for s in client.get(HOME).context["shortcuts"]][-1] == ficha


def test_a_free_text_search_is_never_saved(admin):
    client = admin_client(admin)
    for query in (
        "q=Aina+Inventada", "nom=Aina", "cerca=aina%40example.org", "correu=aina%40example.org",
        "document=12345678Z", "target_id=12345678Z", "estat=Aina+Inventada", "soci=42",
    ):  # fmt: skip
        add(client, f"{ROSTER}?{query}&tipus=full")
        assert Shortcut.objects.latest("pk").path == f"{ROSTER}?tipus=full", query


def test_the_filters_are_the_ones_of_the_lists_and_never_a_text_field():
    get_resolver().url_patterns  # noqa: B018 (carrega les vistes, amb els seus formularis)
    seen = [ListingForm]
    for form in seen:
        seen += form.__subclasses__()
    assert len(seen) > 15
    for form in seen[1:]:
        for name, field in form.base_fields.items():
            if name == "format":  # el de l'exportació: una descàrrega no és una pantalla
                continue
            assert (name in internal_address.FILTERS) != (type(field) is forms.CharField), name


# --- Criteri 2: el permís del moment --------------------------------------------------------------


def test_a_shortcut_without_permission_hides_and_comes_back(make_admin, member):  # noqa: F811
    ficha = reverse("administration:member_detail", args=[member.pk])
    give(R.SHOP_MANAGER, "treasury.view", "members.list")
    client = admin_client(make_admin(R.SHOP_MANAGER))
    add(client, MOVEMENTS, "Moviments")
    add(client, ficha, "Fitxa")
    add(client, f"{ROSTER}?estat=unpaid", "Impagats")

    give(R.SHOP_MANAGER, "treasury.view")
    context = client.get(HOME).context
    assert [s["name"] for s in context["shortcuts"]] == ["Moviments"]
    assert context["shortcut_count"] == 3  # també compta per al màxim
    assert "no pot ser una drecera" in said(add(client, ROSTER))

    give(R.SHOP_MANAGER, "treasury.view", "members.list")
    assert names(client) == ["Moviments", "Fitxa", "Impagats"]


# --- Criteri 3: l'ordre ---------------------------------------------------------------------------


@pytest.fixture
def four(make_admin):  # noqa: F811
    """Quatre dreceres; la segona («Socis») amb un permís que es pot treure."""
    give(R.SHOP_MANAGER, "treasury.view", "members.list", "core.audit.view")
    client = admin_client(make_admin(R.SHOP_MANAGER))
    for url, name in [(MOVEMENTS, "A"), (ROSTER, "Socis"), (AUDIT, "B"), (HOME, "C")]:
        add(client, url, name)
    return client, {s.name: s.pk for s in Shortcut.objects.all()}


def test_the_whole_order_and_one_step_up_or_down(four):
    client, pk = four
    assert client.post(ORDER, {"id": [pk[n] for n in ("C", "B", "Socis", "A")]}).status_code == 303
    assert names(client) == ["C", "B", "Socis", "A"]
    client.post(ORDER, {"id": pk["B"], "move": "up"})
    assert names(client) == ["B", "C", "Socis", "A"]
    client.post(ORDER, {"id": pk["C"], "move": "down"})
    assert names(client) == ["B", "Socis", "C", "A"]
    client.post(ORDER, {"id": pk["B"], "move": "up"})  # als extrems, res
    client.post(ORDER, {"id": pk["A"], "move": "down"})
    assert names(client) == ["B", "Socis", "C", "A"]


def test_a_hidden_shortcut_keeps_its_place(four):
    client, pk = four
    give(R.SHOP_MANAGER, "treasury.view", "core.audit.view")
    assert names(client) == ["A", "B", "C"]
    client.post(ORDER, {"id": pk["B"], "move": "up"})  # passa per damunt d'«A», no de l'amagada
    assert names(client) == ["B", "A", "C"]
    client.post(ORDER, {"id": [pk["C"], pk["B"], pk["A"]]})
    assert names(client) == ["C", "B", "A"]
    assert client.post(ORDER, {"id": pk["Socis"], "move": "up"}).status_code == 404
    give(R.SHOP_MANAGER, "treasury.view", "members.list", "core.audit.view")
    assert names(client) == ["C", "Socis", "B", "A"]


# --- Criteri 4: el nom i la icona -----------------------------------------------------------------


def test_the_name_is_asked_and_never_filled_with_somebody(admin, member):
    client = admin_client(admin)
    for blank in ("", "   "):
        text = said(add(client, reverse("administration:member_detail", args=[member.pk]), blank))
        assert "Posa un nom" in text and "No hi posis dades de ningú" in text
        assert "Aina" not in text
    assert "40 caràcters" in said(add(client, name="x" * 41))
    assert not Shortcut.objects.exists()


def test_without_a_known_icon_it_takes_the_one_of_the_screen(admin):
    client = admin_client(admin)
    add(client, icon="folder")
    add(client, icon="")
    add(client, HOME, icon="no-hi-es")
    context = client.get(HOME).context
    assert [s["icon"] for s in context["shortcuts"]] == ["folder", "users", "list"]
    codes = [code for code, _label in context["shortcut_icons"]]
    assert {"folder", "download"} <= set(codes) <= {"folder", "download", *NAMES}


# --- Criteri 5: cada compte, les seves; i qui hi entra --------------------------------------------


def test_each_account_only_sees_and_changes_its_own(make_admin):  # noqa: F811
    mine, other = admin_client(make_admin(R.ADMINISTRATOR)), admin_client(make_admin(R.TREASURER))
    add(mine, name="Meva")
    pk = Shortcut.objects.get().pk
    assert names(other) == []
    for url, data in [
        (REMOVE, {"id": pk}), (ORDER, {"id": pk}), (ORDER, {"id": pk, "move": "up"}),
        (REMOVE, {}), (REMOVE, {"id": "x"}), (ORDER, {"id": "9" * 30}),
    ]:  # fmt: skip
        assert other.post(url, data).status_code == 404
    assert names(mine) == ["Meva"]
    assert "hem tret la drecera" in said(mine.post(REMOVE, {"id": pk}))
    assert names(mine) == []


def test_only_by_post_with_csrf_and_an_administration_session(
    client, admin, login_as, personal_account
):
    data = {"name": "Socis", "url": ROSTER, "id": "1"}
    member = login_as(personal_account, AREA_PERSONAL)
    inside = admin_client(admin)
    for url in (ADD, REMOVE, ORDER):
        assert client.post(url, data).status_code == 302  # sense sessió, a l'entrada
        assert member.post(url, data).status_code in (302, 401)
        assert inside.get(url).status_code == 405
    inside.handler.enforce_csrf_checks = True
    for url in (ADD, REMOVE, ORDER):
        assert inside.post(url, data).status_code == 403
    assert not Shortcut.objects.exists()


def test_it_goes_back_only_to_an_internal_page(admin):
    client = admin_client(admin)
    assert add(client, next=f"{ROSTER}?estat=active")["Location"] == f"{ROSTER}?estat=active"
    for outside in ("https://example.org/", "//example.org/", "javascript:alert(1)", ""):
        assert add(client, next=outside)["Location"] == HOME


# --- El màxim (VC-92), la migració i la RGPD ------------------------------------------------------


def test_the_maximum_is_a_setting(admin):
    client = admin_client(admin)
    business_settings.change(shortcuts.MAX, 4, admin)
    for _ in range(4):
        add(client)
    assert "Ja en tens 4, el màxim" in said(add(client))
    context = client.get(HOME).context
    assert context["shortcut_count"] == context["shortcuts_max"] == 4


class TestTwoAtOnce(CommittedDataTestCase):
    def test_two_requests_at_once_do_not_pass_the_maximum(self):
        person = Person.objects.create(first_name="Dreceres", origin="in_person")
        account = Account.objects.create_admin(person, "dreceres.prova")
        AccountRole.objects.create(admin_account=account, role=Role.objects.get(code="treasurer"))
        clients = [admin_client(account) for _ in range(2)]
        for n in range(23):
            shortcuts.add(account, name=f"D{n}", url=ROSTER, icon="list")
        read = business_settings.get

        def slow(key, *args, **kwargs):  # eixampla la finestra entre comptar i desar
            value = read(key, *args, **kwargs)
            time.sleep(0.5 if key == shortcuts.MAX else 0)
            return value

        with mock.patch.object(business_settings, "get", slow):
            results = run_together([lambda c=c: said(add(c, MOVEMENTS)) for c in clients])

        assert Shortcut.objects.filter(account=account).count() == 24
        assert sum("hem desat" in text for text in results) == 1
        assert sum("Ja en tens 24" in text for text in results) == 1


def test_the_setting_and_its_permission():
    setting = Setting.objects.get(key=shortcuts.MAX)
    assert (setting.module, setting.initial_value, setting.min_value, setting.max_value) == (
        "members", 24, 4, 60,
    )  # fmt: skip
    perm = CATALOG[f"settings.edit.{shortcuts.MAX}"]
    assert perm.ref == "AJ01-23" and perm.initial == {R.ADMINISTRATOR: "all"}


class TestMigration(CommittedDataTestCase):
    def state(self):
        note = importlib.import_module("apps.accounts.migrations.0017_shortcuts").NOTE
        return (
            Shortcut._meta.db_table in connection.introspection.table_names(),
            Setting.objects.filter(key=shortcuts.MAX).count(),
            RolePermission.objects.filter(permission_code=f"settings.edit.{shortcuts.MAX}").count(),
            PermissionMatrixVersion.objects.filter(note=note).count(),
        )

    def test_there_and_back(self):
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(leaves))
        assert self.state() == (True, 1, 1, 1)
        MigrationExecutor(connection).migrate([("accounts", "0016_passkeys")])
        assert self.state() == (False, 0, 0, 0)
        MigrationExecutor(connection).migrate(leaves)
        assert self.state() == (True, 1, 1, 1)


def test_the_copy_of_the_data_has_them_and_anonymising_removes_them(make_admin, admin):  # noqa: F811
    person = make_admin(R.TREASURER).person
    account = person.accounts.get(kind="admin")
    add(admin_client(account), f"{MOVEMENTS}?account=1", "Els meus moviments")
    add(admin_client(admin))
    [exported] = [
        a for a in privacy.export(person) if a["identificador_d_entrada"] == account.login
    ]
    assert exported["dreceres"] == [
        {"nom": "Els meus moviments", "adreca": f"{MOVEMENTS}?account=1"}
    ]
    Person.objects.filter(pk=person.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0777"
    )
    person.refresh_from_db()
    privacy.anonymise(person, by=admin)
    assert list(Shortcut.objects.values_list("account", flat=True)) == [admin.pk]


def test_the_screen_where_it_goes_back_says_the_result(admin, member):
    """«Fes-ne una drecera» torna a la mateixa pantalla: ha de dir què ha passat, una sola vegada."""
    client, silent = admin_client(admin), []
    screens = [entry.url for entry in client.get(HOME).context["admin_nav"].entries]
    for url in [*screens, reverse("administration:member_detail", args=[member.pk])]:
        add(client, url, name="", next=url)
        if client.get(url).content.decode().count("Posa un nom a la drecera") != 1:
            silent.append(url)
    assert silent == []
