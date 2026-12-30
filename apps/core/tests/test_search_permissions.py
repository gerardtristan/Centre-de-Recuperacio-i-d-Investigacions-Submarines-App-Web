"""ENC-153 (RN-M01-110; decisions 134 i 140): la prova que mana. Cada font de la cerca global, amb
un compte sense permís: no en treu res i ni tan sols se li pregunta. Una font nova sense cas aquí
fa fallar la prova. A part: qui hi entra, el límit, les obertes fa poc i que el text no queda
enlloc. Només dades inventades."""

import importlib
import logging
from dataclasses import replace
from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from django.apps import apps as django_apps
from django.contrib.sessions.models import Session
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import EmailLinkRequest
from apps.accounts.security import AREA_PERSONAL
from apps.activities.models import Activity, Enrolment, Place
from apps.activities.tests.helpers import outing_data
from apps.core import business_settings, charges, page_titles, permissions, search
from apps.core.models import (
    AuditEntry,
    Department,
    PermissionMatrixVersion,
    Person,
    Role,
    RolePermission,
    Setting,
)
from apps.core.tests.test_guest_links import admin_client
from apps.equipment.models import DiveCentre, EquipmentItem, EquipmentType
from apps.licences.models import Licence, LicenceType
from apps.members.models import Member, MembershipType
from apps.payments.tests.test_payments_list import SYSTEM, fee, in_progress
from apps.treasury.models import CostCentre, Movement, TreasuryAccount
from apps.website.models import FaqEntry, FaqTopic, Page

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:search")
UNIQUE_TEXT = "Zirconi Inventat"  # un text que no és enlloc més

# Un cas per font registrada: el text que hi troba alguna cosa (a `world`) i els seus permisos.
CASES = {
    "screens": ("moviments", "treasury.view"),
    "settings": ("cerques per minut", "settings.section.core"),
    "members": ("inventada", "members.list"),
    "non_members": ("inventat", "members.non_members.view"),
    "activities": ("medes", "activities.manage"),
    "participants": ("inventat", "activities.participants.view"),
    "payments": ("quota inventada", "payments.view"),  # B6, sense P4 (P-1376 B)
    "charges": ("carrec inventat", "payments.view", "members.list"),  # el de la fitxa (P-1353)
    "movements": ("arqueig", "treasury.view"),
    "licences": ("aina", "licences.list"),  # LC4, sense P4 (P-1377 B)
    "equipment_items": ("prova-7", "equipment.inventory.manage"),
    "equipment_types": ("neopre", "equipment.centres.manage"),
    "dive_centres": ("centre inventat", "equipment.centres.manage"),
    "places": ("medes", "activities.places.view"),
    "website_pages": ("pagina inventada", "website.pages"),
    "website_help": ("pregunta inventada", "website.help"),
}


def give(role, *codes):
    """Un rol amb només aquests permisos."""
    RolePermission.objects.filter(role__code=role).delete()
    for code in codes:
        RolePermission.objects.create(
            role=Role.objects.get(code=role), permission_code=code, scope="all"
        )


@pytest.fixture
def member(make_person):
    return Member.objects.create(
        person=make_person(
            "Aina", "Inventada", contact_email="aina.correu@example.org", phone="+34600111222",
            id_document_type="passport", id_document_number="PROVA0042",
        ),
        type=MembershipType.objects.get(code="full"),
        member_number=42,
        joined_on=date(2026, 1, 10),
        status=Member.Status.ACTIVE,
    )  # fmt: skip


