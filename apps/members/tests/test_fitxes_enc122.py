"""ENC-122 (decisió 134, lot A): tot nom porta a la seva fitxa. L'etiqueta `{% persona %}` enllaça
la fitxa de soci només a qui la pot obrir (P4); si no, el nom en text i cap identificador a l'HTML.
Una persona anonimitzada surt amb la referència i sense enllaç. Els permisos es calculen una vegada
per petició i la fitxa torna a comprovar el permís. `{% activitat %}` fa el mateix amb la fitxa de
l'activitat (AC7). Només dades inventades."""

from unittest import mock

import pytest
from django.db import connection
from django.template import RequestContext, Template
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.activities.tests.helpers import a_course
from apps.activities.tests.test_cancellation import provider  # noqa: F401 (fixture autouse)
from apps.activities.tests.test_sollicituds_baixa_p1136 import ask, decide
from apps.core import audit, charges
from apps.core import permissions as core_permissions
from apps.core.models import Person, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.models import Licence, LicenceType, ValidityRule
from apps.members.tests.test_roster import add_fee, make_member
from apps.payments import attempts
from apps.payments.models import PaymentAttempt
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
P4, P24, AC7 = "members.list", "members.non_members.view", "activities.manage"
SYSTEM = audit.system("proves-enc-122")


def without(role, code):
    RolePermission.objects.filter(role__code=role, permission_code=code).delete()


def detail(member):
    return reverse("administration:member_detail", args=[member.pk])


def link(member, text):
    return f'<a href="{detail(member)}">{text}</a>'


def render(account, source, **context):
    request = RequestFactory().get("/")
    request.user = account
    return Template("{% load fitxes %}" + source).render(RequestContext(request, context))


def page(account, name):
    response = client_for(account).get(reverse(f"administration:{name}"))
    assert response.status_code == 200
    return main_of(response.content.decode())


def queries(account, name):
    """Quantes consultes fa la pantalla sencera, amb la sessió ja oberta."""
    client = client_for(account)
    url = reverse(f"administration:{name}")
    with CaptureQueriesContext(connection) as captured:
        assert client.get(url).status_code == 200
    return len(captured)


# --- L'etiqueta ---------------------------------------------------------------------------------


def test_with_p4_the_name_links_to_the_member_file(make_admin):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    for role in (R.SECRETARY, R.TREASURER):  # «Sí» i «dades mínimes»: tots dos obren la fitxa
        assert render(make_admin(role), "{% persona p %}", p=member.person) == link(
            member, "Anna Mero"
        )


def test_without_p4_the_name_is_text_and_the_html_has_no_identifier(make_admin):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    assert render(make_admin(R.COURSES_MANAGER), "{% persona p %}", p=member.person) == "Anna Mero"


def test_who_is_not_a_member_links_to_the_other_file_only_with_p24(make_admin, make_person):  # noqa: F811
    """ENC-138. Qui té un compte d'administrador o és una persona tècnica no té fitxa: text."""
    guest = make_person("Núria", "Coll")
    url = reverse("administration:non_member_detail", args=[guest.pk])
    secretary = make_admin(R.SECRETARY)
    assert render(secretary, "{% persona p %}", p=guest) == f'<a href="{url}">Núria Coll</a>'
    assert render(make_admin(R.COURSES_MANAGER), "{% persona p %}", p=guest) == "Núria Coll"
    without(R.SECRETARY, P24)
    assert render(make_admin(R.SECRETARY), "{% persona p %}", p=guest) == "Núria Coll"
    guest.origin = Person.Origin.TECHNICAL
    treasurer = make_admin(R.TREASURER)
    for other in (guest, secretary.person):
        assert "<a" not in render(treasurer, "{% persona p %}", p=other)


def test_an_anonymised_person_shows_the_reference_and_no_link(make_admin):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    Person.objects.filter(pk=member.person_id).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0042"
    )
    person = Person.objects.select_related("member").get(pk=member.person_id)
    secretary = make_admin(R.SECRETARY)
    assert render(secretary, "{% persona p %}", p=person) == "A-0042"
    assert render(secretary, '{% persona p "Mero, Anna" %}', p=person) == "A-0042"


