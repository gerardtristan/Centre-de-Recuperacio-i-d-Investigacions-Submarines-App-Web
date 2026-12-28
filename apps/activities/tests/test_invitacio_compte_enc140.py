"""ENC-140 (a) (decisió 134, resposta 4): qui no és soci i s'inscriu rep sola la invitació per crear
el compte. El número de cada prova és el del criteri. Només dades inventades."""

import datetime
import html
import re

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts import invitations
from apps.accounts.models import Account, AccountInvitation
from apps.accounts.security import AREA_ADMIN
from apps.activities import guests
from apps.activities.models import Enrolment
from apps.core import business_settings
from apps.core.models import LegalText, OutgoingEmail, Person, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from conftest import PASSWORD, CommittedDataTestCase, run_together

from .helpers import a_member, an_open_outing
from .test_enrolment import _committed_manager
from .test_guests import EMAIL, data

TEMPLATE = invitations.NON_MEMBER_TEMPLATE


@pytest.fixture
def manager(make_admin):  # noqa: F811
    LegalText.objects.create(kind="privacy", version=1, content="Política inventada.")
    return make_admin(Role.Code.COURSES_MANAGER)


@pytest.fixture
def outing(manager):
    return an_open_outing(manager, open_to_non_members=True)


def a_guest(**fields):
    fields = {"first_name": "Nil", "last_name": "Inventat", "contact_email": EMAIL, **fields}
    return Person.objects.create(origin="guest", **fields)


def sent(to=EMAIL):
    return OutgoingEmail.objects.filter(template=TEMPLATE, to_address=to)


@pytest.mark.django_db
def test_1_two_activities_the_same_day_send_one_invitation(manager, outing):
    row = guests.enrol_guest(outing, data(), by=manager)
    other = an_open_outing(manager, title="Una altra", open_to_non_members=True)
    guests.enrol_existing(other, row.person_id, by=manager)
    third = an_open_outing(manager, title="La tercera", open_to_non_members=True)
    guests.enrol_guest(third, data(), by=manager)  # sense cercar-la: una persona nova (RN-07)

    assert Enrolment.objects.count() == 3
    email = sent().get()
    assert AccountInvitation.objects.get().created_by == manager
    text = f"{email.subject} {email.body_text}"
    assert "/compte/invitacio/" in text and "soci" not in text.lower()
    assert "Mar" not in text and "Convidada" not in text


@pytest.mark.django_db
def test_1_an_unused_invitation_is_not_sent_again_weeks_later(manager, outing):
    person = a_guest()
    invitations.create(person)
    past = timezone.now() - datetime.timedelta(weeks=5)
    AccountInvitation.objects.update(created_at=past, expires_at=past + invitations.VALIDITY)
    guests.enrol_existing(outing, person.pk, by=manager)
    assert not sent().exists()  # P-1288: es torna a enviar a mà, des de la fitxa


class TestAtTheSameTime(CommittedDataTestCase):
    def test_1_two_requests_at_once_send_one_invitation(self):
        LegalText.objects.create(kind="privacy", version=1, content="Política inventada.")
        manager = _committed_manager()
        outings = [
            an_open_outing(manager, title=f"Sortida {n}", open_to_non_members=True)
            for n in range(4)
        ]
        person = a_guest()
        run_together(
            [
                lambda: guests.enrol_existing(outings[0], person.pk, by=manager),
                lambda: guests.enrol_existing(outings[1], person.pk, by=manager),
                lambda: guests.enrol_guest(outings[2], data(), by=manager),
                lambda: guests.enrol_guest(outings[3], data(), by=manager),
            ]
        )
        assert Enrolment.objects.count() == 4
        assert sent().count() == 1


@pytest.mark.django_db
def test_2_under_14_or_without_email_nothing_is_sent(manager, outing):
    child = data(
        birth_date=timezone.localdate() - datetime.timedelta(days=365 * 10),
        guardian_name="Tutora Inventada",
        guardian_email="tutora@example.org",
        guardian_phone="600000000",
        guardian_authorised=True,
    )
    row = guests.enrol_guest(outing, child, by=manager)
    nobody = a_guest(contact_email="")
    guests.enrol_existing(outing, nobody.pk, by=manager)
    assert not AccountInvitation.objects.exists()
    assert not OutgoingEmail.objects.filter(template=TEMPLATE).exists()
    assert "14 anys" in invitations.account_status(row.person).reason
    assert "cap correu" in invitations.account_status(nobody).reason


@pytest.mark.django_db
def test_3_an_email_with_an_account_gets_none_and_the_screen_says_the_same(
    login_as, manager, outing
):
    Account.objects.create_personal(a_guest(contact_email="titular@example.org"), EMAIL, PASSWORD)
    client = login_as(manager, AREA_ADMIN)
    url = reverse("administration:activity_detail", args=[outing.pk])
    pages = []
    for email in (EMAIL, "lliure@example.org"):
        post = {f"presencial-{key}": v for key, v in data(contact_email=email).items()}
        response = client.post(url, {**post, "inscripcio_presencial": "1"}, follow=True)
        assert response.redirect_chain
        pages.append(re.findall(r'role="status">([^<]+)<', response.content.decode()))
    assert pages[0] == pages[1] != []
    assert not sent().exists() and sent("lliure@example.org").count() == 1
    assert Account.objects.filter(kind=Account.Kind.PERSONAL).count() == 1


@pytest.mark.django_db
def test_4_the_new_account_finds_the_enrolment_and_the_pending_payment(client, manager, outing):
    row = guests.enrol_guest(outing, data(), by=manager)
    token = re.search(r"/compte/invitacio/([^/\s]+)/", sent().get().body_text).group(1)
    client.get(reverse("accounts:invitation_link", args=[token]))
    passwords = {"new_password1": PASSWORD, "new_password2": PASSWORD}
    assert client.post(reverse("accounts:invitation"), passwords).context["state"] == "done"
    client.post(reverse("accounts:login"), {"login": EMAIL, "password": PASSWORD})

    pay = reverse("payments:charge", args=[row.charge_id])
    page = html.unescape(client.get(reverse("activities:mine")).content.decode())
    assert outing.title in page and pay in page
    assert client.get(pay).status_code == 200


@pytest.mark.django_db
def test_switched_off_or_a_member_nothing_changes(manager, outing, make_admin):  # noqa: F811
    member = a_member(account=False)
    Person.objects.filter(pk=member.pk).update(contact_email="soci@example.org")
    guests.enrol_existing(outing, member.pk, by=manager)
    business_settings.change(invitations.SWITCH, False, make_admin(Role.Code.ADMINISTRATOR))
    guests.enrol_guest(outing, data(), by=manager)
    assert not AccountInvitation.objects.exists()


@pytest.mark.django_db
def test_an_enrolment_that_fails_or_is_undone_sends_nothing(manager, outing):
    person = a_guest()
    guests.enrol_existing(outing, person.pk, by=manager)
    OutgoingEmail.objects.all().delete()
    AccountInvitation.objects.all().delete()
    with pytest.raises(ValidationError):  # ja hi és
        guests.enrol_existing(outing, person.pk, by=manager)
    with pytest.raises(RuntimeError), transaction.atomic():
        guests.enrol_guest(outing, data(contact_email="x@example.org"), by=manager)
        raise RuntimeError
    assert not OutgoingEmail.objects.exists() and not AccountInvitation.objects.exists()