@pytest.fixture
def world(member, make_person):
    """El que troben els casos: una sòcia, un no soci inscrit a una sortida, diners, una
    llicència, material i la web."""
    guest = make_person(
        "Pol", "Inventat", contact_email="pol.correu@example.org", phone="+34600333444",
        landline="93 555 66 77", id_document_type="passport", id_document_number="PROVA0099",
    )  # fmt: skip
    outing = Activity.objects.create(
        **outing_data(Place.objects.create(name="Illes Medes"), title="Nocturna", status="open")
    )
    enrolment = Enrolment.objects.create(
        activity=outing, person=guest, status="confirmed", channel="account",
        price_kind="member", price_cents=4500, created_at=timezone.now(),
    )  # fmt: skip
    attempt = in_progress(fee(member.person, "Quota inventada", 123450))
    charge = charges.create_charge(
        member.person, kind="licence", amount_cents=6789, concept="Càrrec inventat",
        origin="licences", by=SYSTEM, department=Department.objects.get(name="General"),
    )  # fmt: skip
    centre = CostCentre.objects.get(name="Ajustos de caixa")
    movement = Movement.objects.create(
        account=TreasuryAccount.objects.get(name="Caixa"), direction="out", amount_cents=4321,
        value_date=date(2026, 11, 13), kind=Movement.Kind.CASH_ADJUSTMENT,
        concept="Ajust d'arqueig", department=centre.department, cost_centre=centre,
        reason="Prova",
    )  # fmt: skip
    kind = LicenceType.objects.create(
        name="Anual inventada", category="amateur", validity_rule="calendar_year"
    )
    licence = Licence.objects.create(
        person=member.person, licence_type=kind, validity_rule=kind.validity_rule, origin="club",
        status="active", federation_number="FED-9001", starts_on=date(2026, 1, 1),
        expires_on=date(2026, 12, 31), price_kind="member", price_cents=9000,
    )  # fmt: skip
    item = EquipmentItem.objects.create(
        code="PROVA-7", type=EquipmentType.objects.get(name="Neoprè")
    )
    dive_centre = DiveCentre.objects.create(name="Centre Inventat")
    page = Page.objects.create(title="Pàgina inventada", slug="pagina-inventada")
    question = FaqEntry.objects.create(
        topic=FaqTopic.objects.create(name="Tema inventat"), question="Pregunta inventada?",
        answer="Resposta.",
    )  # fmt: skip
    return SimpleNamespace(
        member=member, guest=guest, outing=outing, enrolment=enrolment, attempt=attempt,
        charge=charge, movement=movement, licence=licence, item=item, dive_centre=dive_centre,
        page=page, question=question,
    )  # fmt: skip


@pytest.fixture
def spy(monkeypatch):
    """Quines fonts s'han consultat."""
    asked = []
    for key, source in list(search._SOURCES.items()):

        def find(*args, source=source):
            asked.append(source.key)
            return source.find(*args)

        monkeypatch.setitem(search._SOURCES, key, replace(source, find=find))
    return asked


def results(client, text):
    response = client.post(URL, {"q": text})
    assert response.status_code == 200
    return [result for group in response.context["groups"] for result in group["results"]]


def group_of(client, key, text):
    label = search._SOURCES[key].label
    groups = client.post(URL, {"q": text}).context["groups"]
    return next((group for group in groups if group["label"] == label), None)


# --- Cada font, amb permís i sense ----------------------------------------------------------------


def test_every_source_has_its_case():
    assert set(CASES) == {source.key for source in search.sources()}


@pytest.mark.parametrize("key", CASES)
def test_a_source_only_answers_with_its_permission(key, make_admin, world, spy):
    text, *codes = CASES[key]
    account = make_admin(R.SHOP_MANAGER)
    client = admin_client(account)

    give(R.SHOP_MANAGER)  # cap permís: cap resultat i cap font consultada
    assert results(client, text) == [] and spy == []

    give(R.SHOP_MANAGER, *codes)
    assert group_of(client, key, text)["results"] and key in spy

    spy.clear()
    give(R.SHOP_MANAGER)
    assert results(client, text) == [] and spy == []


@pytest.mark.parametrize("key", CASES)
def test_an_account_without_any_role_gets_nothing(key, make_admin, world, spy):
    assert results(admin_client(make_admin()), CASES[key][0]) == [] and spy == []


