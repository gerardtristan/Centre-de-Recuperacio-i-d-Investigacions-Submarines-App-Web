"""ENC-140 (a): l'estat del compte de qui no és soci, per a la seva fitxa, i tornar-li a enviar la
invitació (M2 i P24; decisió 134, resposta 4). Només dades inventades."""

import datetime

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from apps.accounts import invitations, limits
from apps.accounts.models import Account, AccountInvitation
from apps.accounts.security import AREA_ADMIN
from apps.core import persons
from apps.core.models import OutgoingEmail, Person, Role, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from conftest import PASSWORD

pytestmark = pytest.mark.django_db
EMAIL = "nil@example.org"


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(Role.Code.SECRETARY)


@pytest.fixture
def guest(make_person):
    return make_person("Nil", "Inventat", contact_email=EMAIL)


def invite(client, person, **post):
    response = client.post(reverse("administration:person_invite", args=[person.pk]), post)
    said = " ".join(str(m) for m in get_messages(response.wsgi_request))
    return response, said


def test_the_status_of_someone_without_an_account(guest):
    assert invitations.account_status(guest) == invitations.AccountStatus(has_account=False)
    invitations.send(guest)
    status = invitations.account_status(guest)
    invitation = AccountInvitation.objects.get()
    assert (status.sent_at, status.expired, status.reason) == (invitation.created_at, False, "")
    AccountInvitation.objects.update(expires_at=timezone.now() - datetime.timedelta(minutes=1))
    assert invitations.account_status(guest).expired


def test_2_and_3_the_status_says_why_there_is_no_invitation(guest, make_person):
    born = timezone.localdate() - datetime.timedelta(days=365 * 10)
    child = make_person("Ona", "Petita", contact_email="ona@example.org", birth_date=born)
    owner = make_person("Berta", "Titular")
    Account.objects.create_personal(owner, EMAIL, PASSWORD)
    assert "14 anys" in invitations.account_status(child).reason
    assert "cap correu" in invitations.account_status(make_person("Pol", "Mut")).reason
    taken = invitations.account_status(guest).reason
    assert "cal un altre" in taken  # sense dir que és el d'un compte, ni de qui
    assert not any(word in taken for word in ("Berta", "Titular", EMAIL, "ja té"))
    assert invitations.account_status(owner).has_account


def test_resending_from_the_file_replaces_the_link_and_returns_there(login_as, secretary, guest):
    old = invitations.create(guest)
    Setting.objects.filter(key=invitations.SWITCH).update(initial_value=False)
    back = reverse("administration:home")
    response, said = invite(login_as(secretary, AREA_ADMIN), guest, next=back)
    assert (response.status_code, response["Location"]) == (302, back)
    assert "Invitació enviada" in said
    assert invitations.invitation_for_token(old) is None
    assert OutgoingEmail.objects.get().template == invitations.NON_MEMBER_TEMPLATE
    assert AccountInvitation.objects.latest("pk").created_by == secretary
    response, _said = invite(login_as(secretary, AREA_ADMIN), guest, next="https://dolent.example")
    assert response["Location"] == reverse("administration:non_members")


def test_correcting_the_email_cancels_the_link_sent_to_the_wrong_address(secretary, guest):
    """Error trobat a l'ENC-140: qui havia rebut l'enllaç a l'adreça equivocada podia crear el
    compte de la persona, amb la seva contrasenya, encara que el club hagués corregit el correu."""
    token = invitations.create(guest)
    persons.update(guest, by=secretary, phone="600000000")
    assert invitations.invitation_for_token(token) is not None
    persons.update(guest, by=secretary, contact_email="nil.bo@example.org")
    assert invitations.invitation_for_token(token) is None
    assert invitations.account_status(guest).expired


def test_resending_has_a_limit_per_address(login_as, secretary, guest):
    client = login_as(secretary, AREA_ADMIN)
    most = limits.RECIPIENT_WINDOWS[0].max_count
    for _n in range(most):
        assert "Invitació enviada" in invite(client, guest)[1]
        before = timezone.now() - datetime.timedelta(minutes=2)
        AccountInvitation.objects.update(created_at=before)
    assert "massa" in invite(client, guest)[1]
    assert OutgoingEmail.objects.count() == most


def test_two_clicks_send_one_email_and_its_link_works(login_as, secretary, guest):
    client = login_as(secretary, AREA_ADMIN)
    for _n in range(2):
        assert "Invitació enviada" in invite(client, guest)[1]
    assert OutgoingEmail.objects.count() == 1
    assert AccountInvitation.objects.get().invalidated_at is None
    # Amb un altre correu, el primer enllaç ja no val: s'envia de seguida.
    persons.update(guest, by=secretary, contact_email="nil.bo@example.org")
    assert "Invitació enviada" in invite(client, guest)[1]
    assert OutgoingEmail.objects.count() == 2


def test_resending_to_someone_who_cannot_have_it_says_why(login_as, secretary, guest):
    Person.objects.filter(pk=guest.pk).update(contact_email="")
    assert "cap correu" in invite(login_as(secretary, AREA_ADMIN), guest)[1]
    Account.objects.create_personal(guest, EMAIL, PASSWORD)
    assert "Ja té compte" in invite(login_as(secretary, AREA_ADMIN), guest)[1]
    assert not OutgoingEmail.objects.exists()


