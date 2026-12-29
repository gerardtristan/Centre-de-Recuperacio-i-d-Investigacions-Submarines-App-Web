"""Consulta del registre d'activitat (T-M01-07b; HU-14, CA-14.3, checklist C8).

M6 hi veu totes les entrades; P20, només les accions «members.*»; sense permís, «no trobat».
Només dades inventades.
"""

import re
import time
from datetime import datetime, timedelta

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.core import business_settings
from apps.core.models import AccountRole, AuditEntry, Person, Role, RolePermission
from apps.core.tests.conftest import (
    main_of,
    make_admin,  # noqa: F401 (fixture)
)

URL = reverse("administration:audit_log")
TZ = timezone.get_default_timezone()


def at(day, hour=10):
    return datetime(2026, 11, day, hour, 0, tzinfo=TZ)


def client_for(account, area=AREA_ADMIN):
    client = Client()
    client.force_login(account)
    session = client.session
    session[AREA_SESSION_KEY] = area
    session[AUTH_AT_SESSION_KEY] = time.time()
    session.save()
    return client


def entry(action, *, account, when, target=("", ""), field="", old=None, new=None, ip=None):
    """Entrada amb la data fixada (les proves de dates la necessiten). Fora de les proves,
    sempre amb `audit.record`."""
    return AuditEntry.objects.create(
        created_at=when,
        actor_kind="account",
        actor_account=account,
        actor_person_id=account.person_id,
        action=action,
        target_type=target[0],
        target_id=target[1],
        field=field,
        old_value=old,
        new_value=new,
        ip_address=ip,
    )


def _with_role(account, code):
    AccountRole.objects.create(admin_account=account, role=Role.objects.get(code=code))
    return account


def ask(client, params):
    """El text buscat va per POST (ENC-121); els filtres, també a l'adreça."""
    return client.post(URL, params) if "q" in params else client.get(URL, params)


def actions_in(response):
    return [row["entry"].action for row in response.context["rows"]]


def _person(first, last):
    return Person.objects.create(first_name=first, last_name=last, origin="in_person")


@pytest.fixture
def people(make_admin):  # noqa: F811
    """Comptes i persones diferents: M6 (administrador), P20 (Junta amb P20 i res més, com
    ho deixaria l'editor de permisos) i sense permís (instructor)."""
    board = Role.objects.get(code="board")
    RolePermission.objects.create(role=board, permission_code="members.audit.view", scope="all")
    return {
        "m6": make_admin("administrator", username="marta.m6", person=_person("Marta", "Sala")),
        "p20": make_admin("board", username="pau.p20", person=_person("Pau", "Roca")),
        "none": make_admin("instructor", username="nil.sense", person=_person("Nil", "Mas")),
    }


@pytest.fixture
def log(people):
    m6, p20 = people["m6"], people["p20"]
    return {
        "login": entry(
            "auth.login_succeeded",
            account=m6,
            when=at(1),
            ip="192.0.2.10",
            target=("accounts.account", str(m6.pk)),
        ),
        "status": entry(
            "members.status_changed",
            account=m6,
            when=at(2),
            target=("members.member", "7"),
            field="status",
            old="active",
            new="left",
            ip="192.0.2.11",
        ),
        "type": entry(
            "members.type_changed",
            account=p20,
            when=at(3),
            target=("members.member", "8"),
            field="type",
            old="general",
            new="youth",
        ),
        "address": entry(
            "members.profile_changed",
            account=m6,
            when=at(4),
            target=("members.member", "7"),
            field="address",
            old="Carrer Inventat 1",
            new="Carrer Inventat 2",
        ),
        "role": entry(
            "roles.assigned",
            account=m6,
            when=at(5),
            target=("accounts.account", str(p20.pk)),
            field="role",
            new="board",
        ),
    }


# --- Accés per cel·la (M6, P20, sense permís) -------------------------------------------


def test_m6_sees_every_entry_newest_first(people, log):
    response = client_for(people["m6"]).get(URL)
    assert response.status_code == 200
    assert actions_in(response) == [
        "roles.assigned",
        "members.profile_changed",
        "members.type_changed",
        "members.status_changed",
        "auth.login_succeeded",
    ]


def test_p20_sees_only_member_entries(people, log):
    response = client_for(people["p20"]).get(URL)
    assert response.status_code == 200
    assert actions_in(response) == [
        "members.profile_changed",
        "members.type_changed",
        "members.status_changed",
    ]
    content = response.content.decode()
    assert "auth.login_succeeded" not in content
    assert "roles.assigned" not in content


