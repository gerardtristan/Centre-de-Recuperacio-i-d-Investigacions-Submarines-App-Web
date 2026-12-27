"""ENC-123 (decisió 134): les seccions plegables de la fitxa del soci.

Criteris: (1) la línia plegada diu l'estat vigent; (3) sense el permís d'una secció no n'hi ha ni
la línia plegada; (5) amb 40 quotes, les mateixes consultes que amb 2. Dades inventades."""

import datetime
import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.core import consents
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import fees
from apps.members.models import (
    LicenceRecord,
    MemberJoinDateChange,
    MemberRequest,
    MemberStatusChange,
)
from apps.members.tests.test_route_permissions import a_member, client_for

pytestmark = pytest.mark.django_db
D = datetime.date
R = Role.Code
KEYS = [
    "quotes", "activitats", "llicencia", "pagaments", "historial", "data-alta", "consentiments",
]  # fmt: skip


def detail(member, query=""):
    return reverse("administration:member_detail", args=[member.pk]) + query


def part(page, key):
    """El tros d'HTML d'una secció (la línia plegada i les files)."""
    return page.split(f'<details class="targeta seccio-plegable" id="{key}"')[1].split(
        '<details class="targeta seccio-plegable"'
    )[0]


def summary(page, key):
    text = part(page, key).split("</summary>")[0].split('class="seccio-resum">')[1]
    return " ".join(re.sub(r"<[^>]+>", " ", text).split())


def shown(page, key):
    return re.findall(rf'id="{key}"( open)?>', page) == [" open"]


@pytest.fixture
def issuer(make_admin):  # noqa: F811
    return make_admin()


@pytest.fixture
def member(make_admin, issuer):  # noqa: F811
    """Un soci amb totes les seccions: 7 quotes, 2 llicències, 2 canvis, una correcció i un text."""
    member = a_member("Teresa")
    for year in range(2020, 2027):
        fees.issue_annual_fee(member, period=year, due_on=D(year, 5, 12), by=issuer)
    for year in (2025, 2099):
        LicenceRecord.objects.create(
            member=member, licence_type=f"Anual inventada {year}", source="manual",
            issued_on=D(2025, 1, 1), expires_on=D(year, 12, 31),
        )  # fmt: skip
    status_change(member, "", "pending", D(2025, 8, 1))
    status_change(member, "pending", "active", D(2025, 9, 1))
    MemberJoinDateChange.objects.create(
        member=member, from_joined_on=D(2019, 3, 12), to_joined_on=D(2018, 2, 3),
        from_is_approximate=False, to_is_approximate=False, actor_account=issuer,
    )  # fmt: skip
    text = consents.publish_text("newsletter", "Text inventat.", by=make_admin(R.ADMINISTRATOR))
    consents.grant_accepted(member.person, text, channel="web")
    return member


def a_licence(member, name, **fields):
    return LicenceRecord.objects.create(
        member=member, licence_type=name, source="manual", issued_on=D(2020, 1, 1), **fields
    )


def status_change(member, before, after, on, **extra):
    return MemberStatusChange.objects.create(
        member=member, from_status=before, to_status=after, to_type=member.type,
        from_type=member.type if before else None, effective_on=on, **extra,
    )  # fmt: skip


# --- Criteri 1: la línia plegada ----------------------------------------------------------------


def test_the_folded_line_says_the_current_state(make_admin, member):  # noqa: F811
    page = client_for(make_admin(R.ADMINISTRATOR)).get(detail(member)).content.decode()
    assert re.findall(r'<details class="targeta seccio-plegable" id="([\w-]+)">', page) == KEYS
    # Les sis d'abans també són per pagar: la línia plegada no les pot amagar.
    assert re.fullmatch(
        r".*2026.* · ◷ Pendent · 6 més \(6 sense pagar\)", summary(page, "quotes")
    ), summary(page, "quotes")
    assert summary(page, "llicencia") == "Anual inventada 2099 · ✓ Caduca el 31/12/2099 · 1 més"
    assert summary(page, "historial") == "Actiu des del 01/09/2025 · 2 entrades"
    assert summary(page, "data-alta") == "03/02/2018 · 1 correcció"
    assert summary(page, "consentiments") == "1 atorgat"


@pytest.mark.parametrize(
    ("fields", "text"),
    [
        ({"expires_on": D(2020, 12, 31)}, "✕ Va caducar el 31/12/2020"),
        ({"expires_on": D(2099, 12, 31), "expiry_declared": True}, "◷ Pendent de confirmar"),
        ({"expires_on": None}, "caducitat desconeguda"),
        ({"expires_on": D(2099, 12, 31), "cancelled_on": D(2026, 2, 1)}, "■ Cancel·lada"),
    ],
)
def test_the_licence_line_never_says_in_force_when_it_is_not(make_admin, fields, text):  # noqa: F811
    member = a_member("Lluc")
    a_licence(member, "Inventada", **fields)
    page = client_for(make_admin(R.SECRETARY)).get(detail(member)).content.decode()
    assert summary(page, "llicencia") == f"Inventada · {text}"


