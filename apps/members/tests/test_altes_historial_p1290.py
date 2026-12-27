"""«Historial» d'«Altes pendents» (P-1290, decisió 135; complement de l'ENC-136): les altes
aprovades i rebutjades, amb el nom, la més recent primer. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.core import privacy as core_privacy
from apps.core.models import Role
from apps.core.tests import conftest as core_conftest
from apps.members.models import Member, MemberRequest
from apps.members.tests.test_admissions import REASON, a_person, a_request, a_type, admin_client

pytestmark = pytest.mark.django_db
make_admin = core_conftest.make_admin  # fixture de la 00
PENDING = reverse("administration:join_requests")
HISTORY = reverse("administration:join_requests", kwargs={"vista": "historial"})
R = MemberRequest.Status
HTMX = {"HX-Request": "true"}


@pytest.fixture
def staff(make_admin):
    return make_admin(Role.Code.SECRETARY)


@pytest.fixture
def client(staff):
    return admin_client(staff)


def resolved(first, last, day, *, by, status=R.APPROVED, number=None, type_code="supporter"):
    """Una alta resolta el dia `day` de març de 2026 i, amb `number`, el soci que en va sortir."""
    person = a_person(first, last)
    if number:
        Member.objects.create(
            person=person, member_number=number, type=a_type(type_code),
            joined_on=datetime.date(2026, 3, day),
        )  # fmt: skip
    when = timezone.make_aware(datetime.datetime(2026, 3, day, 0, 30))  # en UTC, el dia d'abans
    return a_request(
        person, type_code=type_code, status=status, resolved_by=by, resolved_at=when,
        resolution_reason=REASON if status == R.REJECTED else "",
    )  # fmt: skip


@pytest.fixture
def joins(staff):
    return [
        resolved("Núria", "García", 5, by=staff, number=41),
        resolved("Àlex", "Bosch", 20, by=staff, status=R.REJECTED),
        resolved("Biel", "Zamora", 12, by=staff, number=7, type_code="full"),
    ]


def names(response):
    assert response.status_code == 200
    return [jr.person.first_name for jr, _member in response.context["rows"]]


def test_the_two_tabs_say_how_many_are_pending(client, joins):
    a_request(a_person("Pendent", "Ara"))
    a_request(a_person("Tancada", "Sola"), status=R.CANCELLED)
    assert PENDING.endswith("/socis/altes/") and HISTORY == f"{PENDING}historial/"
    for url, current in ((PENDING, PENDING), (HISTORY, HISTORY)):
        page = client.get(url).content.decode()
        assert "Per respondre (1)</a>" in page
        assert f'<a class="pestanya" href="{current}" aria-current="page">' in page
        # L'entrada del menú («Altes») és la mateixa a les dues.
        assert page.count(f'href="{PENDING}" aria-current="page"') >= 1
    assert "García" not in client.get(PENDING).content.decode()


def test_only_approved_and_rejected_the_latest_first_each_with_its_page(client, staff, joins):
    a_request(a_person("Pendent", "Ara"))
    a_request(a_person("Tancada", "Sola"), status=R.CANCELLED)
    response = client.get(HISTORY)
    assert names(response) == ["Àlex", "Biel", "Núria"]
    page = response.content.decode()
    for join in joins:
        assert reverse("administration:join_request_detail", args=[join.pk]) in page
        assert join.person.contact_email not in page
        assert join.person.id_document_number not in page
    assert str(staff.person) in page and "20/03/2026" in page
    member = joins[0].person.member
    link = reverse("administration:member_detail", args=[member.pk])
    assert f'<a href="{link}">Núria García</a>' in page
    assert '<span class="codi">41</span>' in page


def test_search_by_name_or_number_never_leaves_the_text_in_the_address(client, joins):
    assert names(client.post(HISTORY, {"q": "garcia"})) == ["Núria"]
    assert names(client.post(HISTORY, {"q": "ALEX bosch"})) == ["Àlex"]
    assert names(client.post(HISTORY, {"q": "41"})) == ["Núria"]
    assert len(names(client.get(HISTORY, {"q": "garcia"}))) == 3  # a l'adreça no fa res
    found = client.post(HISTORY, {"q": "garcia", "estat": "approved"}, headers=HTMX)
    assert found["HX-Replace-Url"] == f"{HISTORY}?estat=approved"


def test_dates_status_and_order(client, joins):
    def listed(**data):
        return names(client.get(HISTORY, data))

    assert listed(des_de="2026-03-12", fins_a="2026-03-12") == ["Biel"]  # tots dos inclosos
    assert listed(des_de="2026-03-12") == ["Àlex", "Biel"]
    assert listed(estat="rejected") == ["Àlex"]
    assert listed(estat="cancelled") == ["Àlex", "Biel", "Núria"]  # no és cap opció
    assert listed(ordre="persona") == ["Àlex", "Núria", "Biel"]
    assert listed(ordre="-estat") == ["Àlex", "Biel", "Núria"]
    assert listed(ordre="data") == ["Núria", "Biel", "Àlex"]
    assert listed(ordre="person__phone") == ["Àlex", "Biel", "Núria"]


def test_without_p4_there_is_no_number_no_link_and_the_number_finds_nobody(make_admin, joins):
    president = admin_client(make_admin(Role.Code.PRESIDENT))  # té P3a i no P4 (074)
    response = president.get(HISTORY)
    page = response.content.decode()
    assert names(response) == ["Àlex", "Biel", "Núria"] and "Núria García" in page
    member = joins[0].person.member
    assert reverse("administration:member_detail", args=[member.pk]) not in page
    assert "Número de soci" not in page and "número de soci" not in page and ">41<" not in page
    assert names(president.post(HISTORY, {"q": "41"})) == []
    assert names(president.post(HISTORY, {"q": "garcia"})) == ["Núria"]


def test_without_p3a_the_history_is_not_found(make_admin):
    instructor = admin_client(make_admin(Role.Code.INSTRUCTOR))
    assert instructor.get(HISTORY).status_code == 404
    assert instructor.post(HISTORY, {"q": "garcia"}).status_code == 404


def test_an_anonymised_person_is_only_a_reference(make_admin, client, joins):
    join = joins[1]
    done = core_privacy.anonymise_person(join.person, by=make_admin(Role.Code.ADMINISTRATOR))
    # I una d'aprovada: ni el número de soci ni cap enllaç no hi porten.
    core = joins[0].person
    type(core).objects.filter(pk=core.pk).update(
        status="anonymised", anonymous_ref="A-9999", first_name="A-9999", last_name=""
    )
    page = client.get(HISTORY).content.decode()
    assert done.anonymous_ref in page and "A-9999" in page
    for hidden in ("Àlex", "Bosch", "Núria", "García", ">41<"):
        assert hidden not in page
    for text in ("alex", "garcia", "41", done.anonymous_ref):
        assert names(client.post(HISTORY, {"q": text})) == []
    detail = client.get(reverse("administration:join_request_detail", args=[joins[0].pk]))
    assert "A-9999" in detail.content.decode() and "Número 41" not in detail.content.decode()


def test_pages_and_queries_do_not_grow_with_the_rows(client, staff, joins, monkeypatch):
    def queries():
        with CaptureQueriesContext(connection) as captured:
            client.get(HISTORY)
        return len(captured)

    queries()
    few = queries()
    for day in range(1, 13):
        resolved("Pau", f"Prova {day}", day, by=staff, number=100 + day)
    assert queries() == few
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 10)
    response = client.get(HISTORY, {"pagina": "2"})
    assert len(names(response)) == 5 and "Pàgina 2 de 2" in response.content.decode()


def test_changes_of_type_and_leaves_are_not_joins(client, staff, joins):
    for number, kind in ((90, MemberRequest.Kind.CHANGE_TYPE), (91, MemberRequest.Kind.LEAVE)):
        other = resolved("Quim", "Altres", 25, by=staff, number=number)
        wanted = None if kind == MemberRequest.Kind.LEAVE else other.requested_type
        MemberRequest.objects.filter(pk=other.pk).update(
            kind=kind,
            birth_date=None,
            member=other.person.member,
            requested_type=wanted,
            request_reason=REASON,
        )
        assert names(client.get(HISTORY)) == ["Àlex", "Biel", "Núria"]
        detail = reverse("administration:join_request_detail", args=[other.pk])
        assert client.get(detail).status_code == 404


def test_a_rejected_readmission_does_not_carry_the_member_number(client, staff):
    join = resolved("Rosa", "Torna", 8, by=staff, status=R.REJECTED, number=88)
    response = client.get(HISTORY)
    assert names(response) == ["Rosa"] and ">88<" not in response.content.decode()
    assert names(client.post(HISTORY, {"q": "88"})) == []
    detail = client.get(reverse("administration:join_request_detail", args=[join.pk]))
    assert "Número 88" not in detail.content.decode()


def test_the_history_is_never_stored_by_the_browser(client, joins):
    for response in (client.get(HISTORY), client.post(HISTORY, {"q": "garcia"}, headers=HTMX)):
        assert "no-store" in response["Cache-Control"]


def test_a_name_that_was_already_on_the_platform_is_said(client, joins):
    """Amb el document d'una altra persona, l'alta porta el nom d'ella, no el de qui l'envia."""
    join, said = joins[1], "no el que va escriure qui va enviar"
    detail = reverse("administration:join_request_detail", args=[join.pk])
    assert said not in client.get(detail).content.decode()
    join.duplicate_warning = [{"match": "document"}]
    join.save(update_fields=["duplicate_warning"])
    assert said in client.get(detail).content.decode()
