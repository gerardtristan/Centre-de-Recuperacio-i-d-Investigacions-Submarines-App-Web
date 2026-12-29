# ruff: noqa: F811
"""ENC-138 (b) (RN-M01-109, decisió 134): la fitxa de qui no és soci. Què en veu cada compte es
comprova a l'HTML, no a la pantalla: P24 l'obre, i cada dada i cada secció demanen el permís que ja
les protegeix. Sense P24, el responsable de cursos només obre la de qui és a les seves activitats.
Només dades inventades."""

import datetime
import re
from itertools import product

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts import invitations
from apps.accounts.models import Account
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_place, outing_data
from apps.core import consents
from apps.core.models import AuditEntry, Charge, LegalText, Person, Role, RolePermission
from apps.core.permissions import has_perm
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.models import Member, MemberRequest, MembershipType
from apps.members.tests.test_non_members_r18_12 import MANAGEMENT_ROLES, WITH_P24, owe, person
from apps.members.tests.test_roster import make_member
from apps.members.tests.test_route_permissions import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
P24, P25 = "members.non_members.view", "members.users.contact"
AC7, AC8, B6 = "activities.manage", "activities.participants.view", "payments.view"
C1, C2, P4 = "members.field.birth_date", "members.field.identity", "members.list"

# El que surt a la fitxa, i només amb tots aquests permisos a més de P24.
PIECES = {
    (P25,): ("622222222", "Carrer Inventat 7", "Telèfon", "Adreça"),
    (C1,): ("17/05/1990", "Data de naixement"),
    (C2,): ("00000000T", "Document", "Consentiments", "Política de privacitat"),
    (AC7, AC8): ("Activitats i cursos", "Curs inventat", "Curs d&#x27;un altre"),
    (B6,): ("Pagaments", "Inscripció al curs (prova)", "60,00\xa0€"),
}


def url(who, query=""):
    return reverse("administration:non_member_detail", args=[who.pk]) + query


def rows(who, key):
    return reverse("administration:non_member_section", args=[who.pk, key])


def html(client, who, query=""):
    response = client.get(url(who, query))
    assert response.status_code == 200
    return main_of(response.content.decode())


def give(role, *codes, scope="all"):
    for code in codes:
        RolePermission.objects.update_or_create(
            role=Role.objects.get(code=role), permission_code=code, defaults={"scope": scope}
        )


def missing(page, texts):
    return [text for text in texts if text not in page]


def enrol(who, admin, title, responsible, status=Enrolment.Status.CONFIRMED, day=3):
    place = a_place(admin, prices=None)
    start = datetime.date(2027, 5, day)
    activity = Activity.objects.create(
        **outing_data(
            place, title=title, starts_on=start, ends_on=start, status=Activity.Status.OPEN,
            responsible=responsible,
        )
    )  # fmt: skip
    return Enrolment.objects.create(
        activity=activity, person=who, status=status, channel="account", price_kind="non_member",
        price_cents=6000, created_at=timezone.now(),
        cancelled_reason="Motiu inventat" if status in Enrolment.ENDED else "",
    )  # fmt: skip


@pytest.fixture
def manager(make_admin):
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def guest(make_admin, manager):
    """Una alumna amb totes les dades, a un curs del responsable i a un altre que no és seu."""
    who = person(
        "Núria", "Coll", contact_email="nuria.coll@example.org", phone="622222222",
        address="Carrer Inventat 7", id_document_type="dni", id_document_number="00000000T",
        birth_date=datetime.date(1990, 5, 17),
    )  # fmt: skip
    admin = make_admin(R.ADMINISTRATOR)
    enrol(who, admin, "Curs inventat", manager.person)
    enrol(who, admin, "Curs d'un altre", admin.person, day=4)
    owe(who, 6000)
    text = LegalText.objects.create(kind="privacy", version=99, content="Text inventat")
    consents.grant_accepted(who, text, channel="web", by=admin)
    return who


# --- Què veu cada compte (criteri 1) --------------------------------------------------------------


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_each_role_finds_in_the_html_only_what_its_permissions_cover(make_admin, guest, role):
    account = make_admin(role)
    response = client_for(account).get(url(guest))
    if role not in WITH_P24:  # el responsable de cursos d'aquesta prova no porta cap activitat
        assert response.status_code == 404
        return
    page = main_of(response.content.decode())
    assert not missing(page, ("Núria Coll", "nuria.coll@example.org", "Encara no té compte"))
    for codes, texts in PIECES.items():
        allowed = all(has_perm(account, code) for code in codes)
        assert missing(page, texts) == ([] if allowed else list(texts)), codes


