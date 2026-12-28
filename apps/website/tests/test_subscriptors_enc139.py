"""ENC-139 (decisió 134, lot C): els subscriptors, amb l'estat, l'enllaç a la fitxa de qui fa servir
el correu i el fitxer de les files filtrades. El número de cada prova és el del criteri. Només dades
inventades."""

from datetime import UTC, date, datetime

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import Account
from apps.core.models import AuditEntry, Person, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.members.models import Member, MemberRequest
from apps.members.tests.test_roster import make_member
from apps.website import newsletter
from apps.website.models import NewsletterSubscription
from apps.website.tests.test_newsletter_sending_07 import enabled, three  # noqa: F401

pytestmark = pytest.mark.django_db
R = Role.Code
URL = reverse("administration:website_subscribers")
P4 = "members.list"
CONFIRMED, PENDING = "confirmada@example.org", "pendent@example.org"


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(R.ADMINISTRATOR)


def grant(role, code, scope="all"):
    RolePermission.objects.update_or_create(
        role=Role.objects.get(code=role), permission_code=code, defaults={"scope": scope}
    )


def html_of(account, **data):
    response = admin_client(account).get(URL, data)
    assert response.status_code == 200
    return main_of(response.content.decode()).replace(str(response.context["csrf_token"]), "")


def member_with(email, number=1954, name="Anna"):
    member = make_member(number, name, "Mero")
    Person.objects.filter(pk=member.person_id).update(contact_email=email)
    return member


def link(member, email=CONFIRMED):
    url = reverse("administration:member_detail", args=[member.pk])
    return f'<a href="{url}">{email}</a>'


# --- 1 i 2 ----------------------------------------------------------------------------------------


def test_1_it_asks_for_wp7_also_with_filters_and_to_export(three, make_admin):  # noqa: F811
    client = admin_client(make_admin(R.SECRETARY))
    for response in (
        client.get(URL, {"estat": "pending"}),
        client.post(URL, {"ordre": "", "q": "confirmada"}),
        client.post(URL, {"estat": "pending"}),
    ):
        assert response.status_code == 404


def test_2_a_subscription_neither_creates_nor_joins_a_person(three, admin):  # noqa: F811
    member = member_with("anna@example.org")
    before = list(Person.objects.order_by("pk").values())
    row, _new = newsletter.subscribe("anna@example.org", legal_text=three.legal_text)
    newsletter.confirm(row.token)
    assert link(member, "anna@example.org") in html_of(admin)
    assert newsletter.receives_newsletter("anna@example.org")
    admin_client(admin).post(URL)
    assert list(Person.objects.order_by("pk").values()) == before
    assert not member.person.consents.exists()


# --- 3: l'enllaç a la fitxa -----------------------------------------------------------------------


def test_3_the_address_links_to_the_file_without_the_name(three, admin):  # noqa: F811
    member = member_with(CONFIRMED.upper())  # com la resta: sense mirar les majúscules
    html = html_of(admin)
    assert link(member) in html and "Anna" not in html and "Mero" not in html


def test_3_a_verified_personal_login_also_links(three, admin):  # noqa: F811
    member = make_member(1954, "Anna", "Mero")
    account = Account.objects.create(
        person=member.person, kind="personal", login=CONFIRMED, status="active"
    )
    assert link(member) in html_of(admin)
    Account.objects.filter(pk=account.pk).update(status="pending")  # ningú no l'ha verificat
    assert "<a href=" not in rows_of(html_of(admin))


def rows_of(html):
    return html.split("<tbody>")[1].split("</tbody>")[0]


@pytest.mark.parametrize("scope", [None, "read_minimal"])
def test_3_without_the_file_nothing_tells_the_match(three, make_admin, scope):  # noqa: F811
    """Sense P4, i amb «dades mínimes», que no ensenya el correu a la fitxa: ni el text, ni l'HTML,
    ni el nombre de consultes no canvien."""
    RolePermission.objects.filter(role__code=R.TREASURER, permission_code=P4).delete()
    grant(R.TREASURER, newsletter.SUBSCRIBERS)
    if scope:
        grant(R.TREASURER, P4, scope)
    client = admin_client(make_admin(R.TREASURER))

    def visit():
        with CaptureQueriesContext(connection) as captured:
            response = client.get(URL)
        html = response.content.decode().replace(str(response.context["csrf_token"]), "")
        return main_of(html), len(captured)

    visit()
    nobody = visit()
    member = member_with(CONFIRMED)
    assert visit() == nobody
    assert Member.objects.filter(pk=member.pk).exists() and CONFIRMED in nobody[0]


