# ruff: noqa: F811
"""ENC-138 (c) (RN-M01-109, decisió 134): «Edita les dades» i «Fes-lo soci» des de la fitxa de qui
no és soci, i les seccions de llicències i titulacions. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.activities.models import CertificationLevel, DiverCertification
from apps.activities.tests.helpers import a_licence
from apps.core.models import (
    AuditEntry,
    LegalText,
    OutgoingEmail,
    Person,
    Role,
    RolePermission,
    Setting,
)
from apps.core.permissions import effective_permissions
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import admissions, join, non_members
from apps.members.models import Member, MemberRequest, MembershipType
from apps.members.tests.test_fitxa_no_soci_enc138 import (
    P24,
    P25,
    enrol,
    give,
    html,
    missing,
    rows,
    url,
)
from apps.members.tests.test_join import texts  # noqa: F401 (fixture)
from apps.members.tests.test_non_members_r18_12 import owe, person
from apps.members.tests.test_route_permissions import client_for
from apps.website import newsletter

pytestmark = pytest.mark.django_db
R = Role.Code
M2, C2, AC29 = "core.people.manage", "members.field.identity", "activities.certifications.manage"
LC4, C6 = "licences.list", "licences.field.details"
JOIN = reverse("administration:join_in_person")


@pytest.fixture
def guest():
    return person(
        "Núria", "Coll", contact_email="nuria.coll@example.org", phone="622222222",
        address="Carrer Inventat 7", id_document_type="dni", id_document_number="00000000T",
        birth_date=datetime.date(1990, 5, 17),
    )  # fmt: skip


@pytest.fixture
def secretary(make_admin):
    return make_admin(R.SECRETARY)


def edit_url(who):
    return reverse("administration:non_member_edit", args=[who.pk])


def data_of(who, **changes):
    fields = ("first_name", "last_name", "contact_email", "phone", "landline", "address")
    values = {name: getattr(who, name) for name in fields}
    birth = who.birth_date.isoformat() if who.birth_date else ""
    return values | {"id_document": who.id_document_number, "birth_date": birth} | changes


# --- «Edita les dades» (criteri 6) ----------------------------------------------------------------


def test_editing_leaves_the_previous_value_in_the_log(secretary, guest):
    client = client_for(secretary)
    assert edit_url(guest) in html(client, guest)
    response = client.post(edit_url(guest), data_of(guest, phone="633333333", last_name="Collet"))
    assert response.status_code == 303 and response["Location"] == url(guest)
    guest.refresh_from_db()
    assert (guest.phone, guest.last_name) == ("633333333", "Collet")
    entries = AuditEntry.objects.filter(action="persons.updated", target_id=str(guest.pk))
    assert {(e.field, e.old_value, e.new_value) for e in entries} == {
        ("phone", "622222222", "633333333"), ("last_name", "Coll", "Collet"),
    }  # fmt: skip
    assert {e.actor_account for e in entries} == {secretary}


def test_each_field_needs_the_permission_that_shows_it(make_admin, guest):
    RolePermission.objects.all().delete()
    give(R.BOARD, P24, M2)
    account = make_admin(R.BOARD)
    client = client_for(account)
    page = client.get(edit_url(guest)).content.decode()
    assert 'name="contact_email"' in page
    for hidden in ("622222222", "Inventat 7", "00000000T", "1990"):
        assert hidden not in page
    client.post(edit_url(guest), data_of(guest, phone="633333333", id_document="12345678Z"))
    guest.refresh_from_db()
    assert (guest.phone, guest.id_document_number) == ("622222222", "00000000T")
    with pytest.raises(Http404):  # el servei, també fora de la vista
        non_members.edit(guest, by=account, fields={"phone": "633333333"})
    give(R.BOARD, P25, C2)
    page = client_for(account).get(edit_url(guest)).content.decode()
    assert not missing(page, ("622222222", "Inventat 7", "00000000T")) and "1990" not in page


@pytest.mark.parametrize("role", [R.TREASURER, R.COURSES_MANAGER, R.PRESIDENT])
def test_who_cannot_edit_has_no_button_and_no_page(make_admin, guest, role):
    client = client_for(make_admin(role))
    assert client.get(edit_url(guest)).status_code == 404
    assert client.post(edit_url(guest), data_of(guest, phone="633333333")).status_code == 404
    if role == R.TREASURER:
        page = html(client, guest)
        assert "Edita les dades" not in page and "Fes-lo soci" not in page


def test_what_the_person_lacks_may_stay_empty_and_what_it_has_may_not(secretary, guest):
    child = person("Pau", "", origin="guest")
    client = client_for(secretary)
    assert client.post(edit_url(child), data_of(child, address="Plaça 1")).status_code == 303
    child.refresh_from_db()
    assert (child.address, child.phone, child.contact_email) == ("Plaça 1", "", "")
    response = client.post(edit_url(guest), data_of(guest, contact_email="", phone=""))
    assert response.status_code == 200
    guest.refresh_from_db()
    assert guest.phone and guest.contact_email


def test_a_document_of_someone_else_or_an_anonymised_person_is_refused(secretary, guest):
    person("Una", "Altra", id_document_type="dni", id_document_number="12345678Z")
    client = client_for(secretary)
    response = client.post(edit_url(guest), data_of(guest, id_document="12345678Z"))
    assert response.status_code == 200 and "una altra persona" in response.content.decode()
    Person.objects.filter(pk=guest.pk).update(status="anonymised", anonymous_ref="A-0042")
    page = client.get(edit_url(guest)).content.decode()
    assert "anonimitzades" in page and 'name="phone"' not in page
    client.post(edit_url(guest), data_of(guest, phone="633333333"))
    guest.refresh_from_db()
    assert guest.phone == "622222222"


# --- «Fes-lo soci» (criteri 3) --------------------------------------------------------------------


def join_data(who, texts, **changes):
    return {
        "first_name": who.first_name, "last_name": who.last_name,
        "contact_email": who.contact_email, "phone": who.phone,
        "address": who.address, "id_document": who.id_document_number,
        "birth_date": who.birth_date.isoformat() if who.birth_date else "1990-05-17",
        "membership_type": MembershipType.objects.get(code="supporter").pk,
        "accept_privacy": "on", "accept_membership_terms": "on",
        "text_versions": ";".join(f"{k}:{t.version}" for k, t in join.current_texts().items()),
    } | changes  # fmt: skip


def test_the_address_carries_only_the_identifier_and_the_form_comes_filled(secretary, guest, texts):
    client = client_for(secretary)
    assert f'href="{JOIN}?persona={guest.pk}"' in html(client, guest)
    page = client.get(JOIN, {"persona": guest.pk}).content.decode()
    known = ("Núria", "Coll", "nuria.coll@example.org", "622222222", "Carrer Inventat 7")
    assert not missing(page, [f'value="{text}"' for text in (*known, "00000000T", "1990-05-17")])


def test_it_creates_no_person_and_keeps_the_history(make_admin, secretary, guest, texts):
    admin = make_admin(R.ADMINISTRATOR)
    enrolment, charge = enrol(guest, admin, "Curs inventat", admin.person), owe(guest, 6000)
    Person.objects.filter(pk=guest.pk).update(
        address="", id_document_type="", id_document_number="", phone=""
    )
    guest.refresh_from_db()
    before = Person.objects.count()
    data = join_data(
        guest, texts, id_document="00000000T", phone="622222222", address="Carrer Inventat 7"
    )
    response = client_for(secretary).post(f"{JOIN}?persona={guest.pk}", data)
    assert response.status_code == 303 and response["Location"] == JOIN
    request = MemberRequest.objects.get(kind="join")
    assert request.person == guest and not request.duplicate_warning
    assert Person.objects.count() == before
    guest.refresh_from_db()  # el que li faltava s'omple, i queda al registre
    assert (guest.id_document_number, guest.phone) == ("00000000T", "622222222")
    assert AuditEntry.objects.filter(action="persons.updated", actor_account=secretary).exists()
    admissions.approve_join(request, by=secretary)
    member = Member.objects.get(person=guest)
    assert Person.objects.count() == before
    for kept in (enrolment, charge):
        kept.refresh_from_db()
        assert kept.person == member.person == guest


def test_a_second_join_is_never_created(secretary, guest, texts):
    client = client_for(secretary)
    target = f"{JOIN}?persona={guest.pk}"
    for _n in range(2):
        assert client.post(target, join_data(guest, texts)).status_code == 303
    assert MemberRequest.objects.filter(kind="join").count() == 1
    assert "No s'ha creat cap sol·licitud nova" in client.get(JOIN).content.decode()
    page = html(client, guest)
    assert "Té una alta de soci pendent." in page and "Fes-lo soci" not in page


def test_a_second_join_neither_fills_the_file_nor_sends_another_receipt(secretary, texts):
    who = person("Pau", "Roca", contact_email="pau@example.org")
    client, target = client_for(secretary), f"{JOIN}?persona={who.pk}"
    data = join_data(who, texts, phone="622222223", id_document="12345678Z")
    client.post(target, data)
    sent = OutgoingEmail.objects.count()
    client.post(target, data | {"address": "Carrer Nou 1"})
    who.refresh_from_db()
    assert who.address == "" and OutgoingEmail.objects.count() == sent == 1


def test_what_the_file_lacks_is_filled_also_the_last_name(secretary, texts):
    who = person("Pau", "", contact_email="pau@example.org", phone="622222223")
    data = join_data(who, texts, last_name="Roca", id_document="12345678Z", address="Carrer U 1")
    assert client_for(secretary).post(f"{JOIN}?persona={who.pk}", data).status_code == 303
    who.refresh_from_db()
    assert (who.last_name, who.id_document_number) == ("Roca", "12345678Z")


def test_someone_else_with_the_same_email_is_a_warning(secretary, guest, texts):
    other = person("Pere", "Coll", contact_email=guest.contact_email)
    client_for(secretary).post(f"{JOIN}?persona={guest.pk}", join_data(guest, texts))
    warning = MemberRequest.objects.get(kind="join").duplicate_warning
    assert warning == [{"match": "email", "person_id": other.pk}]


@pytest.mark.parametrize("bad", ["9" * 18, "9" * 5000, "²", "-1", ""])
def test_a_strange_identifier_is_not_found(secretary, texts, bad):
    assert client_for(secretary).get(JOIN, {"persona": bad}).status_code == 404


def test_editing_is_undone_if_the_join_was_approved_meanwhile(secretary, guest, monkeypatch):
    save = non_members.member_edit.save_person

    def approved_meanwhile(who, **kwargs):
        Member.objects.create(
            person=who, member_number=1954, joined_on=datetime.date(2026, 12, 9),
            type=MembershipType.objects.get(code="supporter"), status=Member.Status.ACTIVE,
        )  # fmt: skip
        return save(who, **kwargs)

    monkeypatch.setattr(non_members.member_edit, "save_person", approved_meanwhile)
    with pytest.raises(Http404):
        non_members.edit(guest, by=secretary, fields={"phone": "633333333"})
    guest.refresh_from_db()
    assert guest.phone == "622222222"


def test_what_the_file_already_says_is_not_changed_from_the_join(secretary, guest, texts):
    client = client_for(secretary)
    data = join_data(guest, texts, first_name="Una altra", id_document="12345678Z")
    response = client.post(f"{JOIN}?persona={guest.pk}", data)
    assert response.status_code == 200
    page = response.content.decode()
    assert "No coincideix amb la fitxa: nom, document." in page
    assert not MemberRequest.objects.exists() and not OutgoingEmail.objects.exists()
    guest.refresh_from_db()
    assert (guest.first_name, guest.id_document_number) == ("Núria", "00000000T")


def test_who_became_a_member_in_between_is_not_joined_again(secretary, guest, texts):
    member = Member.objects.create(
        person=guest, member_number=1954, joined_on=datetime.date(2026, 12, 9),
        type=MembershipType.objects.get(code="supporter"), status=Member.Status.ACTIVE,
    )  # fmt: skip
    client = client_for(secretary)
    file = reverse("administration:member_detail", args=[member.pk])
    for response in (
        client.get(JOIN, {"persona": guest.pk}),
        client.post(f"{JOIN}?persona={guest.pk}", join_data(guest, texts)),
        client.post(edit_url(guest), data_of(guest, phone="633333333")),
    ):
        assert response.status_code == 302 and response["Location"] == file
    guest.refresh_from_db()
    assert guest.phone == "622222222" and not MemberRequest.objects.exists()
    form = {
        "first_name": "Núria", "last_name": "Coll", "id_document_type": "dni",
        "id_document_number": "00000000T", "birth_date": guest.birth_date, "phone": "622222222",
        "contact_email": guest.contact_email, "membership_type": member.type,
    }  # fmt: skip
    with pytest.raises(ValidationError, match="ja té fitxa de soci"):
        join.submit(form, channel="in_person", by=secretary, person=guest)


def test_the_join_does_not_open_who_the_account_cannot_see(make_admin, guest, texts):
    """P2 sense P24: ni les dades al formulari, ni un identificador inventat."""
    RolePermission.objects.all().delete()
    give(R.BOARD, "members.create_in_person")
    client = client_for(make_admin(R.BOARD))
    assert client.get(JOIN).status_code == 200
    for wrong in (guest.pk, 999_999, "nuria.coll@example.org", ""):
        assert client.get(JOIN, {"persona": wrong}).status_code == 404
    give(R.BOARD, P24)  # sense P25, C1 ni C2, el formulari només porta el nom i el correu
    page = client_for(make_admin(R.BOARD)).get(JOIN, {"persona": guest.pk}).content.decode()
    assert 'value="nuria.coll@example.org"' in page
    for hidden in ("622222222", "Inventat 7", "00000000T", "1990-05-17"):
        assert hidden not in page


# --- Llicències i titulacions ---------------------------------------------------------------------


def test_the_contact_permission_alone_opens_only_the_own_activities(make_admin, guest, texts):
    """P25 sense P24, encara que tingui l'abast «tot» i els altres permisos."""
    admin = make_admin(R.ADMINISTRATOR)
    activity = enrol(guest, admin, "Curs inventat", admin.person).activity
    RolePermission.objects.all().delete()
    give(R.BOARD, P25, M2, "members.create_in_person", LC4, AC29, C2, "payments.view",
         "activities.manage", "activities.participants.view")  # fmt: skip
    account = make_admin(R.BOARD)
    client = client_for(account)
    assert client.get(url(guest)).status_code == 404
    activity.responsible = account.person
    activity.save()
    page = html(client, guest)
    assert "622222222" in page
    for hidden in ("00000000T", "Pagaments", "Consentiments", "Edita les dades", "Fes-lo soci"):
        assert hidden not in page, hidden
    for key in ("pagaments", "consentiments", "llicencies", "titulacions"):
        assert client.get(rows(guest, key)).status_code == 404, key
    assert client.post(edit_url(guest), data_of(guest, phone="633333333")).status_code == 404
    assert client.get(JOIN, {"persona": guest.pk}).status_code == 404