def test_every_combination_of_permissions_shows_its_pieces_and_no_other(make_admin, guest):
    """Amb la matriu buida i P24, cada permís afegeix el seu tros i prou: ni títol, ni recompte."""
    RolePermission.objects.all().delete()
    client = client_for(make_admin(R.BOARD))
    assert client.get(url(guest)).status_code == 404
    pieces = {codes: texts for codes, texts in PIECES.items() if codes != (C1,)}  # C1, protegit
    for chosen in product((True, False), repeat=len(pieces)):
        RolePermission.objects.all().delete()
        give(R.BOARD, P24)
        for codes, on in zip(pieces, chosen, strict=True):
            if on:
                give(R.BOARD, *codes)
        page = html(client, guest)
        for texts, on in zip(pieces.values(), chosen, strict=True):
            assert missing(page, texts) == ([] if on else list(texts)), chosen
        # Els microsegons d'una data també poden portar «1990».
        assert not re.search(r"(?<!\d)1990(?!\d)", page)


def test_a_section_without_its_permission_is_not_found_either(make_admin, guest):
    secretary, treasurer = client_for(make_admin(R.SECRETARY)), client_for(make_admin(R.TREASURER))
    assert treasurer.get(rows(guest, "pagaments")).status_code == 200
    assert treasurer.get(rows(guest, "consentiments")).status_code == 404
    assert secretary.get(rows(guest, "consentiments")).status_code == 200
    assert secretary.get(rows(guest, "activitats")).status_code == 404
    assert secretary.get(rows(guest, "quotes")).status_code == 404  # no és d'aquesta fitxa


# --- El responsable de cursos (criteri 2) ---------------------------------------------------------


def test_the_manager_sees_the_contact_and_only_the_enrolments_to_own_activities(manager, guest):
    page = html(client_for(manager), guest)
    seen = ("Núria Coll", "nuria.coll@example.org", "622222222", "Carrer Inventat 7")
    assert not missing(page, (*seen, "Curs inventat"))
    for hidden in (
        "Curs d&#x27;un altre", "Pagaments", "60,00", "Inscripció al curs", "00000000T", "1990",
        "Consentiments", "Compte", "Alta com a", reverse("administration:non_members"),
    ):  # fmt: skip
        assert hidden not in page, hidden
    client = client_for(manager)
    assert "un altre" not in client.get(rows(guest, "activitats")).content.decode()
    for key in ("pagaments", "consentiments"):
        assert client.get(rows(guest, key)).status_code == 404


def test_the_manager_cannot_open_who_is_not_in_an_own_activity(make_admin, manager):
    """Ni d'una altra activitat, ni amb la inscripció cancel·lada: com si la persona no existís."""
    admin = make_admin(R.ADMINISTRATOR)
    other = person("Pau", "Altre")
    enrol(other, admin, "Curs d'un altre", admin.person)
    enrol(other, admin, "Curs deixat", manager.person, Enrolment.Status.CANCELLED)
    client = client_for(manager)
    answers = [client.get(u) for u in (url(other), rows(other, "activitats"))]
    nobody = client.get(reverse("administration:non_member_detail", args=[999_999]))
    assert {a.status_code for a in (*answers, nobody)} == {404}
    assert main_of(answers[0].content.decode()) == main_of(nobody.content.decode())
    entry = AuditEntry.objects.filter(action="activities.out_of_scope").first()
    assert entry.target_id == str(other.pk) and entry.details == {"permission": P25}


def test_the_participants_lead_to_the_file_only_from_an_own_activity(make_admin, manager, guest):
    link = f'<a href="{url(guest)}">Núria Coll</a>'
    member = make_member(1954, "Anna", "Mero")
    technical = person("Compte", "Tècnic", origin="technical")
    own, other = Enrolment.objects.filter(person=guest).order_by("activity__starts_on")
    for who in (member.person, technical):
        Enrolment.objects.create(
            activity=own.activity, person=who, status="confirmed", channel="account",
            price_kind="member", price_cents=0, created_at=timezone.now(),
        )  # fmt: skip

    def participants(account, enrolment):
        page = client_for(account).get(
            reverse("administration:activity_participants", args=[enrolment.activity_id])
        )
        return main_of(page.content.decode())

    page = participants(manager, own)
    assert link in page and page.count("/no-socis/") == 1 and "Compte Tècnic" in page
    page = participants(manager, other)
    assert "Núria Coll" in page and "/no-socis/" not in page
    assert link in participants(make_admin(R.TREASURER), other)  # P24: de qualsevol activitat


# --- Qui ja és soci, qui té una alta pendent i qui no té fitxa (criteri 4) ------------------------