def test_without_permission_is_not_found(people, log):
    assert client_for(people["none"]).get(URL).status_code == 404


def test_admin_account_without_roles_is_not_found(make_admin, log):  # noqa: F811
    assert client_for(make_admin(username="sense.rols")).get(URL).status_code == 404


def test_personal_session_and_anonymous_never_see_the_log(personal_account, log):
    for client in (client_for(personal_account, AREA_PERSONAL), Client()):
        response = client.get(URL)
        assert response.status_code in {302, 404}
        assert b"members.status_changed" not in response.content


def test_removing_p20_from_the_role_closes_the_screen(people, log):
    RolePermission.objects.filter(role__code="board", permission_code="members.audit.view").delete()
    assert client_for(people["p20"]).get(URL).status_code == 404


def test_admin_home_link_only_with_permission(people):
    home = reverse("administration:home")
    assert URL in client_for(people["m6"]).get(home).content.decode()
    assert URL in client_for(people["p20"]).get(home).content.decode()
    assert URL not in client_for(people["none"]).get(home).content.decode()


# --- P20 també amb filtres i paràmetres manipulats ----------------------------------------


@pytest.mark.parametrize(
    "params",
    [
        {"action": "auth.login_succeeded"},
        {"action": "roles.assigned"},
        {"target_type": "accounts.account"},
        {"q": "marta.m6"},
        {"des_de": "2026-11-01", "fins_a": "2026-11-01"},
        {"des_de": "2026-11-05"},
        {"pagina": "999"},
        {"pagina": "-1"},
        {"pagina": "res"},
        {"abast": "all", "permis": "core.audit.view", "show_ip": "1"},
        {"action": "members.x' OR '1'='1"},
    ],
)
def test_p20_never_sees_other_entries_whatever_the_query(people, log, params):
    response = ask(client_for(people["p20"]), params)
    assert response.status_code == 200
    assert all(a.startswith("members.") for a in actions_in(response))
    # El text pot repetir el valor manipulat a l'error del filtre; les dades, mai.
    content = response.content.decode()
    assert "192.0.2." not in content
    assert f"accounts.account {people['p20'].pk}" not in content


def test_p20_filter_choices_only_offer_member_values(people, log):
    form = client_for(people["p20"]).get(URL).context["listing"].form
    actions = [value for value, _ in form.fields["action"].choices if value]
    # Per ordre del nom que es llegeix («Estat…», la que no en té i «Tipus…»), no de la clau.
    assert actions == ["members.status_changed", "members.profile_changed", "members.type_changed"]
    assert [v for v, _ in form.fields["target_type"].choices if v] == ["members.member"]


def test_manipulated_choice_is_an_error_and_does_not_filter(people, log):
    response = client_for(people["p20"]).get(URL, {"action": "auth.login_succeeded"})
    assert "action" in response.context["listing"].form.errors
    assert len(actions_in(response)) == 3


# --- Privacitat: IP i camps amb permís de camp --------------------------------------------


def test_ip_only_for_m6(people, log):
    assert "192.0.2.11" in client_for(people["m6"]).get(URL).content.decode()
    p20_page = client_for(people["p20"]).get(URL).content.decode()
    assert "192.0.2.11" not in p20_page
    assert "Adreça IP" not in p20_page


def test_field_permission_values_hidden_without_c2(people, log):
    p20_page = client_for(people["p20"]).get(URL).content.decode()
    assert "Carrer Inventat" not in p20_page
    assert "ocult" in p20_page
    assert "youth" in p20_page  # els camps sense permís de camp es veuen
    m6_page = client_for(people["m6"]).get(URL).content.decode()
    assert "Carrer Inventat 1" in m6_page
    assert "Carrer Inventat 2" in m6_page