def test_the_name_is_escaped_and_the_list_can_give_its_own_text(make_admin):  # noqa: F811
    member = make_member(1954, "<b>Anna</b>", "Mero")
    secretary, manager = make_admin(R.SECRETARY), make_admin(R.COURSES_MANAGER)
    assert render(secretary, "{% persona p %}", p=member.person) == link(
        member, "&lt;b&gt;Anna&lt;/b&gt; Mero"
    )
    assert render(manager, "{% persona p %}", p=member.person) == "&lt;b&gt;Anna&lt;/b&gt; Mero"
    assert render(secretary, '{% persona p "Mero, Anna" %}', p=member.person) == link(
        member, "Mero, Anna"
    )
    assert render(manager, '{% persona p "Mero, Anna" %}', p=member.person) == "Mero, Anna"


def test_permissions_are_computed_once_per_request(make_admin):  # noqa: F811
    people = [make_member(1954 + n, "Soci", f"Prova{n}").person for n in range(5)]
    secretary = make_admin(R.SECRETARY)
    source = "{% for p in people %}{% persona p %}{% endfor %}{% activitat a %}"
    activity = a_course(make_admin(R.COURSES_MANAGER), title="Curs (prova)")
    with mock.patch.object(
        core_permissions, "effective_permissions", wraps=core_permissions.effective_permissions
    ) as computed:
        html = render(secretary, source, people=people, a=activity)
    assert html.count("<a href=") == 5 and computed.call_count == 1


def test_the_member_file_checks_the_permission_again(make_admin):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    assert client_for(make_admin(R.TREASURER)).get(detail(member)).status_code == 200
    assert client_for(make_admin(R.COURSES_MANAGER)).get(detail(member)).status_code == 404
    without(R.TREASURER, P4)
    assert client_for(make_admin(R.TREASURER)).get(detail(member)).status_code == 404


def test_an_activity_links_to_its_file_only_with_ac7(make_admin):  # noqa: F811
    manager = make_admin(R.COURSES_MANAGER)
    activity = a_course(manager, title="Curs d'iniciació (prova)")
    url = reverse("administration:activity_detail", args=[activity.pk])
    title = "Curs d&#x27;iniciació (prova)"
    assert render(manager, "{% activitat a %}", a=activity) == f'<a href="{url}">{title}</a>'
    assert client_for(manager).get(url).status_code == 200
    secretary = make_admin(R.SECRETARY)
    assert render(secretary, "{% activitat a %}", a=activity) == title
    assert client_for(secretary).get(url).status_code == 404  # la fitxa ho torna a comprovar


# --- Les pantalles ------------------------------------------------------------------------------


def test_mandates_link_the_member_with_p4_and_not_without(make_admin):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    assert link(member, "Anna Mero") in page(make_admin(R.TREASURER), "payments_mandates")
    without(R.TREASURER, P4)
    html = page(make_admin(R.TREASURER), "payments_mandates")
    assert "Anna Mero" in html and detail(member) not in html and "<a href" not in html


def test_the_mandates_list_makes_no_query_per_row(make_admin):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    make_member(1954, "Anna", "Mero")
    few = queries(treasurer, "payments_mandates")
    for n in range(1, 6):
        make_member(1954 + n, "Soci", f"Prova{n}")
    assert queries(treasurer, "payments_mandates") == few


def test_fees_link_the_member_with_p4_and_not_without(make_admin):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    add_fee(member)
    assert link(member, "Anna Mero") in page(make_admin(R.TREASURER), "fees")
    without(R.TREASURER, P4)
    html = page(make_admin(R.TREASURER), "fees")
    assert "Anna Mero" in html and detail(member) not in html


def in_review(person):
    charge = charges.create_charge(
        person, kind="fee", amount_cents=9000, concept="Quota (prova)", origin="members", by=SYSTEM
    )
    attempt = attempts.create_attempt(charge, PaymentAttempt.Method.CARD)
    attempt = attempts.transition(attempt, PaymentAttempt.Status.IN_PROGRESS, by=SYSTEM)
    return attempts.transition(attempt, PaymentAttempt.Status.TO_REVIEW, by=SYSTEM, reason="Prova")


def test_payments_link_a_member_payer_and_a_guest_each_to_its_file(make_admin, make_person):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    in_review(member.person)
    guest = make_person("Núria", "Coll")
    in_review(guest)
    html = page(make_admin(R.TREASURER), "payments_list")
    assert html.count(link(member, "Anna Mero")) == 2  # «a revisar» i el llistat
    assert html.count("/socis/") == 2
    assert html.count(reverse("administration:non_member_detail", args=[guest.pk])) == 2