def test_without_p4_no_payer_is_shown_nor_searched(make_admin, world):
    """ENC-181, criteri 1: qui paga, només amb P4. Amb tot el que toca els diners i sense P4, cap
    resultat no el porta, i el nom no hi troba res."""
    client = admin_client(make_admin(R.SHOP_MANAGER))
    money = ("payments.view", "treasury.view", "treasury.export", "members.fees.view")
    give(R.SHOP_MANAGER, *money)
    for text in ("quota inventada", "1234,50", "carrec inventat", "arqueig"):
        for result in results(client, text):
            assert "Aina" not in f"{result.title} {result.detail}", text
    assert results(client, "aina") == results(client, "aina quota") == []
    give(R.SHOP_MANAGER, *money, "members.list")
    assert group_of(client, "payments", "aina") and group_of(client, "charges", "aina")


def test_a_source_must_say_which_permission_it_needs():
    for needs in ((), ((),)):
        with pytest.raises(ImproperlyConfigured):
            search.register(replace(search._SOURCES["settings"], needs=needs))


def test_only_the_screens_of_the_menu_and_the_sections_of_the_account(make_admin):
    give(R.SHOP_MANAGER, "treasury.view", "settings.section.core")
    client = admin_client(make_admin(R.SHOP_MANAGER))
    assert not [r for r in results(client, "llistat de socis")]
    assert not [r for r in results(client, "recordatoris de quota")]  # de l'apartat «Socis»
    assert results(admin_client(make_admin(R.ADMINISTRATOR)), "recordatoris de quota")


def test_a_screen_behind_a_switch_only_shows_when_it_is_on(make_admin):
    admin = make_admin(R.ADMINISTRATOR)
    client = admin_client(admin)
    assert not business_settings.get("website.newsletter_enabled")
    assert reverse("administration:website_newsletters") not in [
        r.url for r in results(client, "butlletí")
    ]


# --- Qui hi entra i com ---------------------------------------------------------------------------


def test_only_by_post_with_csrf_and_an_administration_session(
    client, make_admin, login_as, personal_account
):
    assert client.post(URL, {"q": "moviments"}).status_code == 302  # sense sessió, a l'entrada
    member = login_as(personal_account, AREA_PERSONAL).post(URL, {"q": "moviments"})
    assert member.status_code in (302, 401) and b"Moviments" not in member.content
    admin = admin_client(make_admin(R.ADMINISTRATOR))
    assert admin.get(URL, {"q": "moviments"}).status_code == 405
    assert "no-store" in admin.post(URL, {"q": "moviments"})["Cache-Control"]
    admin.handler.enforce_csrf_checks = True
    assert admin.post(URL, {"q": "moviments"}).status_code == 403


def test_a_short_text_does_not_search_and_a_long_one_is_cut(make_admin, spy):
    client = admin_client(make_admin(R.ADMINISTRATOR))
    for text in ("", " ", "m", " m "):
        response = client.post(URL, {"q": text})
        assert response.context["groups"] == [] and not response.context["searched"]
    assert spy == []
    response = client.post(URL, {"q": "\x00" + "moviments" + " " * 91 + "zzz"})
    assert response.context["searched"] and response.context["groups"]  # «zzz» passa dels 100
    assert client.post(URL, {"q": ", ,"}).context["groups"] == []


def test_accents_capitals_and_order_do_not_matter(make_admin):
    client = admin_client(make_admin(R.ADMINISTRATOR))
    titles = [r.title for r in results(client, "SOCIS llistat")]
    assert titles == ["Llistat de socis"]
    assert "Homologacions" in [r.title for r in results(client, "homologàcions")]


def test_the_name_goes_first_and_the_number_of_results_is_a_setting(make_admin):
    admin = make_admin(R.ADMINISTRATOR)
    client = admin_client(admin)
    group = group_of(client, "settings", "textos dels correus")
    assert len(group["results"]) == 5  # VC-90
    assert group["more"]["url"] == reverse("administration:settings")
    business_settings.change("core.search_results_per_group", 3, admin)
    assert len(group_of(client, "settings", "textos dels correus")["results"]) == 3
    screens = group_of(client, "screens", "despeses")
    assert "more" not in screens and screens["results"][0].title.startswith("Despes")