@pytest.mark.parametrize("who", ["family", "admin_notices", "guardian", "anonymised"])
def test_3_an_address_that_is_not_only_theirs_is_not_linked(three, admin, make_admin, who):  # noqa: F811
    member = member_with(CONFIRMED)
    assert "<a href=" in rows_of(html_of(admin))
    if who == "family":
        member_with(CONFIRMED, 1955, "Biel")
    elif who == "admin_notices":
        other = make_admin(R.SECRETARY)
        Account.objects.filter(pk=other.pk).update(notification_email="Confirmada@example.org")
    elif who == "guardian":
        MemberRequest.objects.create(
            kind="join", person=member.person, requested_type=member.type, channel="web",
            birth_date=date(2015, 1, 1), guardian_first_name="Rosa", guardian_last_name="Mero",
            guardian_id_document_type="dni", guardian_id_document_number="00000000T",
            guardian_email=CONFIRMED, guardian_phone="600000000",
        )  # fmt: skip
    else:
        Person.objects.filter(pk=member.person_id).update(status="anonymised", anonymous_ref="A-1")
    assert "<a href=" not in rows_of(html_of(admin))


def test_3_two_accounts_of_the_same_person_are_not_ambiguous(three, admin):  # noqa: F811
    member = member_with(CONFIRMED)
    Account.objects.create(person=member.person, kind="personal", login=CONFIRMED, status="active")
    Account.objects.create(
        person=member.person, kind="admin", login="anna.mero", status="active",
        notification_email=CONFIRMED,
    )  # fmt: skip
    assert link(member) in html_of(admin)


def test_3_who_is_not_a_member_links_to_the_other_file_only_with_p24(three, admin, make_person):  # noqa: F811
    """ENC-138: amb P24, la fitxa de no soci, que també ensenya el correu; sense, l'adreça sola."""
    guest = make_person("Núria", "Coll")
    Person.objects.filter(pk=guest.pk).update(contact_email=CONFIRMED)
    url = reverse("administration:non_member_detail", args=[guest.pk])
    html = rows_of(html_of(admin))
    assert f'<a href="{url}">{CONFIRMED}</a>' in html and "Núria" not in html
    assert CONFIRMED in admin_client(admin).get(url).content.decode()
    RolePermission.objects.filter(permission_code="members.non_members.view").delete()
    html = rows_of(html_of(admin))
    assert CONFIRMED in html and "<a href=" not in html and "Núria" not in html


def test_3_the_links_cost_the_same_with_more_rows(three, admin):  # noqa: F811
    client = admin_client(admin)

    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert client.get(URL).status_code == 200
        return len(captured)

    member_with(CONFIRMED)
    queries()
    few = queries()
    for n in range(5):
        email = f"s{n}@example.org"
        member_with(email, 1960 + n)
        NewsletterSubscription.objects.create(
            email=email, token=str(n), status="confirmed", requested_at=three.requested_at,
            confirmed_at=three.confirmed_at,
        )  # fmt: skip
    assert queries() == few and rows_of(html_of(admin)).count("<a href=") == 6


# --- 4: què s'hi veu ------------------------------------------------------------------------------


def test_4_only_the_address_the_state_and_the_date(three, admin):  # noqa: F811
    NewsletterSubscription.objects.filter(pk=three.pk).update(
        preference="Un resum al mes", confirmed_at=datetime(2026, 5, 9, 22, 1, tzinfo=UTC)
    )
    html = html_of(admin)
    assert "Un resum al mes" not in html and "Preferència" not in html
    cells = rows_of(html)
    assert cells.count("<td") + cells.count("<th") == 3
    assert CONFIRMED in cells and "Confirmada" in cells and "10/05/2026" in cells


def test_4_the_pending_ones_only_with_their_filter(three, admin):  # noqa: F811
    NewsletterSubscription.objects.filter(email=PENDING).update(
        requested_at=datetime(2026, 5, 9, 22, 1, tzinfo=UTC)
    )
    assert PENDING not in html_of(admin)
    html = html_of(admin, estat="pending", des_de="2026-05-10", fins_a="2026-05-10")
    assert PENDING in html and CONFIRMED not in html and "baixa" not in rows_of(html)
    assert "Pendent de confirmar" in rows_of(html) and "10/05/2026" in html
    assert "Demanada el" in html
    assert PENDING not in html_of(admin, estat="pending", des_de="2026-05-11")
    wrong = html_of(admin, estat="unsubscribed")  # una baixa no es pot demanar
    assert "@anonim" not in rows_of(wrong) and PENDING not in wrong