def test_the_payer_link_costs_no_query(make_admin):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    for n in range(3):
        in_review(make_member(1954 + n, "Soci", f"Prova{n}").person)
    with_links = queries(treasurer, "payments_list")
    without(R.TREASURER, P4)  # sense P4 no hi ha ni nom ni enllaç: les mateixes consultes
    assert queries(treasurer, "payments_list") == with_links


@pytest.fixture
def licences(make_person):
    kind = LicenceType.objects.create(
        name="Aficionat anual (inventat)",
        category=LicenceType.Category.AMATEUR,
        validity_rule=ValidityRule.CALENDAR_YEAR,
    )

    def make(person, **fields):
        values = {
            "status": Licence.Status.REQUESTED,
            "origin": Licence.Origin.CLUB,
            "starts_on": "2027-03-15",
            "expires_on": "2027-12-31",
            "price_kind": "member",
            "price_cents": 9000,
        }
        return Licence.objects.create(
            person=person, licence_type=kind, validity_rule=kind.validity_rule,
            **{**values, **fields},
        )  # fmt: skip

    return make


# Pendent de confirmar: només ho pot ser una d'importada del 01, que no té preu.
UNCONFIRMED = {
    "status": "active",
    "origin": "imported_m01",
    "expiry_confirmed": False,
    "price_kind": None,
    "price_cents": None,
}


def test_licences_link_the_holder_by_surname_with_p4_and_not_without(make_admin, licences):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    licences(member.person)
    assert link(member, "Mero, Anna") in page(make_admin(R.SECRETARY), "licences")
    html = page(make_admin(R.PRESIDENT), "licences")  # LC4 sense P4
    assert "Mero, Anna" in html and detail(member) not in html


def test_the_licences_lists_make_no_query_per_row(make_admin, licences, make_person):  # noqa: F811
    secretary = make_admin(R.SECRETARY)
    licences(make_member(1954, "Anna", "Mero").person)
    licences(make_person("Núria", "Coll"), **UNCONFIRMED)
    few = {name: queries(secretary, name) for name in ("licences", "licences_unconfirmed")}
    for n in range(1, 5):
        person = make_member(1954 + n, "Soci", f"Prova{n}").person
        licences(person)
        licences(person, starts_on="2026-01-01", **UNCONFIRMED)
    for name, count in few.items():
        assert queries(secretary, name) == count, name


def test_unconfirmed_licences_link_the_holder_with_p4(make_admin, licences):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    licences(member.person, **UNCONFIRMED)
    html = page(make_admin(R.SECRETARY), "licences_unconfirmed")
    assert link(member, "Anna Mero") in html
    without(R.SECRETARY, P4)
    html = page(make_admin(R.SECRETARY), "licences_unconfirmed")
    assert "Anna Mero" in html and detail(member) not in html


def test_leave_requests_link_the_person_with_p4_and_the_activity_with_ac7(make_admin):  # noqa: F811
    manager, secretary = make_admin(R.COURSES_MANAGER), make_admin(R.SECRETARY)
    leave, account = ask(manager)
    member, activity = account.person.member, leave.enrolment.activity
    activity_url = reverse("administration:activity_detail", args=[activity.pk])
    html = page(secretary, "leave_requests")  # P4, sense AC7
    assert link(member, str(account.person)) in html and activity_url not in html
    html = page(manager, "leave_requests")  # AC7, sense P4
    assert detail(member) not in html and str(account.person) in html
    assert f'<a href="{activity_url}">' in html


def test_closed_leave_requests_make_no_query_per_row(make_admin):  # noqa: F811
    manager, treasurer = make_admin(R.COURSES_MANAGER), make_admin(R.TREASURER)

    def refuse():
        decide(ask(manager)[0], manager, False)

    refuse()
    few = queries(treasurer, "leave_requests")  # P4 i AC7: tots dos enllaços
    for _n in range(3):
        refuse()
    assert queries(treasurer, "leave_requests") == few


def test_the_non_members_list_links_each_name_to_its_file(make_admin, make_person):  # noqa: F811
    guest = make_person("Núria", "Coll")
    url = reverse("administration:non_member_detail", args=[guest.pk])
    html = page(make_admin(R.TREASURER), "non_members")
    assert f'<a href="{url}">Núria Coll</a>' in html


def test_the_non_members_list_makes_no_query_per_row(make_admin, make_person):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    make_person("Núria", "Coll")
    few = queries(treasurer, "non_members")
    for n in range(5):
        make_person("Convidat", f"Prova{n}")
    assert queries(treasurer, "non_members") == few