def test_the_email_of_another_person_or_a_former_member(login_as, secretary, guest, make_person):
    """Revisió de la #1213: el correu d'una altra persona activa no serveix, i el motiu és el
    mateix que si fos d'un compte. Un soci de baixa sí que la pot rebre."""
    from apps.activities.tests.helpers import a_member
    from apps.members.models import Member

    client = login_as(secretary, AREA_ADMIN)
    other = make_person("Berta", "Titular", contact_email=EMAIL)
    said = invite(client, guest)[1]
    assert "canvia'l en una de les dues; si no, cal un altre correu." in said
    assert not any(word in said for word in ("Berta", "Titular", EMAIL, "persona"))
    assert "canvia&#x27;l en una de les dues" in file_of(client, guest)
    assert "Berta" not in file_of(client, guest)
    assert not OutgoingEmail.objects.exists()
    Person.objects.filter(pk=other.pk).update(contact_email="")
    assert "Invitació enviada" in invite(client, guest)[1]

    former = a_member(account=False)
    Person.objects.filter(pk=former.pk).update(contact_email="antic@example.org")
    Member.objects.filter(person=former).update(status=Member.Status.LEFT)
    assert "Invitació enviada" in invite(client, former)[1]
    email = OutgoingEmail.objects.get(to_address="antic@example.org")
    assert email.template == invitations.NON_MEMBER_TEMPLATE


@pytest.mark.parametrize("missing", [invitations.MANAGE, invitations.NON_MEMBERS])
def test_without_m2_or_p24_it_is_not_found(login_as, make_admin, guest, missing):  # noqa: F811
    client = login_as(make_admin(Role.Code.SECRETARY, without=[missing]), AREA_ADMIN)
    assert invite(client, guest)[0].status_code == 404
    assert not OutgoingEmail.objects.exists()


def test_a_member_an_administrator_or_a_get_are_not_found(login_as, secretary, guest):
    from apps.activities.tests.helpers import a_member

    client = login_as(secretary, AREA_ADMIN)
    for person in (a_member(account=False), secretary.person):
        assert invite(client, person)[0].status_code == 404
    url = reverse("administration:person_invite", args=[guest.pk])
    assert client.get(url).status_code == 405


# --- La fitxa de qui no és soci (ENC-140 b) ------------------------------------------------------


def file_of(client, person):
    response = client.get(reverse("administration:non_member_detail", args=[person.pk]))
    return main_of(response.content.decode())


def test_the_file_says_when_it_was_sent_and_sends_it_again(login_as, secretary, guest):
    client = login_as(secretary, AREA_ADMIN)
    action = f'action="{reverse("administration:person_invite", args=[guest.pk])}"'
    page = file_of(client, guest)
    assert "Encara no té compte" in page and "Última invitació" not in page
    assert action in page and "Envia la invitació del compte" in page
    assert page.count("boto-principal") == 1  # «Fes-lo soci»
    back = reverse("administration:non_member_detail", args=[guest.pk])
    assert f'name="next" value="{back}"' in page
    response, _said = invite(client, guest, next=back)
    assert response["Location"] == back
    page = file_of(client, guest)
    today = timezone.localdate().strftime("%d/%m/%Y")
    assert f"Última invitació: {today}." in page and "Ja no serveix" not in page
    assert "Torna a enviar la invitació del compte" in page
    AccountInvitation.objects.update(expires_at=timezone.now())
    assert f"Última invitació: {today}. Ja no serveix." in file_of(client, guest)
    Account.objects.create_personal(guest, EMAIL, PASSWORD)
    page = file_of(client, guest)
    assert "Té compte" in page and "Última invitació" not in page and action not in page


def test_2_the_file_says_why_it_cannot_be_sent(login_as, secretary, make_admin, make_person):  # noqa: F811
    born = timezone.localdate() - datetime.timedelta(days=365 * 10)
    child = make_person("Ona", "Petita", contact_email="ona@example.org", birth_date=born)
    client = login_as(secretary, AREA_ADMIN)
    page = file_of(client, child)
    assert "Té menys de 14 anys" in page and "invitació del compte" not in page
    assert "No té cap correu a la fitxa." in file_of(client, make_person("Pol", "Mut"))
    # Qui no la pot enviar (el tresorer) ni el botó ni el motiu, que diria més que «Menor d'edat».
    page = file_of(login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN), child)
    assert "Encara no té compte" in page and "Menor d&#x27;edat" in page
    assert "14 anys" not in page and "invitació del compte" not in page
    # Qui la pot enviar però no té C1 sap que no es pot, i no que és per l'edat (RN-M01-48).
    from apps.members.tests.test_fitxa_no_soci_enc138 import give

    give(Role.Code.TREASURER, invitations.MANAGE)
    client = login_as(make_admin(Role.Code.TREASURER), AREA_ADMIN)
    assert "No pot rebre la invitació del compte." in file_of(client, child)
    assert "14 anys" not in file_of(client, child) + invite(client, child)[1]