@pytest.mark.parametrize(
    ("target", "field", "old", "new", "expected"),
    [
        ("grants.grantapplication", "status", "in_preparation", "submitted", "Presentada"),
        ("accounts.account", "status", "pending", "active", "Actiu"),
        ("accounts.account", "role", None, "courses_manager", "Responsable de cursos i sortides"),
        ("core.person", "consent:images", "granted", "withdrawn", "Retirat"),
        ("licences.licence", "refund", "proposed", "rejected", "Rebutjada"),
        ("website.page", "publish", "pending", "cancelled", "Anul·lada"),
        ("", "permission", "read", "own_sessions", "Les seves sessions"),
        ("core.setting", "dashboard.default_period", "year", "month", "Aquest mes"),
        # Sense noms al model, el valor surt tal com es va desar.
        ("core.person", "first_name", "Prova", "submitted", "submitted"),
        ("core.no_existeix", "status", "a", "submitted", "submitted"),
        ("core.person", "status", "a", "submitted", "submitted"),
        ("accounts.account", "role_assignments", "a", "submitted", "submitted"),
    ],
)
def test_values_with_a_name_are_shown_with_it(people, target, field, old, new, expected):
    """ENC-038: el registre guarda el codi; la pantalla ensenya el nom."""
    found = entry(
        "prova.canvi", account=people["m6"], when=at(6), target=(target, "1" if target else ""),
        field=field, old=old, new=new,
    )  # fmt: skip
    response = client_for(people["m6"]).get(URL, {"action": "prova.canvi"})
    (row,) = response.context["rows"]
    assert row["new"] == expected and f">{expected}<" in response.content.decode()
    found.refresh_from_db()
    assert found.new_value == new  # el que es desa no canvia


@pytest.mark.parametrize(
    ("target", "field", "expected"),
    [
        ("members.member", "status", "Estat"),
        ("members.membershiptype", "annual_fee_cents", "Quota anual"),
        ("core.charge", "amount_cents", "Import"),
        ("core.setting", "members.instalments.total_cents", None),  # el nom de l'ajust, a sota
        ("core.person", "consent:images", "Consentiment: Ús d'imatges (fotos i vídeos)"),
        ("accounts.account", "role", "Rol"),
        ("", "permission", "Permís"),
        ("activities.place", "price_member_cents", "Preu de soci"),
        # ENC-050: el camp hi és, però el model no li dona nom i Django hi posa «role» o «name».
        ("core.accountrole", "role", "Rol"),
        ("core.role", "name", "Nom"),
        ("activities.activity", "material_cost_cents", "Cost de material previst"),  # ja no hi és
        ("core.permissionmatrixversion", "number", "Número"),
        ("accounts.emaillinkrequest", "status", "Estat"),
        ("activities.session", "instructors", "Instructors"),  # el del codi ja és en català
        # Sense cap nom, el camp surt tal com es va desar.
        ("activities.activity", "Jaquet", "Jaquet"),
        ("core.no_existeix", "camp_antic", "camp_antic"),
        ("core.person", "consent:antic", "consent:antic"),
    ],
)
def test_the_field_is_shown_with_its_name(people, target, field, expected):
    """ENC-044: el registre guarda el nom intern del camp; la pantalla ensenya el que es llegeix."""
    if expected is None:
        expected = business_settings.setting_label(field)
        assert expected != field
    found = entry(
        "prova.camp", account=people["m6"], when=at(6), target=(target, "1" if target else ""),
        field=field, new="x",
    )  # fmt: skip
    response = client_for(people["m6"]).get(URL, {"action": "prova.camp"})
    (row,) = response.context["rows"]
    assert row["field"] == expected and f">{escape(expected)}<" in response.content.decode()
    found.refresh_from_db()
    assert found.field == field  # el que es desa no canvia


@pytest.mark.parametrize(
    ("target", "field", "stored", "expected"),
    [
        # Els ajustos, com a la seva pantalla.
        ("core.setting", "members.instalments.total_cents", 9600, "96,00\xa0€"),
        ("core.setting", "members.fee_reminder_offsets", [-15, 0, 30], "-15, 0, 30"),
        ("core.setting", "members.instalments.total_cents", "antic", "antic"),
        # Els imports d'un registre, també en euros.
        ("core.charge", "amount_cents", 123456, "1.234,56\xa0€"),
        ("core.charge", "amount_cents", True, "Sí"),
        # Llistes i dades juntes (l'ordre és el que desa PostgreSQL).
        ("activities.session", "instructors", [3, 5], "3, 5"),
        ("activities.session", "instructors", [], None),
        (
            "licences.licencetype",
            "",
            {"name": "Inventada", "category": "technical", "active": True},
            "Nom: Inventada; Actiu: Sí; Categoria: Tècnic",
        ),
        (
            "licences.licence",
            "",
            {"price_cents": 4500, "list_entry": None, "camp_antic": [1, 2]},
            "camp_antic: 1, 2; Entrada de la llista de tramitació: —; Preu: 45,00\xa0€",
        ),
        # Un número que no és cap import surt igual.
        ("activities.enrolment", "waitlist_position", 1234, 1234),
    ],
)
def test_lists_and_amounts_are_readable(people, target, field, stored, expected):
    """ENC-044: cap llista en JSON ni cap import en cèntims; el que es desa no canvia."""
    found = entry(
        "prova.valor", account=people["m6"], when=at(6), target=(target, "1"), field=field,
        old=stored, new=stored,
    )  # fmt: skip
    response = client_for(people["m6"]).get(URL, {"action": "prova.valor"})
    (row,) = response.context["rows"]
    assert (row["old"], row["new"]) == (expected, expected)
    found.refresh_from_db()
    assert (found.old_value, found.new_value) == (stored, stored)