# --- 5: el fitxer ---------------------------------------------------------------------------------


@pytest.fixture
def more(three):  # noqa: F811
    for name, day in (("biel", 9), ("berta", 11)):
        NewsletterSubscription.objects.create(
            email=f"{name}@example.org", token=name, status="confirmed",
            requested_at=three.requested_at, confirmed_at=datetime(2026, 5, day, 10, tzinfo=UTC),
        )  # fmt: skip


def lines(response):
    assert response["Content-Type"].startswith("text/csv")
    return response.content.decode("utf-8-sig").splitlines()[1:]


def test_5_the_file_has_the_filtered_rows_and_the_log_the_filters(more, admin):
    client = admin_client(admin)
    file = client.post(URL, {"q": "B", "des_de": "2026-05-10", "fins_a": "2026-05-12"})
    assert lines(file) == ["berta@example.org;"]
    entry = AuditEntry.objects.get(action=newsletter.ACTION_EXPORTED)
    assert entry.actor_account == admin and entry.details["rows"] == 1
    assert entry.details["filters"] == {
        "search": True, "from": "2026-05-10", "to": "2026-05-12",
    }  # fmt: skip
    client.post(URL, {"q": "berta@example.org"})
    assert "berta" not in str(AuditEntry.objects.values_list("details", flat=True))


@pytest.mark.parametrize("text", ["", "pendent"])
def test_5_the_pending_ones_never_go_to_a_file(more, admin, text):
    """P-1287: ni el botó, ni un POST fet a mà, ni el servei."""
    client = admin_client(admin)
    page = client.get(URL, {"estat": "pending"}).content.decode()
    assert PENDING in page and "Descarrega el CSV" not in page
    response = client.post(URL, {"estat": "pending", "q": text}, follow=True)
    assert response.status_code == 200 and response["Content-Type"].startswith("text/html")
    assert not AuditEntry.objects.filter(action=newsletter.ACTION_EXPORTED).exists()
    file = newsletter.export_subscribers(actor=admin, data={"estat": "pending"}).decode()
    assert PENDING not in file and CONFIRMED in file


def test_5_the_button_sends_the_filters_of_the_list(more, admin):
    response = admin_client(admin).post(URL, {"ordre": "", "q": "berta", "des_de": "2026-05-10"})
    form = response.content.decode().split('<form class="exporta"')[1].split("</form>")[0]
    assert '<input type="hidden" name="q" value="berta">' in form
    assert '<input type="hidden" name="des_de" value="2026-05-10">' in form
    assert 'name="ordre"' not in form


@pytest.mark.parametrize(
    "bad", [{"estat": "unsubscribed"}, {"des_de": "2026-05-12", "fins_a": "2026-05-10"}]
)
def test_5_a_filter_that_is_not_valid_gives_no_file(more, admin, bad):
    response = admin_client(admin).post(URL, bad)
    assert response.status_code == 200 and response["Content-Type"].startswith("text/html")
    assert not AuditEntry.objects.filter(action=newsletter.ACTION_EXPORTED).exists()


# --- El servei per a la fitxa (ENC-138) -----------------------------------------------------------


def test_receives_newsletter_says_who_gets_it_now(three):  # noqa: F811
    assert newsletter.receives_newsletter(f" {CONFIRMED.upper()} ")
    for email in (PENDING, "baixa@example.org", "ningu@example.org", ""):
        assert not newsletter.receives_newsletter(email)
    row = NewsletterSubscription.objects.filter(pk=three.pk)
    row.update(basis=NewsletterSubscription.Basis.CLIENT)  # l'excepció de client és apagada
    assert not newsletter.receives_newsletter(CONFIRMED)


def test_receives_newsletter_is_false_with_the_newsletter_off(db):
    NewsletterSubscription.objects.create(
        email=CONFIRMED, token=CONFIRMED, status="confirmed", requested_at=datetime.now(UTC)
    )
    assert not newsletter.receives_newsletter(CONFIRMED)