# --- El límit (VC-89) i la migració dels dos ajustos ----------------------------------------------


def test_the_limit_counts_by_account_and_keeps_no_text(make_admin):
    admin, other = make_admin(R.ADMINISTRATOR), make_admin(R.ADMINISTRATOR)
    business_settings.change("core.search_per_minute", 5, admin)
    client = admin_client(admin)
    assert [client.post(URL, {"q": UNIQUE_TEXT}).status_code for _ in range(6)] == [200] * 5 + [429]
    refused = client.post(URL, {"q": UNIQUE_TEXT})
    assert "Massa cerques seguides" in refused.content.decode()
    assert UNIQUE_TEXT not in refused.content.decode()
    assert admin_client(other).post(URL, {"q": UNIQUE_TEXT}).status_code == 200
    rows = EmailLinkRequest.objects.filter(purpose="search")
    assert rows.count() == 6 and not rows.exclude(ip_address=None).exists()  # els refusats, no
    rows.update(created_at=rows.first().created_at - timedelta(minutes=1))
    assert client.post(URL, {"q": UNIQUE_TEXT}).status_code == 200


def test_the_two_settings_are_for_the_administrator_and_the_migration_can_be_undone(make_admin):
    migration = importlib.import_module("apps.core.migrations.0148_global_search_settings")
    admin, board = make_admin(R.ADMINISTRATOR), make_admin(R.BOARD)
    for key, (initial, low, high) in migration.SETTINGS.items():
        setting = Setting.objects.get(key=key)
        assert business_settings.get(key) == initial
        assert business_settings.can_edit(admin, setting)
        assert not business_settings.can_edit(board, setting)
        for wrong in (low - 1, high + 1):
            with pytest.raises(ValidationError):
                business_settings.change(key, wrong, admin)

    def state():
        return (
            Setting.objects.filter(key__in=migration.SETTINGS).count(),
            RolePermission.objects.filter(permission_code__in=migration.CODES).count(),
            PermissionMatrixVersion.objects.filter(note=migration.NOTE).count(),
        )

    assert state() == (2, 2, 1)
    migration.unload(django_apps, None)
    assert state() == (0, 0, 0)
    migration.load(django_apps, None)
    assert state() == (2, 2, 1)


# --- Obertes fa poc: només els títols que el compte pot veure ara ---------------------------------


def recent(client, *paths):
    response = client.post(URL, {"q": "", "recent": paths})
    assert not response.context["searched"]
    return [(r.title, r.url) for g in response.context["groups"] for r in g["results"]]


def test_recent_pages_get_their_title_with_the_permission_of_now(make_admin, member):
    ficha = reverse("administration:member_detail", args=[member.pk])
    roster = reverse("administration:members_list")
    give(R.SHOP_MANAGER, "members.list")
    client = admin_client(make_admin(R.SHOP_MANAGER))
    assert recent(client, ficha, roster) == [
        ("Soci 0042 · Aina Inventada", ficha),
        ("Llistat de socis", roster),
    ]
    give(R.SHOP_MANAGER, "treasury.view")  # ja no la pot obrir: desapareix sense dir-ho
    assert recent(client, ficha, roster) == []


def test_an_anonymised_member_is_only_the_reference(make_admin, member):
    Person.objects.filter(pk=member.person_id).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0777"
    )
    client = admin_client(make_admin(R.ADMINISTRATOR))
    url = reverse("administration:member_detail", args=[member.pk])
    assert recent(client, url) == [("A-0777", url)]


def test_only_paths_of_the_administration_and_ten_at_most(make_admin, member):
    client = admin_client(make_admin(R.ADMINISTRATOR))
    roster = reverse("administration:members_list")
    outside = [
        f"//example.org{roster}", f"https://example.org{roster}", f"http://testserver{roster}",
        f"/\\example.org{roster}", "javascript:alert(1)", "", "x", f"{roster}?q=anna",
        f"{roster}#x", reverse("members:card"), reverse("administration:logout"),
        reverse("administration:member_detail", args=[10**30]),
    ]  # fmt: skip
    for path in outside:
        assert recent(client, path) == [], path
    assert len(recent(client, *[roster] * 15)) == 10