def test_a_licence_to_confirm_is_never_hidden(make_admin):  # noqa: F811
    """Amb una de confirmada i caducada, la línia diu també que n'hi ha una per confirmar; una de
    cancel·lada no hi compta."""
    member = a_member("Lluc")
    for name, fields in (
        ("Vella", {"expires_on": D(2020, 12, 31)}),
        ("Nova", {"expires_on": D(2099, 12, 31), "expiry_declared": True}),
        (
            "Anul",
            {"expires_on": D(2099, 12, 31), "expiry_declared": True, "cancelled_on": D(2026, 2, 1)},
        ),
    ):
        a_licence(member, name, **fields)
    page = client_for(make_admin(R.SECRETARY)).get(detail(member)).content.decode()
    assert summary(page, "llicencia") == (
        "Vella · ✕ Va caducar el 31/12/2020 · 2 més (1 per confirmar)"
    )


def test_a_cancelled_licence_is_never_the_one_in_force(make_admin):  # noqa: F811
    """Ni a la línia, encara que caduqui més tard que la vigent, ni a la seva fila."""
    member = a_member("Lluc")
    a_licence(member, "Bona", expires_on=D(2098, 12, 31))
    a_licence(member, "Anul", expires_on=D(2099, 12, 31), cancelled_on=D(2026, 2, 1))
    page = client_for(make_admin(R.SECRETARY)).get(detail(member)).content.decode()
    assert summary(page, "llicencia") == "Bona · ✓ Caduca el 31/12/2098 · 1 més"
    rows = part(page, "llicencia").split("<tr>")
    good, gone = (next(r for r in rows if f"{name}</th>" in r) for name in ("Bona", "Anul"))
    assert "Cancel·lada" in gone and "el 01/02/2026" in gone and "Queden" not in gone
    assert "Cancel·lada" not in good and "Queden" in good


def test_nobody_gets_actions_on_their_own_fees(make_admin, member):  # noqa: F811
    actions = ("Registra un pagament a mà", "Eximeix de la quota", "Anul·la la quota")
    others = client_for(make_admin(R.TREASURER)).get(detail(member)).content.decode()
    assert all(text in part(others, "quotes") for text in actions)
    own = client_for(make_admin(R.TREASURER, person=member.person))
    page = part(own.get(detail(member)).content.decode(), "quotes")
    assert "2026" in page and not any(text in page for text in actions)


def test_an_empty_section_says_so(make_admin):  # noqa: F811
    page = client_for(make_admin(R.ADMINISTRATOR)).get(detail(a_member("Buida"))).content.decode()
    keys = ("quotes", "llicencia", "historial", "consentiments")
    assert [summary(page, key) for key in keys] == [
        "Cap quota", "Cap llicència", "Cap entrada", "Cap consentiment",
    ]  # fmt: skip
    assert 'id="data-alta"' not in page  # com abans: sense cap correcció, la secció no hi és


def test_a_form_or_an_error_leaves_its_section_open(make_admin, member):  # noqa: F811
    """Sense motiu, l'error de la retirada d'imatges torna a la fitxa amb «Consentiments» oberta."""
    client = client_for(make_admin(R.SECRETARY))
    url = reverse("administration:member_images_withdraw", args=[member.pk])
    response = client.post(url, {"motiu": ""}, follow=True)
    page = response.content.decode()
    assert response.redirect_chain == [(detail(member, "?obre=consentiments"), 303)]
    assert 'role="alert"' in page and shown(page, "consentiments") and not shown(page, "quotes")


# --- Criteri 3: el permís de cada secció --------------------------------------------------------

NEEDS = {
    "quotes": "members.fees.view",  # P10
    "llicencia": "members.licence_record.manage",  # P19
    "consentiments": "members.field.identity",  # C2
}


@pytest.mark.parametrize("key", NEEDS)
def test_each_section_asks_for_its_permission(make_admin, member, key):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))
    RolePermission.objects.filter(permission_code=NEEDS[key]).delete()
    page = client.get(detail(member, f"?obre={key}")).content.decode()
    assert f'id="{key}' not in page  # ni la línia plegada ni les files
    others = [k for k in KEYS if k != key]
    assert re.findall(r'<details class="targeta seccio-plegable" id="([\w-]+)">', page) == others


def test_minimal_data_never_gets_the_join_date(make_admin, member):  # noqa: F811
    """El tresorer («dades mínimes») no veu la data d'alta: ni la secció de les correccions ni el
    «des del» d'un soci importat, que és la seva data d'alta."""
    client = client_for(make_admin(R.TREASURER))
    page = client.get(detail(member)).content.decode()
    assert "03/02/2018" not in page and 'id="consentiments' not in page

    imported = a_member("Importat")
    status_change(imported, "", "active", D(2011, 4, 5), origin="cluber_import")
    page = client.get(detail(imported)).content.decode()
    assert summary(page, "historial") == "Actiu · 1 entrada" and "05/04/2011" not in page


# --- Criteri 5: les consultes -------------------------------------------------------------------


def test_forty_fees_cost_the_same_queries_as_two(make_admin, issuer):  # noqa: F811
    client = client_for(make_admin(R.ADMINISTRATOR))

    def queries(count):
        member = a_member(f"Quotes{count}", type_code="full")
        MemberRequest.objects.create(  # alta presencial: la que consulta «Paga en tres terminis»
            kind="join", person=member.person, member=member, requested_type=member.type,
            channel="in_person", status="approved",
            resolved_at=datetime.datetime(2026, 5, 12, 10, tzinfo=datetime.UTC),
        )  # fmt: skip
        for year in range(2027 - count, 2027):
            fees.issue_annual_fee(member, period=year, due_on=D(year, 5, 12), by=issuer)
        with CaptureQueriesContext(connection) as captured:
            assert client.get(detail(member)).status_code == 200
        return len(captured)

    queries(1)  # escalfa el que només es llegeix una vegada
    assert queries(2) == queries(40)