# --- Filtres ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"des_de": "2026-11-04"}, ["roles.assigned", "members.profile_changed"]),
        ({"fins_a": "2026-11-02"}, ["members.status_changed", "auth.login_succeeded"]),
        ({"des_de": "2026-11-03", "fins_a": "2026-11-03"}, ["members.type_changed"]),
        ({"q": "PAU.P20"}, ["members.type_changed"]),
        ({"q": "ningu.existeix"}, []),
        ({"action": "members.status_changed"}, ["members.status_changed"]),
        ({"target_type": "accounts.account"}, ["roles.assigned", "auth.login_succeeded"]),
        (
            {"target_type": "members.member", "target_id": "7"},
            ["members.profile_changed", "members.status_changed"],
        ),
        (
            {
                "des_de": "2026-11-02",
                "fins_a": "2026-11-04",
                "q": "marta.m6",
                "action": "members.status_changed",
                "target_type": "members.member",
                "target_id": "7",
            },
            ["members.status_changed"],
        ),
    ],
)
def test_filters(people, log, params, expected):
    response = ask(client_for(people["m6"]), params)
    assert response.context["listing"].form.errors == {}
    assert actions_in(response) == expected


def test_date_range_backwards_is_an_error(people, log):
    params = {"des_de": "2026-11-05", "fins_a": "2026-11-01"}
    response = ask(client_for(people["m6"]), params)
    assert "fins_a" in response.context["listing"].form.errors


def test_pagination_keeps_filters_and_order(people):
    for n in range(51):
        entry(
            "members.status_changed",
            account=people["m6"],
            when=at(1, 0) + timedelta(minutes=n),
            target=("members.member", str(n)),
        )
    client = client_for(people["m6"])
    first = client.get(URL, {"action": "members.status_changed"})
    assert len(first.context["rows"]) == 50
    assert first.context["rows"][0]["entry"].target_id == "50"
    content = first.content.decode()
    assert 'value="members.status_changed" selected' in content
    assert 'name="pagina" value="2"' in content
    second = client.get(URL, {"action": "members.status_changed", "pagina": "2"})
    assert [r["entry"].target_id for r in second.context["rows"]] == ["0"]


# --- Només lectura (CA-14.3) --------------------------------------------------------------


@pytest.mark.parametrize("method", ["put", "patch", "delete"])
@pytest.mark.parametrize("who", ["m6", "p20"])
def test_no_write_methods(people, log, method, who):
    before = list(AuditEntry.objects.values_list("id", "action", "old_value", "new_value"))
    response = getattr(client_for(people[who]), method)(URL, {"id": log["status"].pk})
    assert response.status_code == 405
    after = list(AuditEntry.objects.values_list("id", "action", "old_value", "new_value"))
    assert after == before


def test_a_post_only_searches(people, log):
    before = list(AuditEntry.objects.order_by("pk").values())
    data = {"q": "estat", "id": log["status"].pk, "reason": "x", "old_value": "x"}
    assert client_for(people["m6"]).post(URL, data).status_code == 200
    assert list(AuditEntry.objects.order_by("pk").values()) == before


def test_screen_offers_no_way_to_modify_or_delete(people, log):
    content = main_of(client_for(people["m6"]).get(URL).content.decode())
    forms = re.findall(r"<form\b[^>]*>", content)
    assert len(forms) == 1  # només la barra, que busca i filtra aquest mateix llistat
    assert f'action="{URL}"' in forms[0] and f'hx-post="{URL}"' in forms[0]
    assert content.count("hx-post") == 1
    for marker in (
        "hx-put",
        "hx-patch",
        "hx-delete",
        "Esborra",
        "Edita",
        "Modifica",
        "Anul·la",
    ):
        assert marker not in content
    # Cap enllaç a una ruta per sota del registre: només el mateix llistat (filtres, pàgines).
    links = re.findall(r'href="([^"]+)"', content)
    assert all(href.split("?")[0] == URL for href in links if href.startswith(URL))