def test_licences_and_certifications_need_their_own_permission(make_admin, guest):
    licence = a_licence(guest, datetime.date(2027, 5, 1))
    type(licence).objects.filter(pk=licence.pk).update(federation_number="F-777")
    level = CertificationLevel.objects.create(name="Nivell inventat", rank=999)
    DiverCertification.objects.create(person=guest, level=level, source="declared")
    RolePermission.objects.all().delete()
    give(R.BOARD, P24)
    client = client_for(make_admin(R.BOARD))
    assert missing(html(client, guest), ("Llicències", "Titulacions")) == [
        "Llicències", "Titulacions",
    ]  # fmt: skip
    for key in ("llicencies", "titulacions"):
        assert client.get(rows(guest, key)).status_code == 404
    give(R.BOARD, LC4)
    page = html(client, guest)
    assert "Aficionat anual (inventat)" in page
    assert missing(page, ("F-777", "01/05/2027", "31/12/2027")) == [
        "F-777", "01/05/2027", "31/12/2027",
    ]  # fmt: skip
    give(R.BOARD, C6, AC29)
    page = html(client, guest)
    assert not missing(page, ("F-777", "31/12/2027", "Nivell inventat", "sense verificar"))
    assert reverse("administration:person_certifications", args=[guest.pk]) in page