def test_who_became_a_member_leads_to_the_member_file(make_admin, guest):
    secretary = client_for(make_admin(R.SECRETARY))
    assert secretary.get(url(guest)).status_code == 200
    member = Member.objects.create(
        person=guest, member_number=1954, status=Member.Status.PENDING,
        joined_on=datetime.date(2026, 12, 9),
        type=MembershipType.objects.get(code="supporter"),
    )  # fmt: skip
    response = secretary.get(url(guest))
    assert response.status_code == 302
    assert response["Location"] == reverse("administration:member_detail", args=[member.pk])
    assert secretary.get(rows(guest, "consentiments")).status_code == 404
    RolePermission.objects.filter(permission_code=P4).delete()  # sense P4, ni que ho és
    assert client_for(make_admin(R.SECRETARY)).get(url(guest)).status_code == 404


def test_a_pending_join_is_said_to_who_can_see_it(make_admin, guest):
    join = MemberRequest.objects.create(
        kind="join", person=guest, requested_type=MembershipType.objects.get(code="supporter"),
        channel="web", birth_date=guest.birth_date,
    )  # fmt: skip
    link = reverse("administration:join_request_detail", args=[join.pk])
    assert link in html(client_for(make_admin(R.SECRETARY)), guest)
    RolePermission.objects.filter(permission_code="members.requests.view").delete()
    assert "pendent." not in html(client_for(make_admin(R.SECRETARY)), guest)


def test_technical_people_and_administrators_have_no_file(make_admin):
    secretary = make_admin(R.SECRETARY)
    technical = person("Compte", "Tècnic", origin="technical")
    client = client_for(secretary)
    for who in (technical, make_admin(R.TREASURER).person, secretary.person):
        assert client.get(url(who)).status_code == 404


# --- La persona anonimitzada (criteri 5) i el compte ----------------------------------------------


def test_an_anonymised_person_shows_the_reference_and_no_action(make_admin, guest):
    Person.objects.filter(pk=guest.pk).update(
        status=Person.Status.ANONYMISED, anonymous_ref="A-0042"
    )  # les dades velles hi queden a posta: tampoc no han de sortir
    page = html(client_for(make_admin(R.ADMINISTRATOR)), guest)
    assert "A-0042" in page and "anonimitzades" in page
    for hidden in ("Núria", "nuria.coll", "622222222", "Inventat 7", "00000000T", "1990"):
        assert hidden not in page, hidden
    assert 'class="boto' not in page and "<form" not in page and "<button" not in page


def test_the_account_and_the_joining_date(make_admin, guest):
    Person.objects.filter(pk=guest.pk).update(
        created_at=timezone.make_aware(datetime.datetime(2026, 12, 9, 0, 30))
    )
    client = client_for(make_admin(R.TREASURER))
    page = html(client, guest)
    assert "Alta com a no soci: 09/12/2026" in page and "Encara no té compte" in page
    Account.objects.create_personal(guest, "nuria.coll@example.org")
    page = html(client, guest)
    assert "Encara no té compte" not in page and "Té compte" in page


def test_without_p24_the_file_says_nothing_about_the_account(make_admin, manager, guest):
    """ENC-140 (b): ni amb M2, el permís que envia la invitació."""
    invitations.send(guest)
    give(R.COURSES_MANAGER, invitations.MANAGE)
    page = html(client_for(manager), guest)
    assert "622222222" in page
    for hidden in ("Compte", "té compte", "invitació", "Última"):
        assert hidden not in page, hidden


# --- Pagaments i «Carrega'n més» ------------------------------------------------------------------


def test_payments_say_what_is_owed_and_who_can_record_it(make_admin, guest):
    owe(guest, 1500, Charge.Status.RETURNED)
    owe(guest, 700, Charge.Status.PAID)
    page = html(client_for(make_admin(R.TREASURER)), guest)
    assert "75,00\xa0€ pendents" in page and "7,00\xa0€</span>" not in page
    pending = guest.charges.get(status=Charge.Status.PENDING)
    record = reverse("administration:treasury_manual_payment", args=[pending.pk])
    assert page.count("Registra un pagament a mà") == 1 and record in page
    RolePermission.objects.filter(permission_code="core.charges.record_manual").delete()
    page = html(client_for(make_admin(R.TREASURER)), guest)
    assert "75,00\xa0€ pendents" in page and "Registra un pagament" not in page


def test_more_rows_come_from_this_file_and_open_without_javascript(make_admin, guest):
    admin = make_admin(R.ADMINISTRATOR)
    for day in range(5, 20):
        enrol(guest, admin, f"Sortida {day}", admin.person, day=day)
    client = client_for(admin)
    page = html(client, guest, "?obre=activitats")
    assert 'id="activitats" open' in page
    assert reverse("administration:member_section", args=[guest.pk, "activitats"]) not in page
    assert f"{rows(guest, 'activitats')}?files=" in page
    assert f"{url(guest)}?obre=activitats&amp;files=" in page
    more = client.get(rows(guest, "activitats"), {"files": 50}).content.decode()
    assert "17 de 17" in more and "Curs inventat" in more