def test_no_route_below_the_log(people, log):
    client = client_for(people["m6"])
    for suffix in (f"{log['status'].pk}/", f"{log['status'].pk}/esborrar/", "esborrar/"):
        assert client.get(URL + suffix).status_code == 404


# --- Q-079 de la 072: canvis de perfil de la persona d'un soci --------------------------------


@pytest.mark.django_db
def test_p20_sees_profile_changes_of_members_only(people):
    from datetime import date

    from apps.members.models import Member, MembershipType

    member_person = _person("Joana", "Soci")
    Member.objects.create(
        person=member_person,
        member_number=501,
        type=MembershipType.objects.get(code="supporter"),
        joined_on=date(2020, 1, 1),
    )
    other_person = _person("Biel", "Nosoci")
    for action, who in (
        ("persons.profile_updated", member_person),
        ("persons.updated", member_person),
        ("persons.profile_updated", other_person),
    ):
        entry(
            action,
            account=people["m6"],
            when=at(5),
            target=("core.person", str(who.pk)),
            field="phone",
            old="600000001",
            new="600000002",
        )
    response = client_for(people["p20"]).get(reverse("administration:audit_log"))
    targets = {r["entry"].target_id for r in response.context["rows"]}
    assert actions_in(response).count("persons.profile_updated") == 1
    assert "persons.updated" in actions_in(response)
    assert str(other_person.pk) not in targets


# --- AJ11 (ENC-032 c): el registre dels ajuts ---------------------------------------------------


@pytest.fixture
def grants_log(people, log, make_admin):  # noqa: F811
    m6 = people["m6"]
    entry(
        "grants.application_transitioned",
        account=m6,
        when=at(6),
        target=("grants.grantapplication", "7"),
        field="status",
        old="draft",
        new="submitted",
        ip="192.0.2.12",
    )
    entry("grantsx.altre_modul", account=m6, when=at(6), target=("grants.grantcall", "7"))
    entry("settings.changed", account=m6, when=at(6), target=("core.setting", "grants.alert_days"))
    entry("files.opened", account=m6, when=at(6), target=("core.privatefile", "7"))
    return make_admin("treasurer", username="ona.aj11", person=_person("Ona", "Vila"))


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"action": "auth.login_succeeded"},
        {"action": "members.status_changed"},
        {"action": "grantsx.altre_modul"},
        {"target_type": "core.setting"},
        {"target_type": "members.member", "target_id": "7"},
        {"target_id": "7"},
        {"q": "marta.m6"},
        {"des_de": "2026-11-01", "fins_a": "2026-11-30"},
        {"pagina": "999"},
        {"abast": "all", "permis": "core.audit.view", "show_ip": "1"},
    ],
)
def test_aj11_sees_only_grants_entries_whatever_the_query(grants_log, params):
    response = ask(client_for(grants_log), params)
    assert response.status_code == 200
    assert actions_in(response) == ["grants.application_transitioned"]
    content = response.content.decode()
    assert "192.0.2." not in content and "Adreça IP" not in content
    assert "Només hi surten les entrades dels ajuts." in content
    form = response.context["listing"].form
    assert [v for v, _ in form.fields["action"].choices if v] == ["grants.application_transitioned"]
    assert [v for v, _ in form.fields["target_type"].choices if v] == ["grants.grantapplication"]


def test_aj11_other_accounts_of_the_log_are_not_revealed(grants_log):
    page = ask(client_for(grants_log), {"q": "pau.p20"})
    assert actions_in(page) == []  # en Pau té entrades, però cap d'ajuts


def test_p20_and_aj11_together_see_both_and_nothing_else(people, grants_log):
    both = client_for(_with_role(people["p20"], "treasurer"))
    seen = set(actions_in(both.get(URL)))
    assert {a.split(".")[0] for a in seen} == {"members", "grants"}
    assert "Adreça IP" not in both.get(URL).content.decode()


def test_without_aj11_the_treasurer_has_no_log(grants_log):
    RolePermission.objects.filter(permission_code="grants.audit.view").delete()
    assert client_for(grants_log).get(URL).status_code == 404
    grants = client_for(grants_log).get(reverse("administration:grants")).content.decode()
    assert URL not in grants


def test_the_grants_page_links_to_the_log_with_aj11(grants_log):
    html = main_of(client_for(grants_log).get(reverse("administration:grants")).content.decode())
    assert URL in html