def test_the_manager_of_an_own_activity_gets_neither(make_admin, guest):
    manager = make_admin(R.COURSES_MANAGER)
    enrol(guest, make_admin(R.ADMINISTRATOR), "Curs inventat", manager.person)
    assert {LC4, AC29} <= set(effective_permissions(manager))  # els té, però no per a aquesta fitxa
    page = html(client_for(manager), guest)
    assert missing(page, ("Llicències", "Titulacions", "Edita", "Fes-lo")) == [
        "Llicències", "Titulacions", "Edita", "Fes-lo",
    ]  # fmt: skip


# --- Butlletí -------------------------------------------------------------------------------------


def test_the_newsletter_needs_its_permission_and_the_switch(make_admin, secretary, guest):
    admin = client_for(make_admin(R.ADMINISTRATOR))
    assert "Butlletí" not in html(admin, guest)  # apagat, com surt de fàbrica
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    assert "No el rep" in html(admin, guest)
    text = LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")
    subscription, _ = newsletter.subscribe(guest.contact_email, legal_text=text)
    assert "No el rep" in html(admin, guest)  # encara no ho ha confirmat
    newsletter.confirm(subscription.token)
    assert "El rep en aquest correu" in html(admin, guest)
    assert "Butlletí" not in html(client_for(secretary), guest)  # sense WP7 (P-1279)
    Person.objects.filter(pk=guest.pk).update(contact_email="")
    assert "Butlletí" not in html(admin, guest)