def test_a_page_with_an_id_asks_its_permission_before_its_title(make_admin, monkeypatch):
    asked = []
    route = "administration:member_detail"
    needs, _title, icon = page_titles._PAGES[route]
    monkeypatch.setitem(
        page_titles._PAGES, route, (needs, lambda *args, **kwargs: asked.append(args), icon)
    )
    recent(admin_client(make_admin()), reverse(route, args=[1]))
    assert asked == []


# --- El text no queda enlloc ----------------------------------------------------------------------


@pytest.fixture
def every_log(monkeypatch):
    """Tot el que escriu qualsevol `logging`, encara que no arribi a l'arrel."""
    lines = []
    monkeypatch.setattr(
        logging.Logger,
        "handle",
        lambda self, record: lines.append(logging.Formatter().format(record)),
    )
    return lines


def test_the_text_is_in_no_log_no_audit_no_session_no_table(make_admin, every_log, settings):
    client = admin_client(make_admin(R.ADMINISTRATOR))
    entries = AuditEntry.objects.count()
    settings.DEBUG = False
    with CaptureQueriesContext(connection) as queries:
        response = client.post(URL, {"q": UNIQUE_TEXT})
        client.get(URL)  # 405, que Django escriu al registre
    assert response.status_code == 200 and UNIQUE_TEXT not in str(response.headers)
    assert "zirconi" not in " ".join(every_log).casefold()
    # Al PostgreSQL hi arriba per llegir, i prou: cap consulta que escrigui no el porta. Que el
    # PostgreSQL no l'apunti al seu registre ho prova `test_servidor_proves_portatil`.
    asked = [q["sql"].lstrip() for q in queries if "zirconi" in q["sql"].casefold()]
    assert asked and all(sql.startswith("SELECT") for sql in asked)
    assert AuditEntry.objects.count() == entries
    assert not any("irconi" in str(s.get_decoded()) for s in Session.objects.all())


def test_a_failing_source_says_which_one_and_never_the_text(make_admin, every_log, monkeypatch):
    """Un error de la base de dades cita la consulta: el text no pot arribar als registres ni al
    seguiment d'errors."""

    def find(account, granted, words, limit):
        raise ValueError(f"LINE 1: … LIKE '%{words}%'")

    broken = replace(search._SOURCES["screens"], find=find)
    monkeypatch.setitem(search._SOURCES, "screens", broken)
    client = admin_client(make_admin(R.ADMINISTRATOR))
    client.raise_request_exception = False
    response = client.post(URL, {"q": UNIQUE_TEXT})
    assert response.status_code == 500
    log = "\n".join(every_log)
    assert "screens" in log and "ValueError" in log and "test_search_permissions.py" in log
    assert "irconi" not in log and "irconi" not in response.content.decode()


def test_the_error_tracker_gets_no_text(make_admin):
    """Com ho llegeix l'SDK: la cadena d'excepcions s'atura a `SearchError`."""
    from sentry_sdk.utils import event_from_exception

    def find(account, granted, words, limit):
        raise ValueError(f"LIKE '%{words}%'")

    admin = make_admin(R.ADMINISTRATOR)
    source = replace(search._SOURCES["screens"], find=find)
    with pytest.raises(search.SearchError) as caught:
        search._ask(source, admin, permissions.effective_permissions(admin), ["zirconi"], 5)
    options = {
        "include_local_variables": False,  # com a producció
        "include_source_context": False,  # aquí, el codi de la prova porta el text
        "max_value_length": 1024,
        "custom_repr": None,
    }
    event, _hint = event_from_exception(caught.value, client_options=options)
    assert len(event["exception"]["values"]) == 1 and "zirconi" not in str(event)
